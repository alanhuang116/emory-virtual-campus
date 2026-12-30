"""The WaterHub at Emory (2015): the glasshouse on the car park below the railway in which waste water of the campus is cleaned by microbes on plant roots, with the tanks of the
bioreactors behind it, and the lower site across Peavine Creek Drive: hydroponic and wetland beds in the open behind the ball field. Dossier: docs/buildings/centre-waterhub.md.

Neither part is in the map. Frame of the glasshouse: x along the south gable (-23.5 degrees), y into the building (north-north-east), origin in the middle of the gable wall, z = world height.
Size, pitch and place from the lidar of 2018, the south gable and the east side from one photograph of the Office of Sustainability solved together with one of the Emory Magazine
(3.8 and 1.1 px), the inside from a third one of 2023 (2.4 px): 1 to 5 cm outside, 10 cm inside. A greenhouse of 40 by 52 feet with bars every 2 and trusses every 12 feet."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from kit import *
from kit.mesh import prism_mesh
from kit.survey import ROOT
from _waterhub_parts import *

O_, ANG = (-313.91, 607.74), -23.5
W_, LEN, SILL, EAVE, RIDGE, FL = 6.096, 15.85, -6.06, -2.655, .40, -6.87        # half width, length, sill, eave, ridge, floor
FT2, TRUSS = .6096, (3.66, 7.32)                                                # bars every two feet; trusses 12 and 24 feet from the gable
Y1, Y2, XB, TOP = 3.69, 7.90, 2.42, -6.16                                       # planters: wall towards the floor, their north end, inner wall, top
YD, D0, D1 = (7.62, 11.45), 9.31, 10.12                                          # glazed front in the long sides, the leaf of its door
YC, YE = 12.0, 24.2                                                             # wall of the control room; north end of the tanks
AL, GV, ST, GREY, SEE, WHITE = "aluminium", "hvac", "paint_cream", "paint_grey", "glass_clear", "paint_white"
TAN, SOIL, BLUE = "cast_stone_tan", "granite_wet", "paint_hospital"
ROWS = (-5.07, -4.02, -2.98, -1.935, -.855)                                     # cross bars of the south gable
roof = lambda x: RIDGE - .5 * np.abs(x)
CLOTH = [(0, -1.53), (2.5, -1.56), (4.1, -2.12), (5.55, -2.78)]                 # shade cloth: distance from the middle, height
CAN, FRAME, DRIP, TS = "paint_grey", "metal_pewter", "metal_taupe_light", 84         # canopy; shop front; gutter and flashings; shade of the steel indoors
BAR, TB = "hvac", 170                                                           # caps of the glazing bars: dull, unlike the mirror that the aluminium of the kit is
LINEN, FILM = "paint_ivory", "marble_plain"                                     # banners; letters on the glass: the whitest smooth paint of the kit
GLOW = 156                                                                      # how white the lit sheet below the shade cloth is (128 clear, 255 opaque)


def hold(V):
    """Leaves stay in the house: behind the glass and under the shade cloth."""
    V = V.copy(); V[:, 0] = np.clip(V[:, 0], -5.94, 5.94); V[:, 1] = np.maximum(V[:, 1], .13); x = np.abs(V[:, 0]); V[:, 2] = np.minimum(V[:, 2], np.where(V[:, 1] > .30, np.interp(x, *zip(*CLOTH)) - .07, roof(x) - .24)); return V


def turn(p, pts, mat, **k):
    """Turned shape from a plain list (radius, height), from the bottom up."""
    q = Profile(*pts[0]); [q.to(*v) for v in pts[1:]]; p.revolve(q, mat, **k)


# ---------------------------------------------------------------------------------------------- the glasshouse
def gable(b, y, z0, s=1, rows=ROWS, brace=True):
    """Glazed gable in the plane y: caps, columns behind every second bar, cross bars, bracing, panes. s = 1 looks south, -1 north."""
    X = [k * FT2 for k in range(-9, 10)] + [-5.90, 5.90]; e = lambda z: (RIDGE - .12 - z) / .5; at = lambda a, c: sorted((y + a * s, y + c * s))
    for x in X:
        z1 = float(roof(x)) - .07; b.box(x - .0225, x + .0225, *at(-.019, .014), z0, z1, BAR, skip="TD", lod=FINE, tint=TB)
        if s > 0: b.quad((x - .032, y - .017, z0), (x + .032, y - .017, z0), (x + .032, y - .017, z1), (x - .032, y - .017, z1), BAR, lod=(1,), tint=TB)
    for k in range(-8, 9, 2): x = k * FT2; b.box(x - .036, x + .036, *at(.045, .115), z0, float(roof(x)) - .20, GV, skip="TD", lod=FINE)
    for z in rows:
        if z < z0 + .3: continue
        xh = min(5.95, 1.2192 * np.floor(e(z) / 1.2192 + .01)) if z > -2.9 else 5.95; b.box(-xh, xh, *at(.02, .07), z - .030, z + .030, GV, skip="LR", lod=FINE)
        if s > 0: b.quad((-xh, y + .035, z - .036), (xh, y + .035, z - .036), (xh, y + .035, z + .036), (-xh, y + .035, z + .036), GV, lod=(1,))
    if brace:                                                                   # flat bars crossed in four bays: three rows in the outer ones, four in the inner
        for x0, n in ((-4.877, 3), (3.658, 3), (-2.438, 4), (1.219, 4)):
            Z = [z0, *rows[:n]]
            for a, c in zip(Z[:-1], Z[1:]):
                for u, v in (((x0 + .06, a + .05), (x0 + 1.16, c - .05)), ((x0 + .06, c - .05), (x0 + 1.16, a + .05))):
                    d = np.array([v[0] - u[0], v[1] - u[1]]); d = d / np.hypot(*d) * .019; n_ = np.array([-d[1], d[0]]); q = [np.array(p) + w for p, w in ((u, -n_), (v, -n_), (v, n_), (u, n_))]
                    b.quad(*[(p[0], y + .074, p[1]) for p in q], GV, lod=FINE); b.quad(*[(p[0], y + .076, p[1]) for p in q[::-1]], GV, lod=FINE)
    # rafters behind the glass and the trim along the edge of the roof: a flat bar under a thin cap
    for t in (-1, 1):
        b.bar([(t * 6.02, y + .15 * s, float(roof(6.02)) - .20), (0, y + .15 * s, RIDGE - .20)], .07, .19, GV, caps=False, lod=FINE); b.bar([(t * 6.22, y + .02 * s, float(roof(6.22)) - .022), (0, y + .02 * s, RIDGE - .022)], .12, .075, AL, caps=True, lod=ALL); b.bar([(t * 6.24, y + .02 * s, float(roof(6.24)) + .026), (0, y + .02 * s, RIDGE + .026)], .17, .022, AL, caps=True, lod=FINE)
    if s > 0: b.box(-.17, .17, y + .09, y + .11, RIDGE - .42, RIDGE - .19, GV, skip="B", lod=FINE)
    E = sorted([-6.02, *X, 6.02])
    for a, c in zip(E[:-1], E[1:]):
        if c - a < .2: continue
        Z = [z0] + [z for z in rows if z > z0 + .3 and z < min(roof(a), roof(c)) - .25]
        for i, z in enumerate(Z):
            up = Z[i + 1] if i + 1 < len(Z) else None; q = [(a, z), (c, z), (c, up if up else float(roof(c)) - .05), (a, up if up else float(roof(a)) - .05)]; q = q if s > 0 else q[::-1]; b.poly([(u, y, w) for u, w in q], SEE, lod=MID)
    e6 = float(roof(6.0)) - .05; b.poly([(u, y, w) for u, w in [(-6, z0), (6, z0), (6, e6), (0, RIDGE - .05), (-6, e6)][::s]], SEE, lod=FAR)


def side(p, east):
    """Long side of the glasshouse in a frame of its own: x runs north from the gable, y into the house."""
    Y = [k * FT2 for k in range(1, 26)] + [LEN - .02]; yd0, yd1 = YD; F, H = -6.86, -4.74; f0 = lambda y: SILL if y < yd0 - .01 else (H + .06 if y < yd1 - .1 else -3.10)
    for y in Y: z0 = f0(y); p.box(y - .0225, y + .0225, -.019, .014, z0, EAVE - .02, BAR, skip="TD", lod=MID if y > 15.5 else FINE, tint=TB); y > 15.5 or p.quad((y - .032, -.02, z0), (y + .032, -.02, z0), (y + .032, -.02, EAVE - .01), (y - .032, -.02, EAVE - .01), BAR, lod=(1,), tint=TB)
    for y in (*TRUSS, 10.97, 14.63): p.box(y - .05, y + .05, .07, .17, FL if y > yd0 else TOP - .1, EAVE - .02, GV, skip="TD", lod=MID)
    # cross bars: the row of frosted panels between two flat bars, a girt above
    for z, c in ((-5.73, yd0 - .06), (-5.06, yd0 - .06), (-4.03, yd1)): p.box(.2, c, .02, .10, z - .045, z + .045, GV, skip="LR", lod=FINE, tint=TS); p.quad((.2, -.018, z - .03), (c, -.018, z - .03), (c, -.018, z + .03), (.2, -.018, z + .03), BAR, lod=(1,), tint=TB)
    for z in (-5.73, -5.06) if east else (): p.box(.2, 7.33, -.016, .014, z - .018, z + .018, BAR, skip="L", lod=FINE, tint=TB)
    for u, v in (((3.70, SILL), (7.28, EAVE - .1)), ((3.70, EAVE - .1), (7.28, SILL))): p.pipe([(u[0], .11, u[1]), (v[0], .11, v[1])], .010, GV, n=(4, 0, 0), caps=False)
    E = sorted([.19, yd0, yd1, *Y])
    for a, c in zip(E[:-1], E[1:]):
        m = (a + c) / 2; Z = [SILL, -5.73, -5.06, -4.03, EAVE] if m < yd0 else ([H + .06, -4.03, EAVE] if m < yd1 else [-3.10, EAVE])
        for z0, z1 in zip(Z[:-1], Z[1:]): p.quad((a, 0, z0), (c, 0, z0), (c, 0, z1), (a, 0, z1), SEE, tint=154 if east and z0 == -5.73 and c < 7.4 else None, lod=MID)
    for a, c, z0 in ((.02, yd0, SILL), (yd0, yd1, H + .06), (yd1, LEN, -3.10)): p.quad((a, 0, z0), (c, 0, z0), (c, 0, EAVE), (a, 0, EAVE), SEE, lod=FAR)
    # front of the door: aluminium shop front set back a hand; one leaf in a wide frame, its pull at the south edge (the photograph from the inside shows it whole)
    q0, q1 = .045, .115; g = (q0 + q1) / 2; J = [(yd0, yd0 + .06), (8.13, 8.18), (8.675, 8.745), (9.13, D0), (D1, 10.27), (10.505, 10.575), (10.945, 10.995), (yd1 - .06, yd1)]
    for y0, y1 in J: w = y1 - y0 > .1; p.box(y0, y1, q0 - .012 * w, q1 + .012 * w, F - .02, H, FRAME, skip="TD", lod=MID, tint=128 if w else 160)
    p.box(yd0, yd1, -.02, q1, H, H + .08, FRAME, lod=MID); p.box(yd0 - .022, yd0 + .022, -.019, .045, -7.05, H + .06, BAR, skip="TD", lod=MID, tint=TB); p.box(yd0 - .05, yd1 + .02, -.030, q1 + .05, -7.25, F - .001, "step_concrete", skip="D", lod=MID, tint=60)
    for (_, a), (c, _) in zip(J[:-1], J[1:]):
        if a < D0 or a >= D1: p.box(a, c, q0, q1, F, F + .10, FRAME, skip="LRD", lod=MID); p.quad((a, g, F + .1), (c, g, F + .1), (c, g, H), (a, g, H), SEE, lod=ALL)
    for x0, x1, z0, z1 in ((D0 + .004, D0 + .06, F + .012, H - .008), (D1 - .06, D1 - .004, F + .012, H - .008), (D0 + .06, D1 - .06, F + .012, F + .13), (D0 + .06, D1 - .06, H - .075, H - .008)): p.box(x0, x1, q0 + .010, q1 - .014, z0, z1, FRAME, lod=MID, tint=235)
    p.quad((D0 + .06, g, F + .13), (D1 - .06, g, F + .13), (D1 - .06, g, H - .075), (D0 + .06, g, H - .075), SEE, lod=ALL)
    for o, h in ((q0 + .010, -.075), (q1 - .014, .06)): p.pipe([(D0 + .035, o, -5.90), (D0 + .035, o + h, -5.90), (D0 + .035, o + h, -5.60), (D0 + .035, o, -5.60)], .011, "metal_panel_light", n=(6, 0, 0), caps=False)
    with p.at((D0 + D1) / 2, q0, F) as q: q.mark("door", 0, 0, 0, w=round(D1 - D0, 2), glass=True, h=round(H - F, 2))
    # sill, gutter, flashing
    p.box(.05, yd0 - .01, -.045, .02, -6.165, -6.05, DRIP, skip="B", tint=48, lod=ALL); p.box(-.03, LEN + .02, -.145, .02, -2.665, -2.585, DRIP, lod=ALL, tint=66); p.box(yd1 - .02, LEN + .02, -.03, .03, -3.21, -3.09, DRIP, lod=MID, tint=60)
    if east:                                                                    # canopy between two posts, hung on rods; its ceiling lies up inside the frame
        for y, w in ((8.51, -7.10), (10.70, -7.06)): p.box(y - .05, y + .05, -.144, -.03, w, -3.57, CAN, lod=ALL, tint=255); p.box(y - .06, y + .06, -.155, -.02, -3.57, -3.555, CAN, lod=FINE, tint=255)
        for a, c, d, e in ((8.46, 10.75, -1.01, -.985), (8.46, 10.75, -.17, -.144), (8.46, 8.485, -.985, -.17), (10.725, 10.75, -.985, -.17)): p.box(a, c, d, e, -4.665, -4.465, CAN, lod=ALL, tint=255)
        p.quad((8.485, -.985, -4.50), (10.725, -.985, -4.50), (10.725, -.17, -4.50), (8.485, -.17, -4.50), "roof_membrane", lod=MID, tint=100); p.quad((8.485, -.17, -4.56), (10.725, -.17, -4.56), (10.725, -.985, -4.56), (8.485, -.985, -4.56), "metal_taupe", lod=MID)
        for y in (8.56, 10.65):
            for x, z in ((-.97, -4.45), (-.50, -4.45)): p.pipe([(y, -.15, -3.74), (y, x, z)], .016, "metal_panel_light", n=(6, 3, 0)); p.box(y - .015, y + .015, x - .05, x + .05, -4.50, -4.42, CAN, lod=FINE, tint=255)
            p.box(y - .03, y + .03, -.19, -.14, -3.80, -3.69, CAN, lod=FINE, tint=255)
        with p.at(8.95, -.60, -4.64) as q: turn(q, [(.0, .0), (.09, .0), (.09, .08)], "paint_black", n=(10, 0, 0), caps=False); turn(q, [(.0, -.002), (.065, -.002)], "lamp_glow", n=(10, 0, 0), caps=False); q.mark("light", 0, 0, -.03, d=(0, 0, -1), light="spot")


def roofs(b):
    """Two slopes of 6 in 12 with a bar every two feet, the closed sashes of the ridge vent, purlins."""
    ys = [k * FT2 for k in range(1, 26)]; xv = .63
    for t in (-1, 1):
        for y in ys: b.bar([(t * 6.20, y, float(roof(6.20)) + .012), (0, y, RIDGE + .012)], .045, .055, BAR, caps=False, lod=FINE); a, c = sorted((t * 6.10, 0)); b.quad((a, y - .03, float(roof(a)) + .04), (c, y - .03, float(roof(c)) + .04), (c, y + .03, float(roof(c)) + .04), (a, y + .03, float(roof(a)) + .04), BAR, lod=(1,), tint=TB)
        for x in (1.35, 2.55, 3.75, 4.95): b.bar([(t * x, .2, float(roof(x)) - .095), (t * x, LEN - .1, float(roof(x)) - .095)], .05, .08, GV, caps=False, lod=FINE)
        b.bar([(t * xv, -.05, float(roof(xv)) + .055), (t * xv, LEN + .05, float(roof(xv)) + .055)], .06, .045, AL, caps=True, lod=ALL)   # lower edge of the sashes
        E = [.0, *ys, LEN]
        for y0, y1 in zip(E[:-1], E[1:]):
            for x0, x1, dz in ((6.14, xv, -.012), (xv, .06, .055)):
                q = [(t * x0, y0, float(roof(x0)) + dz), (t * x0, y1, float(roof(x0)) + dz), (t * x1, y1, float(roof(x1)) + dz), (t * x1, y0, float(roof(x1)) + dz)]; b.poly(q if t > 0 else q[::-1], SEE, tint=136, lod=MID)
        q = [(t * 6.14, 0, float(roof(6.14))), (t * 6.14, LEN, float(roof(6.14))), (0, LEN, RIDGE), (0, 0, RIDGE)]; b.quad(*(q if t > 0 else q[::-1]), SEE, tint=136, lod=FAR)
    b.box(-.085, .085, -.05, LEN + .05, RIDGE + .015, RIDGE + .085, AL, skip="D", lod=ALL)
    b.pipe([(-.08, .10, RIDGE + .05), (-.08, .10, RIDGE + .40)], .014, AL, n=(6, 0, 0)); b.box(-.125, -.035, .06, .14, RIDGE + .30, RIDGE + .42, "metal_panel_light", lod=FINE); b.pipe([(-.08, .10, RIDGE + .42), (-.08, .10, RIDGE + .50)], .03, "paint_white", n=(6, 0, 0))


def trusses(b):
    """Steel of the inside: frames, the rails and pipes that run the whole length on the lower chords (three of them carry lamps), banners, fans."""
    top = lambda x: float(roof(x)) - .15
    with b.at(tint=TS) as p:
        for y in (*TRUSS, 10.97, 14.63):
            for t in (-1, 1): p.pipe([(t * 5.98, y, top(5.98)), (0, y, top(0))], .045, GV, n=(6, 0, 0), caps=False)
            if y > 8: continue                                                  # the photograph from the roof of the control room shows two trusses in front of it, not three
            p.bar([(-5.98, y, -2.93), (5.98, y, -2.93)], .07, .10, GV, caps=False, lod=MID); p.bar([(0, y, -2.88), (0, y, top(0))], .045, .045, GV, caps=False, lod=FINE); p.box(-.06, .06, y - .042, y + .042, -2.97, -2.78, GV, skip="TD", lod=FINE)
            for t in (-1, 1):
                N = [(5.33, top(5.33)), (4.51, -2.88), (3.90, top(3.9)), (2.36, -2.88), (0, top(0) - .1)]
                for q, w in zip(N[:-1], N[1:]): p.bar([(t * q[0], y, q[1]), (t * w[0], y, w[1])], .045, .045, GV, caps=False, lod=FINE)
                p.bar([(t * 2.36, y, -2.88), (t * 2.36, y, top(2.36))], .04, .04, GV, caps=False, lod=FINE); [p.box(t * x - .11, t * x + .11, y - .042, y + .042, -2.99, -2.76, GV, skip="TD", lod=FINE) for x in (4.51, 2.36)]
    for x, w, h, m, t in ((2.33, .13, .06, GV, 150), (2.50, .045, .045, GV, 40), (2.66, .05, .05, GV, 84), (3.10, .045, .06, GV, 72), (3.62, .045, .06, GV, 72), (.30, .13, .06, GV, 150), (.12, .045, .045, GV, 40), (-.10, .05, .05, GV, 84), (-1.05, .045, .06, GV, 72), (-2.45, .10, .06, GV, 140), (-3.30, .045, .06, GV, 72)):
        b.box(x - w / 2, x + w / 2, .35, 11.95, -2.84 - h / 2, -2.84 + h / 2, m, skip="FB", tint=t, lod=FINE)
    for x in (2.33, .30, -2.45):
        b.quad((x - .035, 11.9, -2.875), (x + .035, 11.9, -2.875), (x + .035, .4, -2.875), (x - .035, .4, -2.875), "lamp_cool", lod=MID)
        for y in (2.6, 9.4): b.mark("light", x, y, -2.95, d=(0, 0, -1), light="spot")
    # white, blue with a point, white. From the south one sees the pale lining of the blue one inside its hem; daylight comes through all three
    for x0, x1, tip in ((.84, 1.81, 0), (-.68, .54, .32), (-1.88, -.89, 0)):
        def cut(e, y, i): return [(x, y, z) for x, z in [(x0 + e, -2.56), *([((x0 + x1) / 2, -2.56 - tip + e)] if tip else []), (x1 - e, -2.56), (x1 - e, -1.70 - e), (x0 + e, -1.70 - e)][::i]]
        lean(b, (0, -.56, .83), MID, lambda t: t.poly(cut(.055 if tip else 0, 3.596, 1), LINEN, lod=MID, tint=60)); lean(b, (0, .56, .83), MID, lambda t: t.poly(cut(0, 3.606, -1), "paint_navy" if tip else LINEN, lod=MID, tint=60))
        if tip: b.poly(cut(0, 3.600, 1), "paint_navy", lod=MID)
    for x, y in ((4.60, 10.82), (-2.60, 10.80)):                                # two ribbed drum fans that hang in front of the control room, motor on the south side
        with b.at(x, y, -3.41, tilt=(90, 0)) as q:
            turn(q, [(.47, -.15), (.50, -.15), (.50, .15), (.47, .15), (.47, -.15)], "copper_brown", n=(18, 0, 0), caps=False, lod=FINE); [turn(q, [(.497, z), (.515, z), (.515, z + .025), (.497, z + .025)], "metal_taupe", n=(18, 0, 0), caps=False, lod=FINE) for z in (-.125, -.045, .035, .105)]
            for a in range(0, 180, 45): t = np.radians(a); q.bar([(-.48 * np.cos(t), -.48 * np.sin(t), .02), (.48 * np.cos(t), .48 * np.sin(t), .02)], .05, .012, "metal_pewter", lod=FINE)
            turn(q, [(0, -.02), (.09, -.02), (.09, .07), (0, .07)], "paint_black", n=(10, 0, 0), lod=FINE)
        b.box(x - .13, x + .13, y - .36, y - .15, -3.52, -3.22, "paint_black", lod=FINE); [b.pipe([(x + d, y, -2.95), (x + d, y, -2.81)], .008, GV, n=(4, 0, 0), caps=False, lod=FINE) for d in (-.3, .3)]


def shade(b):
    """Shade cloth: pleated, level in the middle, falling with the roof towards the eaves, open where the trusses pass. In the photographs it glows with the light above it. No cloth of the kit lets
    light through, its white printed glass does: a sheet of that hangs a finger below the cloth, thin enough to show its folds."""
    hem = CLOTH + [(5.60, -3.02)]; prof = [(-x, z) for x, z in hem[:0:-1]] + hem; S = (.34, *TRUSS, 11.92)
    def sheet(yy, wave, prof, mat, lod, dz=0, both=True):
        G = np.array([[(x, y, z + dz + (wave if j % 2 else -wave)) for x, z in prof] for j, y in enumerate(yy)]); U = np.array([[(y, x) for x, _ in prof] for y in yy], float); b.grid(G, mat, U, lod=lod, tint=GLOW if mat == SEE else 128)
        if both: b.grid(G[:, ::-1], mat, U[:, ::-1], lod=lod, tint=215)
    for a, c in zip(S[:-1], S[1:]):
        for y0, y1 in ((a + .10, (a + c) / 2 - .05), ((a + c) / 2 + .05, c - .10)):
            sheet(np.linspace(y0, y1, int(round((y1 - y0) / .19)) + 1), .022, prof, "cloth_white", FINE); sheet((y0 - .01, y1 + .01), 0, prof, SEE, FINE, -.045, False)
            low = [prof[k] for k in (0, 1, 2, 4, 6, 7, 8)]; sheet((y0, y1), 0, low, "cloth_white", (1,)); sheet((y0 - .01, y1 + .01), 0, low, SEE, (1,), -.045, False)
    for a, c in ((12.02, 14.52), (14.74, 15.66)):                               # and on over the control room as far as the north gable: the laser found it there, the aerial of 2025 shows no difference
        sheet(np.linspace(a, c, int(round((c - a) / .42)) + 1), .022, prof, "cloth_white", FINE); sheet((a, c), 0, [prof[k] for k in (1, 2, 4, 6, 7)], "cloth_white", (1,), 0, a > 14)
    for x in (-2.6, 2.6): b.pipe([(x, .3, -1.50), (x, 15.66, -1.50)], .02, GV, n=(4, 0, 0), caps=False)
    X = np.array([q[0] for q in prof]); H = np.array([q[1] for q in prof])
    for a in S[:-1]:                                                            # wire at the edge of every piece, black clips on it
        b.bar([(x, a + .085, z + .02) for x, z in prof[1:-1]], .012, .012, "paint_black", caps=False, lod=FINE)
        for x in np.arange(-5.4, 5.5, .27): z = float(np.interp(x, X, H)); b.quad((x - .011, a + .075, z - .085), (x + .011, a + .075, z - .085), (x + .011, a + .075, z + .02), (x - .011, a + .075, z + .02), "paint_black", lod=FINE)


# ---------------------------------------------------------------------------------------------- planters, pond, floor
def planters(b):
    """Two L-shaped beds and the pond between them, walls of painted concrete 0.71 m high; the floor with the map of the campus."""
    wall = lambda r, z=TOP: b.extrude(r, FL - .02, z, ST, lod=ALL, tint=118)
    box = lambda x0, x1, y0, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for t in (-1, 1):
        r = [(t * 5.92, Y2 - .28), (t * (XB + .30), Y2 - .28), (t * (XB + .30), Y1 - .30), (0, Y1 - .30), (0, Y1), (t * XB, Y1), (t * XB, Y2), (t * 5.92, Y2)]; wall(r if t < 0 else r[::-1])
        s = [(t * 5.95, .12), (t * 5.95, Y2 - .27), (t * (XB + .29), Y2 - .27), (t * (XB + .29), Y1 - .29), (t * 1.13, Y1 - .29), (t * 1.13, .12)]; b.poly([(*q, TOP - .10) for q in (s if t > 0 else s[::-1])], SOIL, lod=ALL)
        wall(box(*sorted((t * .90, t * 1.14)), .10, Y1 - .29))
        b.box(*sorted((t * XB - t * .03, t * XB)), Y1, Y2 + .03, FL, FL + .10, "paint_charcoal", skip="DR" if t > 0 else "DL", lod=FINE)
        b.box(*sorted((t * (XB - .03), t * 5.92)), Y2, Y2 + .03, FL, FL + .10, "paint_charcoal", skip="FD", lod=FINE)
        for x, y, w, d in ((t * XB - t * .13, 5.97, .26, .24), (t * (5.26 if t > 0 else 4.24), Y2 + .13, .26, .26)): b.box(x - w / 2, x + w / 2, y - d / 2, y + d / 2, FL, FL + .55, ST, skip="D", lod=FINE, tint=124); b.box(x - .02, x + .02, y - d / 2 - .004, y - d / 2, FL + .28, FL + .31, GREY, lod=FINE)
        b.box(*sorted((t * 2.80, t * 3.22)), Y2, Y2 + .008, FL + .26, FL + .325, "paint_lime", skip="F", lod=FINE, tint=20); b.box(*sorted((t * .45, t * 1.45)), Y1, Y1 + .008, FL + .33, FL + .46, "paint_navy", skip="F", lod=FINE)
    b.box(-.16, .12, Y1, Y1 + .20, FL, FL + .55, ST, skip="DF", lod=FINE, tint=124); b.box(-XB + .02, XB - .02, Y1, Y1 + .03, FL, FL + .10, "paint_charcoal", skip="DF", lod=FINE)
    b.quad((-.90, .12, TOP - .16), (.90, .12, TOP - .16), (.90, Y1 - .29, TOP - .16), (-.90, Y1 - .29, TOP - .16), SOIL, tint=70, lod=ALL)
    # the little waterfall at the glass: flat fieldstones laid up left and right, a slab across them, water over its edge into the pond (photographs of 2015 and 2023)
    K = [(-.62, .48, .42, .30, .13, 0), (.60, .50, .40, .30, .13, 0), (-.60, .44, .36, .26, .12, .22), (.62, .44, .34, .27, .13, .23), (-.57, .42, .38, .25, .11, .43), (.58, .43, .33, .24, .11, .45), (-.10, .40, .50, .27, .09, .57), (.42, .38, .28, .22, .10, .625), (-.46, .36, .26, .20, .10, .615), (-.74, .92, .20, .22, .10, -.02), (.76, .96, .18, .20, .09, -.02), (-.30, .86, .18, .14, .07, -.05), (.34, .90, .16, .13, .06, -.05)]
    for i, (x, y, sx, sy, sz, z) in enumerate(K): rock(b, x, y, TOP - .10 + z + sz, (sx, sy, sz), ("rubble_stone", "granite_brown", "rubble_stone", "gneiss_swirl")[i % 4], 40 + i, lod=MID if i < 7 else FINE, tint=52 + 14 * (i % 4))
    for i, (x, y, sx, sy, sz, z) in enumerate(((-.20, .30, .30, .17, .16, -.02), (.24, .28, .28, .16, .17, .02), (.02, .27, .34, .15, .15, .24), (-.26, .26, .24, .14, .13, .30), (.22, .25, .26, .14, .14, .40), (-.08, .24, .28, .13, .12, .50))): rock(b, x, y, TOP - .10 + z + sz, (sx, sy, sz), ("granite_brown", "rubble_stone", "granite_black")[i % 3], 70 + i, lod=MID if i < 3 else FINE, tint=48 + 12 * (i % 3))
    b.quad((-.20, .70, TOP - .15), (.24, .70, TOP - .15), (.22, .64, TOP + .54), (-.18, .64, TOP + .54), SEE, tint=226, lod=FINE)
    # floor: the campus as a map, 1:133, blue; houses pale, the pipes of the reclaimed water pink, both read off the photograph of 2023
    b.quad((-XB, Y1, FL), (XB, Y1, FL), (XB, Y2, FL), (-XB, Y2, FL), BLUE, lod=ALL); b.quad((-5.95, Y2, FL), (5.95, Y2, FL), (5.95, YC, FL), (-5.95, YC, FL), BLUE, lod=ALL)


def floor_map(b):
    """Outlines of the real houses, turned and scaled as they lie on the floor (fitted to the photograph)."""
    import shapely
    from shapely.geometry import Polygon, box
    from shapely.ops import unary_union
    k = np.exp(1j * np.radians(14.48)) / 132.9; t = complex(1.031, 5.608); F = unary_union([box(-XB + .04, Y1 + .04, XB - .04, Y2 + .01), box(-5.9, Y2 + .04, 5.9, YC - .05)]); H = json.load(open(os.path.join(ROOT, "data", "geo", "buildings.json"), encoding="utf8"))
    with b.at(0, 0, FL + .004) as p:
        for h in H:
            if h["area"] < 260 or h["kind"] == "bridge": continue
            f = np.array(h["footprint"], float); q = k * (f[:, 0] + 1j * f[:, 1]) + t
            if q.real.max() < -5.9 or q.real.min() > 5.9 or q.imag.max() < Y1 or q.imag.min() > YC: continue
            g = Polygon(np.c_[q.real, q.imag]).buffer(0).intersection(F).simplify(.035)
            for s in getattr(g, "geoms", [g]):
                if s.geom_type == "Polygon" and s.area > .006: r = np.array(shapely.geometry.polygon.orient(s).exterior.coords)[:-1]; p.poly(np.c_[r, np.zeros(len(r))], "paint_bluegrey", tint=24, lod=FINE)
        route = [[(-2.50, 9.47), (-2.02, 9.35), (-.92, 9.21), (-.62, 9.16), (-.42, 9.04), (-.10, 9.04), (.12, 9.20), (.40, 9.12), (.47, 8.82), (.27, 8.68), (.22, 8.20), (.33, 7.66), (.47, 7.45), (.63, 7.26), (.62, 7.04), (-.12, 6.42), (.06, 6.18)], [(.47, 7.45), (1.62, 7.95), (1.72, 7.84)], [(-.05, 9.10), (.0, 9.98), (-.54, 10.06), (-.54, 10.16)], [(-2.40, 9.48), (-2.36, 9.28), (-2.56, 8.86)]]
        def strip(L, w):
            for a, c in zip(L[:-1], L[1:]): a, c = np.array(a), np.array(c); d = (c - a) / np.hypot(*(c - a)); n = np.array([-d[1], d[0]]) * w; e = d * w * .5; r = [a - n - e, c - n + e, c + n + e, a + n - e]; p.quad(*[(*v, .005) for v in r], "concrete_mauve", tint=255, lod=FINE)
        [strip(L, .036) for L in route]
        for x, y in ((-2.47, 9.57), (-2.60, 8.76), (-.27, 9.24), (.64, 8.98), (1.74, 7.74), (.14, 6.10), (-.54, 10.28)): a = np.arange(8) / 8 * TAU; o, i = np.c_[x + .125 * np.cos(a), y + .125 * np.sin(a), np.full(8, .010)], np.c_[x + .065 * np.cos(a), y + .065 * np.sin(a), np.full(8, .010)]; [p.quad(i[j], o[j], o[(j + 1) % 8], i[(j + 1) % 8], "concrete_mauve", tint=255, lod=FINE) for j in range(8)]
    for s, x, y, h, w in (("QUAD", .02, 5.98, .11, .42), ("CHILLER PLANT", -.72, 6.17, .11, 1.32), ("WOODRUFF MEMORIAL", 2.84, 8.25, .11, 1.95), ("CHILLER PLANT", 2.53, 8.45, .11, 1.36), ("RAOUL HALL", 1.13, 9.29, .12, 1.13), ("STEAM PLANT", -.75, 9.57, .12, 1.20), ("EXTRACTION", -3.34, 8.48, .11, 1.20), ("POINT", -3.20, 8.67, .11, .55), ("MICHAEL STREET", .10, 10.53, .11, 1.36), ("CHILLER PLANT", .105, 10.72, .11, 1.29), ("WATERHUB", -2.74, 10.16, .17, .95)):
        with b.at(x, y, FL + .009, rot=180, tilt=(-90, 0)) as p: p.letters(s, h, WHITE if s == "WATERHUB" else "paint_lime", width=w, font="DejaVu Sans", weight="bold")


def control(b):
    """The painted block wall at the north end of the glasshouse, with what hangs on it, and the low ceiling of the rooms behind it."""
    b.quad((-5.95, YC, FL - .40), (5.95, YC, FL - .40), (5.95, YC, -3.15), (-5.95, YC, -3.15), ST, tint=112, lod=ALL)
    for x0, x1 in ((-5.65, -4.74), (-2.72, -1.81)): b.box(x0, x1, YC - .04, YC, FL, FL + 2.13, GREY, skip="BD", lod=MID); b.box(x0 + .05, x1 - .05, YC - .06, YC - .04, FL + .02, FL + 2.08, "paint_cream", skip="BD", lod=FINE); b.pipe([(x1 - .15, YC - .06, FL + 1.0), (x1 - .15, YC - .10, FL + 1.0), (x1 - .27, YC - .10, FL + 1.0)], .010, AL, n=(5, 0, 0))
    for x in (.75, 3.30):                                                      # two flat screens high up, leaning forward
        with b.at(x, YC - .07, -3.70, tilt=(20, 0)) as p: p.box(-.60, .60, -.075, 0, 0, .70, "paint_black", lod=MID); p.box(-.56, .56, -.08, -.075, .04, .66, "metal_panel_gloss", tint=30, skip="BLRTD", lod=FINE)
    b.box(.45, 2.05, YC - .26, YC, -6.20, -4.40, "metal_panel_light", skip="B", lod=MID, tint=96); [b.box(x, x + .30, YC - .30, YC - .26, z, z + .32, "paint_charcoal", skip="B", lod=FINE) for x in (.62, 1.58) for z in (-5.05, -5.75)]   # control panel
    # table with a blue cloth and a plant pot
    b.box(1.60, 3.15, 10.97, 11.53, FL + .72, FL + .76, "cloth_blue", lod=MID); [b.quad(*q, "cloth_blue", lod=FINE) for r in (((1.58, 10.95), (3.17, 10.95)), ((3.17, 10.95), (3.17, 11.55)), ((3.17, 11.55), (1.58, 11.55)), ((1.58, 11.55), (1.58, 10.95))) for q in ([(*r[0], FL + .26), (*r[1], FL + .26), (*r[1], FL + .76), (*r[0], FL + .76)], [(*r[1], FL + .26), (*r[0], FL + .26), (*r[0], FL + .76), (*r[1], FL + .76)])]
    [b.pipe([(x, y, FL), (x, y, FL + .30)], .014, "paint_black", n=(5, 0, 0), caps=False) for x in (1.72, 3.03) for y in (11.05, 11.45)]
    with b.at(2.45, 11.25, FL + .76) as p: turn(p, [(.12, 0), (.17, .30), (.15, .31), (0, .28)], "granite_black", n=(12, 0, 0), lod=FINE)
    # exit sign over the door; stainless cabinet on the end of the west bed, its hoses and the pipe on top of it
    b.box(5.82, 5.85, 9.56, 9.89, -4.235, -3.985, WHITE, lod=FINE)
    with b.at(5.818, 9.725, -4.185, rot=-90) as p: p.letters("EXIT", .15, "paint_signal_red", width=.27, font="DejaVu Sans", weight="bold")
    b.box(-5.75, -5.29, 7.98, 8.20, -6.24, -5.11, "metal_pewter", lod=MID, tint=120); b.box(-5.67, -5.37, 8.20, 8.245, -6.13, -5.86, "paint_cream", skip="F", lod=FINE); b.box(-5.31, -5.285, 8.17, 8.21, -6.20, -5.15, "metal_taupe", lod=FINE); [b.pipe([(x, 8.09, -6.24), (x, 8.09, FL)], .022, "paint_black", n=(6, 0, 0), caps=False) for x in (-5.60, -5.47)]; b.pipe([(-5.52, 8.09, -5.11), (-5.52, 8.09, -4.35)], .035, "metal_panel_light", n=(8, 0, 0)); [b.box(x - .02, x + .02, 7.95, 7.99, FL, -5.2, GV, lod=FINE) for x in (-5.70, -5.34)]
    b.box(-6.08, 6.08, YC, 16.2, -3.17, -3.15, "roof_membrane", skip="FB", lod=ALL, tint=100); b.box(-5.95, 5.95, YC - .02, YC + .02, -3.19, -3.10, GV, skip="B", lod=MID)
    # orange fan on the bare end of the east bed
    with b.at(5.42, 6.92, TOP + .24, rot=205, tilt=(90, 0)) as q: turn(q, [(.29, -.16), (.31, -.16), (.31, .16), (.29, .16), (.29, -.16)], "wood_ceiling_red", n=(14, 0, 0), caps=False, tint=190, lod=FINE); q.box(-.27, .27, -.035, .035, -.01, .01, "metal_pewter", lod=FINE)


def plants(b, lod):
    """The beds as in 2016 to 2023: bananas in the corners, umbrella papyrus and canna in the middle, elephant ears at the pond, split-leaf philodendron and pale-edged shrubs at the ends."""
    fine = lod == 0; young = None if LEAF == "leaf_bright" else Green(15, "paint_lime", hold, dim=18); husk = Green(16, "spandrel_olive", hold)
    g, pale, gold, red = Green(11, hold=hold, young=young, share=.16), Green(12, "roof_copper", hold), Green(13, "cloth_gold", hold), Green(14, "paint_red", hold); z = TOP - .10; r = np.random.default_rng(3); L = dict(lod=lod); k = 1 if fine else 3; big = 1 if fine else 1.5; g.husk = husk
    for x, y, h, s, n in ((5.05, 1.00, 1.95, 1.65, 9), (4.55, .68, 1.75, 1.55, 8), (5.45, 1.95, 1.50, 1.45, 8), (3.55, .95, 1.20, 1.35, 7), (3.25, 4.10, .42, 1.15, 5), (-5.10, 1.10, 1.70, 1.55, 8), (-5.30, 4.35, 1.15, 1.45, 8), (-4.10, .85, 1.25, 1.35, 7)): banana(g, x, y, z, h, s, n if fine else n - 2, bright=.86 if x > 0 else .74, **L)
    for x, y, zb, az, l, w in ((4.30, .20, -4.35, 2.95, 2.35, .20), (4.70, .23, -4.25, 1.2, 1.85, .17)):   # two leaves that stand up between the glass and the edge of the cloth (2023)
        C = arc((x, y, zb), az, l, 1.50, 1.42, 6 if fine else 3); C[:, 1] = y + np.linspace(0, .06, len(C)); g.blade(C, w * (np.array([.07, .10, .62, .95, 1, .82, .22]) if fine else np.array([.1, .9, 1, .2])), (1, .15, 0), .22, .62, tint=135, halves=fine)
    for x, y, h, s, n in ((1.55, 2.85, 1.25, .62, 6), (1.95, 2.20, 1.65, .72, 6), (1.45, 1.35, 1.45, .68, 6), (2.35, .75, 1.55, .66, 6), (-1.55, 2.90, 1.45, .72, 6), (-1.95, 2.15, 1.80, .80, 7), (-1.45, 1.25, 1.40, .66, 6), (-2.45, .75, 1.60, .70, 6), (-3.25, 1.05, 1.75, .74, 5), (3.35, .80, 1.45, .64, 5), (-4.70, 5.10, 1.95, .62, 4)): taro(g, x, y, z, h, s * (1 if fine else 1.15), n if fine else n - 1, bright=.78, **L)
    def spread(n, gap, *zones):
        Q = []; Z = np.array(zones, float); w = (Z[:, 1] - Z[:, 0]) * (Z[:, 3] - Z[:, 2])
        for _ in range(6000):
            a = Z[r.choice(len(Z), p=w / w.sum())]; q = r.uniform((a[0], a[2]), (a[1], a[3]))
            if all(np.hypot(*(q - v[:2])) > gap for v in Q): Q.append((*q, r.uniform(0, 1)))
            if len(Q) == n: break
        return Q[::k]
    for x, y, q in spread(54, .22, (1.4, 4.7, .35, 3.2), (2.85, 3.75, 3.4, 5.9)): tall = float(np.clip((3.6 - y) / .6, 0, 1)); canna(g, x, y, z, .80 + .70 * q + tall * (.25 + .25 * q), 6 if fine else 5, (.50 + .08 * tall) * big, (.085 + .012 * tall) * big, bright=.80, **L)
    for x, y, q in spread(46, .22, (-4.4, -1.4, .35, 3.2), (-3.6, -2.85, 3.5, 6.2)): tall = float(np.clip((3.6 - y) / .6, 0, 1)); canna(g, x, y, z, .75 + .70 * q + tall * (.25 + .25 * q), 6 if fine else 5, (.50 + .08 * tall) * big, (.085 + .012 * tall) * big, bright=.76, **L)
    for x, y, q in spread(74, .16, (-5.80, -2.95, 1.9, 6.0)) + spread(48, .16, (3.35, 5.75, 2.5, 5.1)): papyrus(g, x, y, z, .75 + .85 * q, n=14 if fine else 4, R=.27 * big, bright=.92, **L)
    for x, y, h, s, n in ((4.75, 5.65, .95, .60, 10), (5.45, 5.45, 1.10, .60, 9), (3.95, 6.00, .80, .54, 9), (3.20, 5.95, .62, .46, 7), (-5.45, 5.95, .95, .58, 9)): philodendron(g, x, y, z, h, s, n if fine else n - 3, bright=.60, **L)
    philodendron(g, 5.45, 3.30, z, 1.35, .74, 7, bright=.52, open_=1.25, lobes=5, **L); philodendron(g, -2.45, 2.75, z, 1.10, .66, 6, bright=.52, open_=1.25, lobes=5, **L)
    for x, y, h, R in ((3.15, 2.45, 1.75, .60), (-3.35, 2.10, 1.70, .55)): shrub(g, x, y, z, h, R, bright=.95, pale=pale, share=.45, **L)
    for x, y, h, R, n in ((-3.10, 6.05, 1.18, .42, 34), (-4.95, 6.35, .98, .40, 30), (-4.05, 6.15, .62, .36, 20), (2.95, 6.10, .80, .34, 22)): shrub(g, x, y, z, h, R, n=n, L=.34, w=.105, bright=.95, pale=pale, share=.20, **L)   # large soft leaves that hang over the ends of the beds
    for x, y, h, R in ((2.85, .55, 1.25, .45), (-3.10, .50, 1.20, .45), (1.30, .50, .95, .30), (-1.30, .50, .95, .30)): shrub(g, x, y, z, h, R, n=34, bright=.70, **L)
    for t in (-1, 1): carpet(g, [(t * 1.2, .2), (t * 5.9, .2), (t * 5.9, 6.45), (t * 2.75, 6.45), (t * 2.75, 3.4), (t * 1.2, 3.4)], z, 130, h=.85, L=.30, w=.07, bright=.62, **L); thicket(g, [(t * 1.18, .95), (t * 5.25, .95), (t * 5.25, 6.55), (t * 2.76, 6.55), (t * 2.76, 3.36), (t * 1.18, 3.36)][::t], z, .58, cell=.26, **L)
    for t in (-1, 1): carpet(g, [(t * 1.18, .14), (t * 5.9, .14), (t * 5.9, .80), (t * 1.18, .80)], z, 74, h=.42, L=.30, w=.075, bright=.74, **L); carpet(g, [(t * 5.35, .8), (t * 5.92, .8), (t * 5.92, 6.4), (t * 5.35, 6.4)], z, 46, h=.45, L=.30, w=.075, bright=.72, **L)
    floating(g, [(-.88, 1.0), (.88, 1.0), (.88, Y1 - .32), (-.88, Y1 - .32)], z - .05, 250, R=.062, bright=.82, **L)
    if fine:                                                                    # canna in flower, two red dracaenas
        for x, y, h in ((3.75, .6, 1.55), (4.55, 2.2, 1.5), (3.2, 1.1, 1.45), (5.6, .5, 1.15)): [gold.blade(arc((x, y, z + h), a, .10, 1.1, .2, 2), [.015, .035, .012], lefthand(a), .3, .5, halves=False) for a in gold.r.uniform(0, TAU, 3)] + [young.blade(arc((x, y, z + h + .01), a, .10, 1.2, .2, 2), [.015, .034, .012], lefthand(a), .3, .9, halves=False) for a in gold.r.uniform(0, TAU, 4) if young]
        for x, y in ((2.35, 2.75), (-2.35, 3.1)): [red.blade(arc((x, y, z + .55), a, .5, 1.25, .1, 3), [.02, .045, .04, 0], lefthand(a), .3, .5, halves=False) for a in red.r.uniform(0, TAU, 11)]
    C = [q for q in (g, pale, gold, red, young, husk) if q is not None]; [q.draw(b, FINE if fine else (1,)) for q in C]; return sum(q.count for q in C)


# ---------------------------------------------------------------------------------------------- outside
def film(b):
    """Letters of white film on the glass. The light behind them comes through, so they stay white when the gable lies in the shade: their normals lean back towards the sky, by less than the 60
    degrees that the shader allows. (Printed glass of the kit would be right too, but panes have no order among each other and the lit sheet below the cloth would be painted over them.)"""
    def draw(t):
        t.letters("EMORY", .50, FILM, x=.025, z=-1.325, y=-.022, width=1.94, lod=MID); G, w = wordmark(.37, .050); k = 2.17 / w
        for g in G: ring = lambda c: [(x * k - .005, -.022, z - 4.0) for x, z in np.array(c.coords)[:-1]]; t.poly(ring(g.exterior), FILM, holes=[ring(q) for q in g.interiors], lod=MID, tint=255)
    lean(b, (0, -.56, .83), MID, draw)


def shell(b):
    """Base wall, corner posts, letters, the masonry behind the glasshouse with its doors, lamps and fences."""
    b.walls([(-W_, YD[0]), (-W_, 0), (W_, 0), (W_, YD[0])], z1=SILL - .10, mat=ST, closed=False)
    b.slab([(-.060, -6.170), (.06, -6.170), (.06, -6.115), (-.022, -6.115)], -W_ - .03, W_ + .03, "paint_cream", lod=ALL, tint=160); b.box(-W_ - .038, W_ + .038, -.068, .05, -6.186, -6.168, AL, lod=MID); b.box(-W_ - .030, W_ + .030, -.032, .055, -6.118, -6.055, BAR, lod=ALL, tint=TB)
    for t in (-1, 1):
        b.box(*sorted((t * 5.885, t * 6.105)), -.035, .20, SILL, -2.665, WHITE, skip="TD", tint=118, lod=ALL); b.box(*sorted((t * 5.86, t * 6.258)), -.06, .24, -2.685, -2.565, AL, lod=MID, tint=100)
    film(b)
    # masonry north of the shop front, with what the photograph of the front shows on it: flush double door, louvre, two sliding leaves on a track under a stepped cover, drum lamps
    b.walls([(W_, YD[1]), (W_, YE), (-W_, YE), (-W_, 19.35)], z1=-3.17, mat=ST, closed=False, thick=.22, inner=ST); b.walls([(-W_, 16.25), (-W_, YD[1])], z1=-3.17, mat=ST, closed=False)
    for t in (-1, 1): b.quad(*[(x, YD[1], z) for x, z in ((t * W_, -7.0), (t * 5.90, -7.0), (t * 5.90, -3.17), (t * W_, -3.17))][:: -t], ST, lod=MID)
    with b.at(W_, 0, 0, rot=90) as p:
        p.quad((11.755, -.004, -6.90), (13.625, -.004, -6.90), (13.625, -.004, -4.615), (11.755, -.004, -4.615), "paint_umber", lod=MID)
        for a, c in ((11.765, 12.686), (12.694, 13.615)): p.box(a, c, -.014, 0, -6.86, -4.625, TAN, skip="B", lod=MID, tint=224)
        for a, c, y0, y1 in ((15.96, 17.81, -.064, -.004), (17.17, 19.04, -.144, -.068)): p.box(a, c, y0, y1, -6.84, -3.80, TAN, lod=ALL, tint=52)
        for a, y in ((16.03, -.064), (17.29, -.144), (18.94, -.144)): p.box(a, a + .05, y - .008, y, -3.98, -3.76, "metal_taupe", skip="B", lod=FINE)
        p.box(13.80, 19.65, -.13, 0, -3.79, -3.70, GREY, lod=MID, tint=60)
        for a, c in ((13.93, 14.20), (14.32, 14.60)): p.box(a, c, -.115, 0, -3.70, -3.60, "precast_panel", lod=FINE)
        for i in range(9): a = 14.66 + i * .5545; z = -3.605 - .010 * (i % 2); p.slab([(-.150, z - .085), (0, z - .085), (0, z), (-.150, z - .030)], a, a + .545, "paint_charcoal", lod=MID, tint=160)
        for y, z in ((11.45, -3.55), (15.06, -3.58)):
            with p.at(y, -.205, z) as q: turn(q, [(.0, .012), (.125, .012), (.125, 0), (.145, 0), (.145, .215), (.0, .225)], "zinc_panel", n=(18, 6, 0), tint=140); turn(q, [(.147, .036), (.147, .044)], "paint_charcoal", n=(18, 0, 0), caps=False); turn(q, [(0, .010), (.12, .010)], "lamp_glow", n=(12, 0, 0), caps=False); q.box(-.035, .035, .10, .205, .05, .13, GREY, lod=FINE); q.mark("light", 0, 0, -.05, d=(0, 0, -1), light="spot")
        p.box(12.62, 13.13, -.02, 0, -4.02, -3.80, "louver", lod=FINE); p.box(7.28, 7.44, -.13, -.02, -2.95, -2.73, "paint_cream", lod=FINE)
    mesh_fence(b, [(W_ - .10, 15.97), (W_ - .10, 19.22)], -3.17, -2.60, 1.62, .062); mesh_fence(b, [(W_ - .10, 19.22), (W_ - .10, YE - .1)], -3.17, -1.95, 2.1, .068); mesh_fence(b, [(W_ - .10, YE - .1), (-W_ + .1, YE - .1), (-W_ + .1, 19.45)], -3.17, -1.95, 2.1, .14)


def mesh_fence(b, path, z0, z1, step=1.75, gap=.13):
    """Green vinyl mesh between posts on a wall: wires crosswise, as flat strips."""
    m = "paint_green"
    for a, c in zip(path[:-1], path[1:]):
        a, c = np.array(a, float), np.array(c, float); L = np.hypot(*(c - a)); d = (c - a) / L; n = max(1, round(L / step)); H = z1 - z0; at = lambda s, z: (*(a + d * s), z)
        for i in range(n + 1): b.pipe([at(L * i / n, z0 - .02), at(L * i / n, z1 + .03)], .028, m, n=(6, 3, 0))
        for z in (z0 + .06, z1): b.pipe([at(0, z), at(L, z)], .016, m, n=(4, 3, 0), caps=False)
        o = np.array([d[1], -d[0]]) * .02
        for s in np.arange(-H, L, gap):
            for t in (0, 1):
                s0, s1 = max(s, 0), min(s + H, L)
                if s1 - s0 < .03: continue
                za, zc = (z0 + s0 - s, z0 + s1 - s) if t == 0 else (z1 - (s0 - s), z1 - (s1 - s)); w = min(.009, gap * .075); q = [(*(a + d * s0 + o), za - w), (*(a + d * s1 + o), zc - w), (*(a + d * s1 + o), zc + w), (*(a + d * s0 + o), za + w)]; b.quad(*q, m, lod=FINE); b.quad(*q[::-1], m, lod=FINE)


def trough(b, x0, x1, y0, y1, z0, z1, hole, deep, mat="metal_panel_light", tint=None, bed="mulch_bark"):
    """Casing with a broad pale rim round an open top and a dark bed below it: so the aerial of 2025 and the lidar show the two square things beside the filter."""
    a, c, d, e = hole; O, I = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], [(a, d), (c, d), (c, e), (a, e)]; b.box(x0, x1, y0, y1, z0, z1, mat, skip="DT", lod=ALL, tint=tint); b.poly([(*q, z1) for q in O], mat, holes=[[(*q, z1) for q in I[::-1]]], lod=ALL, tint=tint)
    for q, w in zip(I, I[1:] + I[:1]): b.quad((*w, z1 - deep), (*q, z1 - deep), (*q, z1), (*w, z1), mat, lod=MID, tint=90)
    b.quad(*[(*q, z1 - deep) for q in I], bed, lod=ALL, tint=60)
    for u0, u1, y, s in ((x0, x1, y0, 1), (x0, x1, y1, -1)): [b.box(x - .02, x + .02, *sorted((y - .018 * s, y)), z0, z1 - .06, mat, skip="DB" if s > 0 else "DF", lod=FINE, tint=100) for x in np.linspace(u0, u1, max(3, int((u1 - u0) / .7) + 2))[1:-1]]
    for u0, u1, x, s in ((y0, y1, x0, 1), (y0, y1, x1, -1)): [b.box(*sorted((x - .018 * s, x)), y - .02, y + .02, z0, z1 - .06, mat, skip="DR" if s > 0 else "DL", lod=FINE, tint=100) for y in np.linspace(u0, u1, max(3, int((u1 - u0) / .7) + 2))[1:-1]]


def housing(b, x0, x1, y0, y1, z0, z1, foot):
    """White housing of a dosing or control unit on a steel rack at the edge of the tank deck, a grey tray under it (photograph sh_moe_in of 2020: two of them, waist high over the deck)."""
    b.box(x0, x1, y0, y1, z0, z1, "insulation_white", bevel=.05, lod=FINE, tint=200); b.box(x0, x1, y0, y1, z0, z1, "insulation_white", skip="D", lod=(1, 2) if x1 - x0 > 1 else (1,), tint=200); b.box(x0 - .07, x1 + .07, y0 - .05, y1 + .09, z0 - .07, z0, "metal_panel_light", lod=FINE, tint=100); m = (x0 + x1) / 2
    b.box(m - .006, m + .006, y1, y1 + .004, z0 + .08, z1 - .08, "paint_grey", skip="F", lod=FINE); [b.box(m + t * .09 - .02, m + t * .09 + .02, y1, y1 + .03, (z0 + z1) / 2 - .07, (z0 + z1) / 2 + .07, "metal_pewter", skip="F", lod=FINE) for t in (-1, 1)]
    for x in (x0 + .04, x1 - .04):
        for y in (y0 + .04, y1 - .04): b.box(x - .03, x + .03, y - .03, y + .03, foot(y), z0 - .07, "hvac", skip="TD", lod=MID if y < y0 + .1 else FINE)


def yard(b):
    """Behind the glasshouse: a sunk yard with the disk filter and an open casing, and the block of the three bioreactors (one without air, two with), half a storey above it. Places and heights from
    the lidar of 2018, how pale or dark every piece is from the aerial of 2025, what it is from the published plan and from the only photograph up there (2020: a round white tank with a flat lid,
    a steel hatch with pipes, white housings on racks, green rails, everything on a white coating)."""
    for x0, x1, y0, y1 in ((W_ - .23, W_ - .001, 16.2, YE - .001), (-W_ + .23, W_ - .23, YE - .23, YE - .001), (-W_ + .001, -W_ + .23, 19.35, YE - .001)): b.box(x0, x1, y0, y1, -3.21, -3.168, ST, skip="D", lod=MID)
    b.quad((-W_, 19.35, -7.2), (-W_ + .22, 19.35, -7.2), (-W_ + .22, 19.35, -3.17), (-W_, 19.35, -3.17), ST, lod=MID); lo = FL - .40
    Z = -4.22; b.poly([(-5.88, 19.5, Z), (5.88, 19.5, Z), (5.88, YE - .22, Z), (-5.88, YE - .22, Z)], "roof_tpo", lod=ALL, tint=135); b.quad((-5.88, 19.5, lo), (5.88, 19.5, lo), (5.88, 19.5, Z), (-5.88, 19.5, Z), "concrete_formed", lod=ALL); b.quad((-5.9, 16.2, FL), (5.9, 16.2, FL), (5.9, 19.5, FL), (-5.9, 19.5, FL), "step_concrete", lod=ALL)
    b.quad((6.09, 16.2, lo), (-6.09, 16.2, lo), (-6.09, 16.2, -3.15), (6.09, 16.2, -3.15), ST, lod=ALL)
    ME = "metal_panel_light"; b.box(0, 2.2, 16.4, 18.95, lo, -3.84, ME, skip="D", lod=ALL, tint=165); b.box(.9, 1.55, 17.15, 17.95, -3.84, -3.80, "metal_taupe_light", skip="D", lod=MID); [b.box(x - .012, x + .012, 16.42, 18.93, -3.84, -3.832, "metal_pewter", skip="D", lod=FINE) for x in (.74, 1.70)]
    trough(b, -1.5, -.004, 16.4, 18.95, lo, -3.90, (-1.38, -.12, 16.52, 18.83), .22, bed="grating")                                                             # the western part is dark in the aerial: an open channel under a grating
    b.box(-3.2, -2.5, 16.62, 17.12, -4.48, -4.08, "paint_teal", skip="D", lod=MID, tint=170); b.box(-5.6, -1.6, 16.25, 17.7, -4.58, -4.48, "concrete_smooth", lod=MID); [b.box(x - .06, x + .06, 17.55, 17.67, lo, -4.58, GV, skip="TD", lod=MID) for x in (-5.4, -3.6, -1.8)]
    trough(b, 3.58, 5.52, 16.38, 18.36, lo, -3.33, (4.02, 5.06, 16.74, 17.96), .82, tint=140)
    b.pipe([(.45, 16.75, -3.84), (.45, 16.75, -2.12)], .16, ME, n=(10, 6, 0)); b.pipe([(4.5, 18.36, -4.6), (4.5, 19.3, -4.6), (4.5, 19.3, Z + .35), (4.5, 20.4, Z + .35)], .09, ME, n=(8, 3, 0)); b.pipe([(1.2, 18.95, -4.6), (1.2, 19.25, -4.6), (1.2, 19.25, Z + .2), (1.2, 20.3, Z + .2)], .07, "paint_navy", n=(8, 3, 0))
    # on the tanks: control tank and carbon filter (round, white, a flat lid with a bolted rim), a hatch over every tank, rotary screen: a high box and a lower one in the lidar beside the western tank, into which the plan leads the raw water
    for x, y, rr, h in ((-.45, 22.85, 1.00, 1.74), (3.30, 22.95, .79, 1.52)):
        with b.at(x, y, Z) as p:
            turn(p, [(rr, 0), (rr, h)], "insulation_white", n=(24, 12, 8), caps=False, tint=200); turn(p, [(rr, h - .03), (rr + .055, h - .03), (rr + .055, h), (rr - .05, h + .015), (0, h + .05)], "paint_white", n=(24, 0, 0), tint=150, lod=FINE); turn(p, [(rr, h), (0, h + .05)], "paint_white", n=(0, 12, 8), tint=150, lod=(1, 2))
            for a in range(0, 360, 30): t = np.radians(a); p.box((rr + .02) * np.cos(t) - .015, (rr + .02) * np.cos(t) + .015, (rr + .02) * np.sin(t) - .015, (rr + .02) * np.sin(t) + .015, h, h + .03, "metal_pewter", skip="D", lod=FINE)
            turn(p, [(.20, h + .03), (.20, h + .20), (.13, h + .26), (0, h + .27)], "paint_white", n=(12, 4, 0)); p.pipe([(.36, .10, h + .03), (.36, .10, h + .34), (.62 * rr, .3, h + .34), (rr + .14, .42, h + .34), (rr + .14, .42, .1)], .045, "paint_grey", n=(7, 0, 0))
    deck = lambda y: Z if y > 19.5 else lo                                      # white housings and a smaller one, half over the yard
    housing(b, -1.55, 0, 18.98, 19.68, -3.22, -2.40, deck); housing(b, 2.62, 3.98, 18.90, 19.82, -3.22, -2.38, deck); housing(b, 1.72, 2.24, 18.98, 19.38, -3.10, -2.46, deck)
    b.pipe([(-1.8, 19.44, -3.78), (4.35, 19.44, -3.78)], .05, "paint_grey", n=(7, 0, 0)); b.pipe([(-1.8, 19.44, -3.64), (4.35, 19.44, -3.64)], .035, "concrete_mauve", n=(6, 0, 0)); b.pipe([(-.25, 19.92, Z), (-.25, 19.92, -2.32)], .06, "paint_white", n=(8, 0, 0))
    b.box(-4.72, -3.92, 19.85, 20.72, Z, -2.40, ME, lod=ALL); b.box(-3.92, -2.25, 19.86, 20.66, Z, -3.42, ME, lod=ALL); b.pipe([(-3.86, 20.26, -3.40), (-2.32, 20.26, -3.40)], .27, ME, n=(12, 6, 0)); b.pipe([(-5.55, 19.40, FL), (-5.55, 19.40, -2.75), (-5.55, 20.34, -2.75)], .11, ME, n=(8, 3, 0)); b.pipe([(-5.55, 20.2, -2.75), (-4.72, 20.2, -2.75)], .11, ME, n=(8, 3, 0)); b.box(1.0, 1.95, 19.86, 20.32, Z, -2.80, ME, lod=MID)
    b.box(-5.45, -4.55, 20.85, 21.60, Z, Z + .42, ME, lod=MID); b.box(-5.49, -4.51, 20.81, 21.64, Z + .42, Z + .46, ME, lod=FINE, tint=145)                      # hatch: a steel box half a metre high over the first tank, flat covers over the others (grey patches in the aerial)
    for x0, x1, y0, y1 in ((.45, 1.45, 21.15, 22.15), (3.0, 3.95, 20.75, 21.75)): b.box(x0, x1, y0, y1, Z, Z + .06, ME, skip="D", lod=MID, tint=70); b.box((x0 + x1) / 2 - .10, (x0 + x1) / 2 + .10, y0 + .05, y0 + .08, Z + .06, Z + .10, "metal_pewter", skip="D", lod=FINE)
    for x in (-2.2, 2.42): b.box(x - .05, x + .05, 19.72, YE - .24, Z, Z + .035, "metal_taupe_light", skip="D", lod=MID)                                          # the walls between the tanks: a line across the white coating
    [b.handrail([(x0, 19.62, Z), (x1, 19.62, Z)], kind="pipe", rails=2, h=1.07, mat="paint_green", n=(6, 4, 3), flange=False) for x0, x1 in ((-5.75, -1.75), (.15, 1.55), (4.15, 4.72), (5.40, 5.75))]
    with b.at(5.06, 19.5, FL, rot=0) as p: p.ladder(Z - FL, mat=AL)
    # outside, before the sliding leaves: a higher and a lower casing, 3.4 and 2.5 m over the asphalt. Not yet there when the front was photographed (about 2016), in the lidar of 2018 and in the aerial of 2025
    g = min(b.ground(x, y) for x in (7.0, 10.4) for y in (14.8, 18.6)) - .3; trough(b, 6.95, 9.40, 15.60, 18.50, g, -3.36, (7.32, 9.12, 15.95, 17.78), .9, tint=165)
    b.box(9.402, 10.32, 14.85, 17.70, g, -4.28, ME, skip="LD", lod=ALL, tint=165); b.box(7.92, 9.402, 14.85, 15.598, g, -4.28, ME, skip="BRD", lod=ALL, tint=165); [b.box(x - .02, x + .02, 14.832, 14.85, g, -4.34, ME, skip="BD", lod=FINE, tint=100) for x in (8.5, 9.1, 9.75)]
    for x0, x1, y0, y1, z1 in ((6.95, 9.40, 15.60, 18.50, -3.36), (7.92, 10.32, 14.85, 17.70, -4.28)): b.collide_box(x0, x1, y0, y1, g, z1); b.shadow_box(x0, x1, y0, y1, g, z1)
    for x in (-2.2, 2.42): b.box(x - .012, x + .012, YE, YE + .006, -7.9, -3.23, "paint_grey", skip="FTB", lod=FINE)                                              # joints of the rear wall where the walls between the tanks meet it
    # gate of the yard on the west side
    for y in (16.35, 17.80, 19.25): b.pipe([(-6.05, y, -7.0), (-6.05, y, -4.65)], .035, "paint_green", n=(6, 4, 0))
    mesh_fence(b, [(-6.05, 19.25), (-6.05, 16.35)], -6.85, -4.70, 1.45, .10); b.collide_quad((-6.05, 19.35, -7.2), (-6.05, 16.25, -7.2), (-6.05, 16.25, -4.7), (-6.05, 19.35, -4.7)); b.collide_quad((-6.05, 16.25, -7.2), (-6.05, 19.35, -7.2), (-6.05, 19.35, -4.7), (-6.05, 16.25, -4.7))


def array(b, bl, br, tr, tl, ground):
    """Twelve solar panels on one mast, two across and six up, tilted to the south."""
    bl, br, tr, tl = (np.array(v, float) for v in (bl, br, tr, tl)); c = (bl + br + tr + tl) / 4; u = (br - bl + tr - tl) / 2; v = (tl - bl + tr - br) / 2; n = np.cross(u, v); n /= np.linalg.norm(n); P0 = c - u / 2 - v / 2; q = lambda s, t, d=0: tuple(P0 + u * s + v * t + n * d); gap = .012
    for a, e in ((0, .5 - gap), (.5 + gap, 1)): b.quad(q(a, 0), q(e, 0), q(e, 1), q(a, 1), "solar_array", uv=np.array([(0, 0), (2.1, 0), (2.1, 6.3), (0, 6.3)]), lod=ALL); b.quad(q(a, 1, -.04), q(e, 1, -.04), q(e, 0, -.04), q(a, 0, -.04), "metal_pewter", lod=ALL)
    line = lambda s0, t0, s1, t1, w: (lambda d: b.quad(*[tuple(np.array(q(*e, .005)) + d * k) for e, k in (((s0, t0), -1), ((s1, t1), -1), ((s1, t1), 1), ((s0, t0), 1))][::1 if s0 == s1 else 1], "paint_white", lod=FINE))((u if s0 == s1 else -v) / np.linalg.norm(u if s0 == s1 else v) * -w)
    for a in (0, .5 + gap):
        for i in range(10): line(a + (.5 - gap) * (.03 + .094 * (i + .5)), .004, a + (.5 - gap) * (.03 + .094 * (i + .5)), .996, .0035)
        for i in range(6): [line(a + .008, (i + .06 + .176 * (k + .5)) / 6, a + .492 - gap, (i + .06 + .176 * (k + .5)) / 6, .0030) for k in range(5)]
    for s0, t0, s1, t1 in ((0, 0, .5 - gap, 0), (.5 + gap, 0, 1, 0), (1, 0, 1, 1), (1, 1, .5 + gap, 1), (.5 - gap, 1, 0, 1), (0, 1, 0, 0), (.5 - gap, 0, .5 - gap, 1), (.5 + gap, 1, .5 + gap, 0)): b.quad(q(s0, t0, -.04), q(s1, t1, -.04), q(s1, t1), q(s0, t0), AL, lod=MID)
    for t in (.10, .37, .63, .90): b.bar([q(.02, t, -.09), q(.98, t, -.09)], .05, .08, GV, lod=FINE)
    for s in (.24, .76): b.bar([q(s, .03, -.19), q(s, .97, -.19)], .07, .11, GV, lod=MID)
    m = P0 + u * .5 + v * .5 - n * .30; b.bar([tuple(P0 + u * .2 + v * .5 - n * .30), tuple(P0 + u * .8 + v * .5 - n * .30)], .14, .14, GV, lod=MID); b.pipe([(m[0], m[1], ground - .3), (m[0], m[1], m[2])], .11, GV, n=(10, 6, 4), lod=ALL)
    with b.at(m[0], m[1], ground - .02) as p: turn(p, [(.30, -.2), (.30, .10), (.28, .12), (0, .12)], "concrete_smooth", n=(12, 0, 0))
    b.collide_box(m[0] - .12, m[0] + .12, m[1] - .12, m[1] + .12, ground - .3, m[2]); b.shadow(np.array([q(0, 0), q(1, 0), q(1, 1), q(0, 1), q(0, 0, -.05), q(1, 0, -.05), q(1, 1, -.05), q(0, 1, -.05)]), np.array([(0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6), (0, 4, 5), (0, 5, 1), (1, 5, 6), (1, 6, 2), (2, 6, 7), (2, 7, 3), (3, 7, 4), (3, 4, 0)]))


def grounds(b):
    """What stands round the house: solar arrays, transformer cabinets, bollards."""
    array(b, (11.05, 1.85, -5.97), (14.31, 2.78, -5.95), (12.76, 8.18, -3.50), (9.48, 7.30, -3.51), b.ground(11.9, 5.0)); array(b, (-13.05, 8.42, -4.67), (-9.92, 9.60, -4.65), (-11.95, 14.80, -2.25), (-15.08, 13.62, -2.26), b.ground(-12.5, 11.6))
    pale = int(TONES[250])                                                      # olive green cabinets: the palest tone of the leaf green
    z = min(b.ground(x, y) for x in (-10.4, -8.7) for y in (3.1, 5.0)); b.box(-10.55, -8.62, 3.05, 5.15, z - .3, z + .12, "concrete_smooth", skip="D", lod=ALL)
    for x0, x1, y0, y1, z1, lid in ((-9.23, -8.78, 3.40, 4.95, -5.33, .015), (-9.70, -9.25, 3.28, 4.60, -5.59, .045), (-10.42, -9.76, 3.20, 4.60, -5.73, .02)):
        b.box(x0, x1, y0, y1, z + .12, z1 - .03, "leaf_green", skip="D", lod=ALL, tint=255, seed=pale); b.box(x0 - lid, x1 + lid, y0 - lid, y1 + lid, z1 - .03, z1, "leaf_green", lod=MID, tint=255, seed=pale); b.collide_box(x0, x1, y0, y1, z, z1); b.shadow_box(x0, x1, y0, y1, z, z1); b.box(x0 + .02, x1 - .02, y0 - .004, y0, z + .30, z + .31, "paint_black", lod=FINE)
    for x0, x1, y0, y1 in ((-9.10, -8.94, 3.392, 3.398), (-8.778, -8.772, 3.62, 3.78)):    # warning labels on its two faces: white, red across the top
        b.box(x0, x1, y0, y1, -5.62, -5.45, WHITE, lod=FINE); b.box(x0 - .001, x1 + .001, y0 - .001, y1 + .001, -5.505, -5.455, "paint_signal_red", lod=FINE)
    [b.box(-8.80, -8.765, 3.385, 3.43, h, h + .05, "metal_pewter", lod=FINE) for h in (-5.62, -6.05, -6.50)]; [b.box(-8.782, -8.770, 3.43, 4.92, h, h + .012, "paint_black", lod=FINE) for h in (-6.55, -5.40)]
    with b.at(-8.27, 2.0, b.ground(-8.27, 2.0)) as p: turn(p, [(.105, -.2), (.105, 1.10), (.085, 1.13), (0, 1.14)], "cloth_gold", n=(14, 6, 0)); p.collide_box(-.11, .11, -.11, .11, 0, 1.1)
    with b.at(6.57, -.60, b.ground(6.57, -.60)) as p:                           # cast-iron bollard at the corner, fluted foot
        turn(p, [(.185, -.15), (.185, .09), (.165, .11), (.12, .15), (.145, .17), (.145, .19), (.115, .22), (.085, .33), (.10, .345), (.10, .365), (.066, .385), (.066, .90), (.071, .91), (.05, .95), (0, .97)], "paint_black", n=(16, 4, 0)); p.collide_box(-.12, .12, -.12, .12, 0, 1)
    for p, q in (((6.1, 0), (6.1, YD[1])), ((-6.1, YD[1]), (-6.1, 0)), ((-6.1, 0), (6.1, 0))): b.collide_quad((*p, -7.8), (*q, -7.8), (*q, -2.7), (*p, -2.7)); b.collide_quad((*q, -7.8), (*p, -7.8), (*p, -2.7), (*q, -2.7))      # the glass stops whoever stands on ground that comes up to the sill
    b.collide_box(6.10, 6.26, 8.45, 8.57, -7.1, -3.6); b.collide_box(6.10, 6.26, 10.64, 10.76, -7.1, -3.6)


def shadows(b):
    """What throws a shadow far away: the walls, the cloth, the leaves; not the glass."""
    box = lambda x0, x1, y0, y1: np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], float)
    for x0, x1, y0, y1, z0, z1 in ((-W_, W_, 0, .2, -7.7, -6.06), (-W_, -W_ + .2, .2, 7.6, -7.4, -6.06), (W_ - .2, W_, .2, 7.6, -7.7, -6.06), (-W_, W_, YC, 16.2, -7.1, -3.16), (-W_, W_, 19.4, YE, -7.0, -3.9), (W_ - .22, W_, 16.2, 19.4, -7.1, -3.17), (-5.5, 5.5, .5, 11.8, -3.14, -3.10), (3.0, 5.8, .4, 6.2, -6.2, -4.9), (-5.8, -3.0, .4, 6.2, -6.2, -5.0)): b.shadow_box(x0, x1, y0, y1, z0, z1)


def far(b):
    """The house beyond 200 m: frame, cloth and the green in it, in about 400 triangles."""
    L = FAR
    for k in range(-8, 9, 2): x = k * FT2; b.quad((x - .06, -.03, SILL), (x + .06, -.03, SILL), (x + .06, -.03, float(roof(x)) - .05), (x - .06, -.03, float(roof(x)) - .05), AL, lod=L)
    for z, xh in ((-5.07, 5.9), (-4.02, 5.9), (-2.98, 5.9), (-1.93, 3.6)): b.quad((-xh, -.02, z - .05), (xh, -.02, z - .05), (xh, -.02, z + .05), (-xh, -.02, z + .05), GV, lod=L)
    for t in (-1, 1):
        for k in range(2, 26, 3):
            y = k * FT2; z0 = SILL if y < 7.6 else (-6.86 if y < 11.3 else -3.1); q = [(t * 6.12, y - .07, z0), (t * 6.12, y + .07, z0), (t * 6.12, y + .07, EAVE), (t * 6.12, y - .07, EAVE)]; b.quad(*(q if t > 0 else q[::-1]), AL, lod=L); q = [(t * 6.2, y - .07, float(roof(6.2)) + .05), (t * 6.2, y + .07, float(roof(6.2)) + .05), (0, y + .07, RIDGE + .05), (0, y - .07, RIDGE + .05)]; b.quad(*(q if t > 0 else q[::-1]), AL, lod=L)
        q = [(t * 5.6, .3, -2.78), (t * 5.6, 15.66, -2.78), (0, 15.66, -1.53), (0, .3, -1.53)]; b.quad(*(q if t > 0 else q[::-1]), "cloth_white", lod=L); b.quad(*(q[::-1] if t > 0 else q), "cloth_white", lod=L)
    r = np.random.default_rng(7); g = Green(9)
    for t in (-1, 1):
        for i in range(26): x, y = t * r.uniform(1.4, 5.7), r.uniform(.4, 6.0); a = r.uniform(0, TAU); h = r.uniform(1.0, 1.7) + (1.4 if abs(x) > 4.3 and y < 2 else 0); c = np.array([np.cos(a), np.sin(a), 0]); g.put([(x, y, TOP + w) + c * u for u, w in ((-.45, 0), (.45, 0), (r.uniform(.2, .6), h * r.uniform(.6, .95)), (r.uniform(-.5, 0), h))], [(0, 1, 2), (0, 2, 3)], np.tile([np.sin(a), -np.cos(a), .6], (4, 1)), .55, True)
    g.draw(b, L)


def greenhouse():
    b = Glasshouse("waterhub", "WaterHub", osm=["node/4457974969"], origin=O_, angle=ANG, floors=(FL,)); b.services = None; b.thrift = "far"
    shell(b); gable(b, 0.0, SILL); gable(b, LEN, -3.10, s=-1, rows=(-1.935, -.855), brace=False)
    with b.at(W_, 0, 0, rot=90) as p: side(p, True)
    with b.at(-W_, 0, 0, rot=-90, mirror=True) as p: side(p, False)
    b.indoors = lambda P: (np.abs(P[:, 0]) < 6.05) & (P[:, 1] > .03) & (P[:, 1] < 16.2) & (P[:, 2] < roof(P[:, 0]) - .03)
    roofs(b); trusses(b); shade(b); planters(b); floor_map(b); control(b); yard(b); grounds(b); shadows(b); far(b)
    n = [plants(b, 0), plants(b, 1)]; print("  plants: triangles", n)
    b.foot_ok(7, "control panel and screens that hang on the wall of the control room, photographs of 2016 and 2023", x=1.3, y=11.9, r=2.5)
    b.foot_ok(11, "the asphalt meets the shop front level (photograph waterhub-front-4): the drawn terrain is 9 cm too low there, a level for the ground module stands in the dossier", x=6.1, y=9.7, r=2)
    b.entrance = (W_ + .1, 9.17); b.pit([(-5.95, .15), (5.95, .15), (5.95, 16.1), (-5.95, 16.1)], FL - .05, open=False); b.pit([(-5.95, 16.1), (5.95, 16.1), (5.95, 19.5), (-5.95, 19.5)], FL); b.pit([(-5.95, 19.5), (5.95, 19.5), (5.95, YE - .15), (-5.95, YE - .15)], -4.30, open=False)
    b.note("WaterHub: north and west side have no photograph; the west side follows the east side and the published plan (doors opposite each other)")
    b.note("WaterHub, yard and tanks: places and heights follow the lidar of 2018, light and dark the aerial of 2025, the names of things the published plan; what the two open casings (one in the yard, one outside before the sliding doors) and the blue-green unit are, and what stands in the white housings, is not known")
    b.note("WaterHub: three of the long rails under the trusses carry lamps (photograph of 2016); that they burn after dark is an assumption")
    b.note("WaterHub: single plants stand by rule within the zones that the photographs show; the marks on the three banners, the drop on the south gable and the two shields on the floor are left out on purpose")
    return b


# ---------------------------------------------------------------------------------------------- the lower site
O2, ANG2 = (-353.84, 540.37), -36.64                                            # west end of the wall between the two rows of wetland cells; x along the rows to the south-east, y to the north-north-east
# Walls and gravel. The lines are those of the published site plan, turned and enlarged as a whole until the raised beds in the lidar of 2018 fit; the two photographs of 2020 solved with them (rms 1.9 of 2560 pixels)
# gave the thickness, 25 cm, and moved the wall between the wetland rows by 3 cm. Heights: lidar, every row lies 5 to 18 cm below the one north of it.
BASIN = dict(r1=(-10.37, [(.17, 9.25), (8.04, 9.59), (8.04, 12.61), (.17, 13.04)]), r2=(-10.49, [(1.74, 6.39), (9.56, 5.88), (9.56, 9.66), (1.74, 9.32)]), r3=(-10.66, [(.08, 2.70), (7.91, 3.05), (7.91, 5.99), (.08, 6.50)]),
             w1=(-10.71, [(1.66, -.15), (9.52, -.70), (9.52, 3.12), (1.66, 2.77)]), w2=(-10.85, [(0, -3.77), (7.76, -3.51), (7.76, -.58), (0, -.03)]))   # gravel, middle lines of the walls round it
WALL = [(-10.22, [[(.17, 9.25), (8.04, 9.59), (8.04, 12.61), (.17, 13.04), (.17, 9.25)], [(8.04, 9.59), (9.685, 9.665)]]),
        (-10.34, [[(1.74, 9.32), (1.74, 6.39), (9.56, 5.88), (9.56, 9.66)], [(-.045, 6.508), (1.74, 6.39)]]),
        (-10.51, [[(.08, 6.50), (.08, 2.70), (9.645, 3.125)], [(7.91, 3.05), (7.91, 5.99)]]),
        (-10.65, [[(-.125, -.021), (9.52, -.70), (9.52, 3.12)], [(1.66, -.15), (1.66, 2.77)], [(5.31, -.41), (5.46, 2.94)]]),
        (-10.80, [[(0, -.03), (0, -3.77), (7.76, -3.51), (7.76, -.58)], [(3.77, -3.64), (3.84, -.30)]])]
RISER = [(2.31, -1.11, .21), (4.66, -.96, .21), (4.82, .43, .21), (6.20, .37, .21)]  # filling and draining pipes of the wetland cells: the first one after a photograph, the others after the plan
SLAB, PAD, GREYS, DEEP = -10.97, -10.95, "concrete_smooth", .78


# Horsetail in every cell: number of stems, height, share of them between the thick places, the thick places (x, y, radius, how dense)
STAND = dict(r3=(3700, 1.12, .45, [(1.3, 4.6, 1.4, 1), (3.4, 4.2, 1.4, 1), (5.5, 4.5, 1.5, 1), (7.2, 4.3, 1.0, .9)]),
             w1=(4200, 1.12, .09, [(2.45, .5, .65, 1), (2.9, 1.7, .8, .9), (4.2, 2.0, .9, 1), (6.4, 1.3, .8, 1), (7.4, .8, 1.1, 1), (8.6, 1.7, 1.0, 1), (6.0, .3, .5, .8), (8.9, .1, .7, .8), (7.2, 2.1, .7, 1)]),
             w2=(1300, .92, .12, [(2.6, -.48, .30, 1), (3.2, -.55, .30, 1), (2.15, -1.7, .6, .7), (2.9, -2.2, .9, .8), (3.3, -.7, .4, .5), (5.2, -2.7, .8, .8), (6.6, -1.7, 1.0, .9), (7.2, -2.7, .5, .7)]),
             r2=(2000, 1.05, .22, [(3.0, 7.9, 1.1, 1), (7.4, 7.9, 1.1, 1), (9.0, 7.0, .8, 1), (5.2, 7.4, .9, .7), (2.3, 6.9, .5, .7)]),
             r1=(1500, 1.0, .18, [(1.2, 11.7, 1.0, 1), (6.9, 10.9, 1.1, 1), (4.0, 12.2, .9, .7), (3.4, 10.2, .7, .7)]))


COVER = dict(r1=.72, r2=.72, r3=.70, w1=.52)                                   # share of the gravel that low growth hides (aerial of October 2025)


def thick(k, Q):
    """How thick the stems stand in cell k at the points Q, 0 to 1."""
    S = np.array(STAND[k][3], float); Q = np.asarray(Q, float); return np.clip(STAND[k][2] + (S[:, 3] * np.exp(-((Q[:, None, 0] - S[:, 0]) ** 2 + (Q[:, None, 1] - S[:, 1]) ** 2) / S[:, 2] ** 2)).sum(1), 0, 1)


def gravel(b, k, g, z, step, lod):
    """Gravel of a cell in small pieces: darker where the stems stand thick (their shade, moss, rotten stalks), without an edge anywhere. Where the growth of 2025 has closed over it (COVER), most
    pieces are the green of low leaves in the shade, so that from above no bare stone shines between the clumps."""
    from shapely import contains_xy
    from shapely.geometry import MultiPoint
    from shapely.ops import triangulate
    r = np.random.default_rng(5); o = np.array(g.exterior.coords)[:-1]; R = [a + (c - a) * t for a, c in zip(o, np.roll(o, -1, 0)) for t in np.arange(0, 1, 1 / max(1, round(np.hypot(*(c - a)) / step)))]
    lo, hi = o.min(0), o.max(0); G = np.array([(x + (j % 2) * step / 2, y) for j, y in enumerate(np.arange(lo[1], hi[1], step * .866)) for x in np.arange(lo[0], hi[0], step)]); G = G + r.uniform(-.22, .22, G.shape) * step; q = g.buffer(-.55 * step); G = G[contains_xy(q, G[:, 0], G[:, 1])] if q.area > 0 else G[:0]
    T = [np.array(t.exterior.coords)[:3] for t in triangulate(MultiPoint(np.r_[R, G])) if g.contains(t.representative_point())]; T = np.array([t if np.cross(t[1] - t[0], t[2] - t[0]) > 0 else t[::-1] for t in T]); V, I = np.unique(np.round(T.reshape(-1, 2), 6), axis=0, return_inverse=True)
    d = thick(k, V); I = I.reshape(-1, 3); N = np.tile([0, 0, 1.0], (len(V), 1)); P = np.c_[V, np.full(len(V), z)]; wave = .5 + .28 * np.sin(2.3 * V[:, 0] + 1.4 * np.sin(1.9 * V[:, 1])) + .22 * np.sin(3.1 * V[:, 1] + 1.1 * np.sin(2.7 * V[:, 0])); green = wave[I].mean(1) < COVER.get(k, 0)
    b.emit(P, I, N, V, "asphalt", 150 - 150 * d + r.uniform(-9, 9, len(V)), None, lod)
    if green.any() and lod == FINE: b.emit(P + (0, 0, .015), I[green], N, V, "leaf_green", 40 + 90 * wave + r.uniform(-20, 20, len(V)), None, lod)      # over the gravel: peep.py looks through leaves


def basins(b, thick=.25):
    """The concrete walls of the three hydroponic reactors and of the four wetland cells with their broken edges, gravel in them, the lid of the clarifier, the pad of the cabinets."""
    from shapely.geometry import LineString, Point, Polygon
    from shapely.geometry.polygon import orient
    from shapely.ops import unary_union
    done = Polygon(); part = []; ways = lambda g: [k for k in getattr(g, "geoms", [g]) if k.geom_type == "Polygon" and k.area > .004]
    for top, L in WALL: u = unary_union([LineString(q).buffer(thick / 2, cap_style="flat", join_style="mitre") if q[0] != q[-1] else Polygon(q).buffer(thick / 2, join_style="mitre").difference(Polygon(q).buffer(-thick / 2, join_style="mitre")) for q in L]); part.append((top, u.difference(done))); done = done.union(u)
    cells = [(z, Polygon(q).difference(done)) for z, q in BASIN.values()]; borders = [q.boundary for _, q in cells + part]
    for lod, cut in ((FINE, .035), (COARSE, 0)):
        for top, u in part:
            for g in ways(u):
                g = orient(g.simplify(.004)); out = []
                for r in (np.array(k.coords)[:-1] for k in (g.exterior, *g.interiors)):
                    n = len(r); d = np.roll(r, -1, 0) - r; l = np.hypot(*d.T); d = d / l[:, None]; o = np.c_[d[:, 1], -d[:, 0]]; m = (r + np.roll(r, -1, 0)) / 2 + o * .03; over = [any(z > top and q.contains(Point(p)) for z, q in part) for p in m]; c = np.array([0 if v else cut for v in over]); P = []
                    for i in range(n):                                          # corners of the top: the lines of both edges, moved inward by the bevel
                        j = i - 1; A = np.array([o[j], o[i]]); w = np.array([o[j] @ r[i] - c[j], o[i] @ r[i] - c[i]]); P.append(np.linalg.solve(A, w) if abs(np.linalg.det(A)) > .05 else r[i] - o[i] * c[i])
                    P = np.array(P); out.append(P)
                    for i in range(n):
                        if over[i]: continue
                        a, e = r[i], r[(i + 1) % n]; zc = top - cut
                        if cut: b.quad((*a, zc), (*e, zc), (*P[(i + 1) % n], top), (*P[i], top), GREYS, lod=lod, tint=205)
                        line = LineString([a + o[i] * .03, e + o[i] * .03]); t = sorted({0.0, l[i], *(round(line.project(Point(q)), 3) for k in borders for x in [line.intersection(k)] for q in ([x] if x.geom_type == "Point" else [v for v in getattr(x, "geoms", []) if v.geom_type == "Point"]) for q in q.coords)})
                        for t0, t1 in zip(t, t[1:]):                             # each stretch goes down to what lies beside it: gravel, a lower wall, the ground outside
                            if t1 - t0 < .012: continue
                            p, q = a + d[i] * t0, a + d[i] * t1; m = Point((p + q) / 2 + o[i] * .03); gz = next((z for z, k in cells if k.contains(m)), None); nz = next((z for z, k in part if k.contains(m)), None); lo = [nz - .05] * 2 if nz is not None else [gz - .04] * 2 if gz is not None else [min(b.ground(*v), top - .25) - .4 for v in (p, q)]
                            if lo[0] < zc: b.quad((*p, lo[0]), (*q, lo[1]), (*q, zc), (*p, zc), GREYS, lod=lod, tint=160)
                b.poly(np.c_[out[0], np.full(len(out[0]), top)], GREYS, holes=[np.c_[k, np.full(len(k), top)] for k in out[1:]], lod=lod, tint=180)
    for z, q in cells:
        for g in ways(q): g = orient(g); k = next(k for k, v in BASIN.items() if v[0] == z); gravel(b, k, g, z, .36, FINE); gravel(b, k, g, z, 1.0, (1,)); r = np.array(g.exterior.coords)[:-1]; b.poly(np.c_[r, np.full(len(r), z)], "asphalt", lod=FAR, tint=60)
    LID, BASE = [(-.25, -7.30), (7.95, -7.30), (7.87, -3.63), (-1.25, -3.94)], [(-3.05, -3.55), (-.78, -3.55), (-.78, 3.62), (-3.05, 3.62)]    # lid of the clarifier; pad of the cabinets
    # the drawn ground goes down under all of it: one pit for the beds and the lid beside them, its rim in the middle of the outer walls, one for the pad
    for q, z in ((unary_union([unary_union([done, *(q for _, q in cells)]).buffer(-thick / 2, join_style="mitre"), Polygon(LID).buffer(-.04, join_style="mitre"), LineString([(.12, -3.84), (7.70, -3.58)]).buffer(.16, cap_style="flat")]), SLAB - .08), (Polygon(BASE).buffer(-.04, join_style="mitre"), PAD - .08)):
        for g in ways(q): b.pit(np.array(orient(g.simplify(.01)).exterior.coords)[:-1], z, open=False)
    for g in ways(unary_union([done, *(q for _, q in cells)]).buffer(.02, join_style="mitre")):
        r = np.array(orient(g.simplify(.03)).exterior.coords)[:-1]
        for p, q in zip(r, np.roll(r, -1, 0)): b.collide_quad((*p, b.ground(*p) - .3), (*q, b.ground(*q) - .3), (*q, -9.75), (*p, -9.75))   # nobody wades through the reeds
    def slab(o, z, tint):
        o = np.array(o, float); b.poly([(x, y, z) for x, y in o], GREYS, lod=ALL, tint=tint); [b.quad((*p, z - .5), (*q, z - .5), (*q, z), (*p, z), GREYS, lod=ALL, tint=150) for p, q in zip(o, np.roll(o, -1, 0))]; b.collide([(x, y, z) for x, y in o], [(0, i, i + 1) for i in range(1, len(o) - 1)])
    slab(LID, SLAB, 185); slab(BASE, PAD, 170)
    b.quad((1.03, -7.29, SLAB + .004), (1.045, -7.29, SLAB + .004), (1.045, -3.87, SLAB + .004), (1.03, -3.87, SLAB + .004), "paint_charcoal", lod=FINE)                 # joint between the lid of the clarifier and the paving
    yard = Polygon([(-.80, -3.90), (3, -3.6), (3, 3.2), (.6, 3.2), (.6, 6.3), (-.80, 6.3)]).difference(unary_union([done, *(q for _, q in cells)]).buffer(-.02))      # dark gravel between the pad and the beds
    for i in range(12):
        for g in ways(yard.intersection(Polygon([(-2, -4 + .9 * i), (4, -4 + .9 * i), (4, -3.1 + .9 * i), (-2, -3.1 + .9 * i)]))):
            if g.centroid.x > 1.7: continue
            r = np.array(orient(g).exterior.coords)[:-1]; b.poly([(x, y, b.ground(x, y) + .014) for x, y in r], "asphalt", lod=ALL, tint=140)


def lids(b):
    """Pipes of the wetland cells, the lids of the reuse tank below, of the clarifier and of the two pump stations."""
    for i, (x, y, r) in enumerate(RISER):
        with b.at(x, y, -10.73 if y < 0 else -10.60) as p: turn(p, [(r, -.20), (r, -.035)], "roof_copper", n=(16, 8, 0), caps=False, tint=40); turn(p, [(r + .025, -.045), (r + .025, -.01), (r + .01, 0), (0, .01)], "roof_copper", n=(16, 8, 0), tint=100)
    with b.at(2.10, -.42, -10.76) as p: turn(p, [(.057, -.12), (.057, -.03), (.075, -.03), (.075, 0), (0, .004)], "paint_white", n=(12, 6, 0), caps=False)
    with b.at(.885, 1.27, b.ground(.885, 1.27) + .035) as p: turn(p, [(.42, -.1), (.42, 0), (.40, .012), (0, .012)], "paint_charcoal", n=(20, 10, 0)); [p.box(-.33, .33, y - .012, y + .012, .012, .018, "metal_pewter", skip="D", lod=FINE, tint=60) for y in (-.18, -.06, .06, .18)]
    def hatch(x, y, w, d, z, leaves=1):
        with b.at(x, y, z) as p:
            p.box(-w / 2 - .06, w / 2 + .06, -d / 2 - .06, d / 2 + .06, -.1, .020, "metal_pewter", skip="D", lod=MID)
            for k in range(leaves): a = -w / 2 + w / leaves * k; p.box(a + .006, a + w / leaves - .006, -d / 2, d / 2, .02, .034, "metal_panel_light", skip="D", lod=MID, tint=150); p.box(a + w / leaves / 2 - .07, a + w / leaves / 2 + .07, -d / 2 + .06, -d / 2 + .09, .034, .040, "metal_taupe", skip="D", lod=FINE)
    hatch(5.2, -5.5, 1.5, .9, SLAB, 2); hatch(7.36, -3.16, .36, .36, -10.80)
    for x, y, r, w in ((10.04, -5.29, 1.23, .8), (12.60, -9.30, 1.10, .9)):
        z = max(b.ground(x + dx, y + dy) for dx in (-r, 0, r) for dy in (-r, 0, r)) + .03
        with b.at(x, y, z, rot=20) as p: turn(p, [(r, -.6), (r, -.03), (r - .03, 0), (0, 0)], GREYS, n=(28, 14, 8), tint=105); p.box(-w / 2, w / 2, -w / 2, w / 2, 0, .020, "metal_panel_light", skip="D", lod=MID, tint=150); p.box(-.006, .006, -w / 2 + .03, w / 2 - .03, .020, .030, "metal_taupe", skip="D", lod=FINE); p.collide_box(-.7 * r, .7 * r, -.7 * r, .7 * r, -.4, 0)


def cabinets(b):
    """Two outdoor cabinets west of the beds: nine sections of switchgear in dark blue under a pale cap (the sports lettering on it is left out), and a lower one wrapped in a picture of plants."""
    C = "paint_navy"; g = PAD
    with b.at(-1.65, -3.235, 0, rot=90.2) as p:
        W, D, z1, z0, n = 5.13, 1.10, -8.70, PAD + .06, 9; s = W / n; p.box(.03, W - .03, .03, D - .03, g - .02, z0, "paint_charcoal", skip="DT", lod=ALL); p.box(0, W, 0, D, z0, z1, C, skip="T", lod=ALL, tint=150)
        for i in range(n):
            x = i * s; p.box(x + .007, x + s - .007, -.018, 0, z0 + .05, z1 - .03, C, skip="B", lod=FINE, tint=205); p.box(x + s - .076, x + s - .048, -.056, -.018, z1 - 1.195, z1 - 1.055, "metal_panel_light", skip="B", lod=FINE)
            if 2 < i < 7: [p.slab([(-.080, z1 - c), (-.018, z1 - c), (-.018, z1 - a), (-.080, z1 - a - .05)], x + .05, x + s - .05, C, lod=MID, tint=235) for a, c in ((.42, .70), (1.57, 1.86))]
        p.box(-.05, W + .05, -.08, D + .05, z1, z1 + .035, "paint_white", lod=ALL); [p.box(i * s - .025, i * s + .025, -.086, D + .055, z1 + .012, z1 + .052, "paint_white", skip="D", lod=FINE) for i in range(n + 1)]
        p.pipe([(W, .30, -9.93), (W + .27, .30, -9.93)], .04, "paint_teal", n=(10, 6, 0), caps=False); p.collide_box(-.05, W + .05, -.10, D + .05, g - .4, z1); p.shadow_box(0, W, 0, D, g, z1)
    with b.at(-1.61, 2.165, 0, rot=90.2) as p:
        W, D, z1, z0 = 1.15, 1.10, -9.18, PAD + .06; p.box(.03, W - .03, .03, D - .03, g - .02, z0, "paint_charcoal", skip="DT", lod=ALL); p.box(0, W, 0, D, z0, z1 - .03, "spandrel_teal", skip="T", lod=ALL, tint=245); p.box(-.015, W + .015, -.015, D + .015, z1 - .03, z1, "paint_white", lod=ALL, tint=110); p.collide_box(0, W, -.05, D, g - .4, z1); p.shadow_box(0, W, 0, D, g, z1)
        for x in (.07, W - .07): a = np.linspace(0, TAU, 9); p.pipe([(x + .038 * np.cos(q), .03, z1 + .042 + .038 * np.sin(q)) for q in a], .010, "metal_panel_light", n=(5, 0, 0), caps=False)
        p.box(.20, .32, .02, .14, z1, z1 + .035, "paint_white", skip="D", lod=FINE); mural(p, W, z0, z1 - .03)
        for o, y, q, seed in ((0, D, -90, 5), (W, 0, 90, 6)):
            with b.at(o, y, 0, rot=q) as e: mural(e, D, z0, z1 - .03, seed, 16)


def mural(p, W, z0, z1, seed=21, leaves=40):
    """The picture on the lower cabinet, free after its photograph: dark undergrowth, broad leaves and thin twigs before a pale sky, a few violet flowers. Cut like paper: every piece without what lies over it, all in one plane."""
    from shapely.geometry import Polygon, box
    from shapely.geometry.polygon import orient
    r = np.random.default_rng(seed); H = z1 - z0; X = np.linspace(0, W, 8); frame = box(.012, .012, W - .012, H - .012); T = H * (.40 + .10 * np.sin(X * 7 + seed) + r.uniform(-.05, .05, 8)); L = [(Polygon([(0, 0), (W, 0), *zip(X[::-1], T[::-1])]), "paint_green", 110, 128)]
    for i in range(8):                                                          # twigs
        x, h, a, l = r.uniform(.1, W - .1), H * r.uniform(.25, .6), r.uniform(.5, 2.6), r.uniform(.4, .8); d = np.array([np.cos(a), np.sin(a)]); e = np.array([-d[1], d[0]]); q = np.array([x, h]); L.append((Polygon([q - e * .006, q + d * l * .5 + e * .048, q + d * l + e * .02, q + d * l * .5 + e * .060]), "paint_green", 90, 128))
    for i in range(leaves):                                                     # leaves: the lower the more
        t = i / (leaves - 1); x, h = r.uniform(.06, W - .06), H * (.10 + .78 * t * r.uniform(.55, 1)); l, w, a = r.uniform(.18, .38), r.uniform(.022, .058), r.uniform(.4, 2.75); d, e = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
        L.append((Polygon([np.array([x, h]) + d * l * u + e * w * v for u, v in ((-.5, 0), (-.1, -1), (.25, -.7), (.5, 0), (.25, .7), (-.1, 1))]), ("terracotta_green", "leaf_green", "paint_teal", "leaf_green")[i % 4], int(r.uniform(120, 250)), int(TONES[r.integers(60, 255)])))
    for i in range(6): x, h = r.uniform(.08, W - .08), H * r.uniform(.3, .86); a = np.arange(6) / 6 * TAU; L.append((Polygon([(x + .04 * np.cos(q), h + .04 * np.sin(q)) for q in a]), "concrete_mauve", 40, 128))
    over = Polygon()
    for q, m, t, k in L[::-1]:
        v = q.intersection(frame).difference(over); over = over.union(q)
        for g in getattr(v, "geoms", [v]):
            if g.geom_type != "Polygon" or g.area < .0004: continue
            g = orient(g.simplify(.002)); R = [[(x, -.004, z0 + z) for x, z in np.array(k_.coords)[:-1]] for k_ in (g.exterior, *g.interiors)]; p.poly(R[0], m, holes=R[1:], lod=MID if m == "paint_green" and t == 110 else FINE, tint=t, seed=k)


def beds(b, lod):
    """Horsetail (Equisetum) as high as a chest stands in most cells, thick on both sides of the walls; clumps of half dry grass fill the west end of the southern row, palmettos lean over its partition
    (photographs of April 2020). The two reactors in the north are on no photograph: they get the horsetail that has taken all the others, with arrow arum and iris of the published list between."""
    from matplotlib.path import Path as Outline
    from shapely.geometry import Polygon
    fine = lod == 0; new = LEAF == "leaf_bright"; low = .32 if new else 1.                      # out in the sun, seen from the front, the young green of the glasshouse would shine like paint: the dark end of its tones
    lime = Green(32, "leaf_green" if new else "paint_lime", dim=None if new else 10); g, dry, cone, dead = Green(31), Green(33, "wood_silver"), Green(34, "paint_umber"), Green(35, "wood_ipe"); fan = Green(38, young=None if new else lime, share=.20); r = np.random.default_rng(8); L = dict(lod=lod)
    inner = {k: np.array(Polygon(q).buffer(-.145, join_style="mitre").exterior.coords)[:-1] for k, (_, q) in BASIN.items()}; ground = {k: z for k, (z, _) in BASIN.items()}; blocked = [(x, y, q + .05) for x, y, q in RISER] + [(2.10, -.42, .10), (7.36, -3.16, .3)]
    def free(Q): x, y = Q[:, 0], Q[:, 1]; north = y > .025 - .0704 * x; return np.all([np.hypot(x - u, y - v) > w for u, v, w in blocked], 0) & ((y > 3) | (np.abs(x - np.where(north, 5.31 + (y + .41) * .045, 3.77 + (y + 3.64) * .021)) > .15))   # not on a pipe, not on a partition
    def stand(k, seed, tint=.62 * low):
        """The stems of cell k. Every one is one triangle (and its back), on its foot or on its point; near the walls some carry the brown cone."""
        n, h = STAND[k][:2]; z = ground[k]; rr = np.random.default_rng(100 + seed); dens = lambda Q: thick(k, Q); rim = Outline(np.array(Polygon(inner[k]).buffer(-.45, join_style="mitre").exterior.coords))
        ok = lambda Q: (dens(Q) > rr.uniform(size=len(Q))) & free(Q); edge = lambda Q: ok(Q) & ~rim.contains_points(Q); core = lambda Q: ok(Q) & rim.contains_points(Q); tall = lambda Q: h * (.62 + .38 * dens(Q)); flat = lambda Q: np.full(len(Q), z); q = dict(lod=lod)
        if fine:
            for c, m, br, kp, sd, w, tp in ((g, .11, tint, edge, 3, .0062, cone), (lime, .02, .72, edge, 3, .0052, cone), (g, .23, tint, edge, 3, .0060, None), (g, .24, tint, core, 3, .0085, None), (g, .11, tint, edge, 1, .0075, None), (g, .13, tint, core, 1, .0105, None), (lime, .06, .72, edge, 3, .0050, None), (lime, .08, .72, core, 3, .0065, None), (dry, .02, .6, ok, 3, .0050, None)): horsetail(c, inner[k], tall, flat, int(n * m * (1 if k == "w2" else .76)), w=w, bright=br, sides=sd, keep=kp, tip=tp, back=True, **q)      # between the broad leaves of 2025 fewer stems will do
        else:
            for c, m, br, sd, w in ((g, .050, tint, 1, .066), (g, .033, tint, 3, .050), (lime, .022, .72, 3, .026)): horsetail(c, inner[k], tall, flat, int(n * m * (1 if k == "w2" else .72)), w=w, bright=br, sides=sd, keep=ok, back=True, **q)
    for i, k in enumerate(STAND): stand(k, i + 1)
    def places(k, n, gap, x0=-9, x1=99):
        P = Outline(inner[k]); lo, hi = inner[k].min(0), inner[k].max(0); Q = []
        for q in r.uniform(lo, hi, (n * 40, 2)):
            if len(Q) < n and x0 < q[0] < x1 and P.contains_point(q) and all(np.hypot(*(q - v)) > gap for v in Q) and free(q[None])[0]: Q.append(q)
        return Q
    for x, y in places("w2", 19, .27, 0, 1.75): tuft(g, x, y, ground["w2"], r.uniform(.60, .95), 22, .40, w=.0050, bright=.58 * low, **L); tuft(dry, x, y, ground["w2"], r.uniform(.75, 1.10), 9, .34, w=.0045, bright=.6 * low, rise=(1.15, 1.5), fall=(-.3, .9), **L)
    for x, y in places("w1", 5, .5, 1.7, 5.2): tuft(g, x, y, ground["w1"], r.uniform(.5, .8), 24, .38, w=.0050, bright=.6 * low, **L)
    for x, y, h, s, n in ((4.12, -1.22, .52, .56, 9), (4.06, -1.80, .62, .52, 8), (4.72, -2.05, .46, .50, 7), (3.50, -1.32, .40, .46, 6)): fanpalm(fan, x, y, ground["w2"] - .04, h, s, n if fine else 4, bright=.90 * low, fingers=13, blunt=True, **L)
    for k, n, h, s in (("r1", 20, (.42, .84), .30), ("r2", 9, (.40, .76), .27)):
        for x, y in places(k, n if fine else n // 2, .40): arum(g, x, y, ground[k], r.uniform(*h), s, 4, bright=.64 * low, **L)
    for k, n in (("r1", 13), ("r2", 9), ("w1", 4)):
        for x, y in places(k, n, .5, 1.7 if k == "w1" else -9, 5.2 if k == "w1" else 99): tuft(g, x, y, ground[k], r.uniform(.6, .85), 10, .16, w=.015, bright=.68 * low, rise=(1.25, 1.5), fall=(.7, 1.4), **L)
    # five summers later: the aerial of October 2025 shows the three reactors and most of w1 closed over with bright green that hangs across the walls, thinner grass in w2. Which plants, one cannot see: clumps of broad arching leaves
    wild, low_, mid = Green(43), Green(44, "leaf_green", dim=110), Green(45, "leaf_green", dim=250)
    for k, n, h, R, gap in (("r1", 15, 1.10, .85, .85), ("r2", 15, 1.10, .85, .85), ("r3", 14, 1.10, .85, .85), ("w1", 9, .85, .70, .8), ("w2", 7, .55, .5, .8)):
        for x, y in places(k, n, gap, 1.6 if k == "w1" else -9): tuft(wild, x, y, ground[k], h * r.uniform(.72, 1.05), 22 if fine else 36, R * r.uniform(.8, 1.1), w=.020 if fine else .0165, bright=r.uniform(.72, .95) * (.62 if new else 1), rise=(.75, 1.4), fall=(-.9, .35), **L)
        if k == "w2": continue
        if fine: carpet(wild, inner[k], ground[k], 135, h=.62, L=.50, w=.085, bright=.60 * (.62 if new else 1), **L)
        else: c = np.mean(BASIN[k][1], 0); hedge(low_, c + (np.array(BASIN[k][1]) - c) * (.965, .915), ground[k], .56 if k[0] == "r" else .40, nx=15, ny=5, seed=50 + ord(k[1]), bright=.40, top=mid)         # from afar one rough dark surface, the clumps stand in it
    if fine:
        for k, n in (("w1", 170), ("w2", 170), ("r3", 40), ("r2", 40), ("r1", 30)): litter(dry, inner[k], ground[k], n, keep=free, tint=165); litter(dead, inner[k], ground[k], n // 2, L=(.03, .09), w=.011, bright=.45, keep=free, tint=60)
    C = [g, lime, dry, cone, dead, fan, wild, low_, mid]; [q.draw(b, FINE if fine else (1,)) for q in C]; return sum(q.count for q in C)


def wetlands():
    b = Glasshouse("waterhub-wetlands", "WaterHub, outdoor reactors and wetland cells", osm=[], origin=O2, angle=ANG2); b.services = None; b.thrift = "far"
    from matplotlib.path import Path as Outline
    P_ = {k: Outline(np.array(q)) for k, (_, q) in BASIN.items()}
    def deep(P):                                                                # what the light bake cannot see: thousands of stems over the gravel
        f = np.ones(len(P))
        for k, o in P_.items(): i = o.contains_points(P[:, :2]); f[i] = 1 - DEEP * thick(k, P[i])
        return f
    b.deep = deep; basins(b); lids(b); cabinets(b); n = [beds(b, 0), beds(b, 1)]; print("  plants: triangles", n)
    g, top, pale = Green(41, "leaf_green", dim=140), Green(42, "leaf_green", dim=255), Green(46, "concrete_mossy", dim=100)                                       # from 150 m: closed dark green; the southern row is gravel with two clumps
    for i, (k, (z, q)) in enumerate(BASIN.items()): c = np.mean(q, 0); hedge(pale if k == "w2" else g, c + (np.array(q) - c) * (.955, .90), z, (.80, .90, 1.0, .95, .16)[i], seed=30 + i, bright=.55, top=None if k == "w2" else top)
    for i, (x0, x1, y0, y1, h) in enumerate(((3.35, 5.0, -2.45, -.95, .75), (.35, 1.7, -3.1, -.6, .70), (6.2, 7.2, -3.0, -1.9, .45))): hedge(g, [(x0, y0 + .3), (x1 - .4, y0), (x1, y1 - .4), (x0 + .3, y1)], BASIN["w2"][0], h, 2, 1, seed=40 + i, bright=.55, top=top)
    g.draw(b, FAR); top.draw(b, FAR); pale.draw(b, FAR)
    b.shadow_box(.17, 8.04, 9.3, 12.7, -11.6, -10.22); b.shadow_box(.1, 9.4, 2.8, 9.3, -11.2, -10.5)
    b.foot_ok(12, "beds in the open air, nobody goes in")
    b.note("WaterHub, lower site: place, size and heights of the beds follow the published site plan laid over the lidar of 2018 and two photographs of 2020")
    b.note("WaterHub, lower site: the clumps of broad leaves over the horsetail stand for the growth that the aerial of 2025 shows; kinds and single plants are not known")
    b.note("WaterHub, lower site: no photograph shows the two northern reactors, the clarifier's lid east of its first metre and the pump stations: the plants there come from the published plant list, the hatch on the clarifier is a guess")
    return b


BUDGET = (60000, 9000, 900)


def build(): return [greenhouse(), wetlands()]


if __name__ == "__main__":
    for q in build(): q.save(budget=BUDGET, check="--check" in sys.argv)
