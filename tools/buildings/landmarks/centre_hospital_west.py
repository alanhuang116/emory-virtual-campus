"""West part of Emory University Hospital, toward the Quad: two storeys with a colonnade and the round canopy of the entrance (about 2004), the raw concrete block of the
1970s with its landing pad, the tower with ribbons of glass, court building and link to the Annex. Way 61494982; the old front on Clifton Road is centre_hospital.py.

Frame and sources as there: x along Clifton Road to the south-south-east, y toward the street, z height minus 280 m; this side looks to -y."""
import os, sys
sys.path.insert(0, os.environ.get("EMORY_KIT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit.openings import _cuts, _tilt
from _hospital_gravel import DARK, Shade, gravel, paint
from centre_hospital import pad, COL, FRAME, METAL, RAW, STONE, W, WHITE, WING, level, mass, rect, run
import numpy as np
from shapely.geometry import Polygon, box

BROWN, TEAL, AGED = "metal_taupe", "spandrel_teal", "concrete_cast"      # AGED: the same concrete on the side of the street and on the crown, darker with rain and algae (aerials of 2024)
GRAV, TAN = "roof_gravel_tan", 175                            # gravel of the younger roofs, and its tint (aerial of 2025: 159/140/124 on the concrete block, 167/147/130 on the court building)
MOSSY, SHADY = paint(91), paint(95)                           # lower roofs of the tower, brown with moss (95/85/71), and the one at the lane that hardly sees the sun
# brightness of the roofs that are not even, read off the aerial of 2025 (see _hospital_gravel.py)
FRONT = Shade(28, -136, 4, ("...................vur.", "...............wvvussrq", "...........uuvtpnlilln", "...........vvttqnihgfift", "..........mrutpmhfijjnps", "...r....ssvsrqonnppppu."))
ROUND = Shade(34, -144, 4, ("...ortttv", "ggfloprrv", ".hggikkmo", "..ikj...s"))
BLOCK = Shade(38, -120, 4, ("jk", "ki", "gf", "mn", "or"), also=[(x, y, 146) for x in (48.5, 52.5) for y in range(-138, -110, 4)] + [(44.5, y, 112) for y in (-112, -116)])
SLAB = Shade(20, -73, 3.25, ("hfdeefffee", "poolmjefed", "nnoonnlljg", "nnikijifhg", "ighggfegff"), gravels=DARK)
U = lambda k: 63.02 + 3.487 * k                               # columns of the west front, k = -8 .. 13
F = lambda k: 23.35 + 3.95 * k                                # floors of the glass ribbon tower


def side(b, pts, x0, x1, mat, **kw):
    """Side view (y, z), any direction, drawn from x0 to x1."""
    q = np.array(pts, float); a, c = q.T; b.slab([tuple(p) for p in (q if (a * np.roll(c, -1) - np.roll(a, -1) * c).sum() < 0 else q[::-1])], x0, x1, mat, **kw)


def joints(f, us=(), zs=(), lo=None, hi=None, w=.014):
    """Open joints of wall panels: thin dark lines, near the camera only. zs: heights, or (height, u0, u1)."""
    for u in us:
        with f.on(u, 0) as p: p.quad((-w / 2, -.01, lo), (w / 2, -.01, lo), (w / 2, -.01, hi), (-w / 2, -.01, hi), "sign_dark", lod=FINE)
    for z in zs:
        z, a, c = z if isinstance(z, tuple) else (z, 0, f.L)
        with f.on(0, z) as p: p.quad((a, -.01, 0), (c, -.01, 0), (c, -.01, w), (a, -.01, w), "sign_dark", lod=FINE)


def slats(b, x0, x1, y0, y1, z, pitch=.217, lean=.10, h=.10, mat=COL):
    """Leaning strips across a gap, seen from both sides; farther away every seventh one, seven times as wide."""
    for l, s in ((0, 1), (1, 7)):
        x = np.arange(x0 + pitch * s / 2, x1, pitch * s); a = lean * s / 2; n = len(x); o = np.ones(n)
        q = np.stack([np.c_[x - a, o * y0, o * z], np.c_[x + a, o * y0, o * (z + h)], np.c_[x + a, o * y1, o * (z + h)], np.c_[x - a, o * y1, o * z]], 1)
        i = np.arange(n)[:, None, None] * 4; I = np.concatenate([i + np.array([[0, 1, 2], [0, 2, 3]]), i + np.array([[2, 1, 0], [3, 2, 0]])]).reshape(-1, 3); b.tris(q.reshape(-1, 3), I, mat, crease=1, lod=(l,))


def rim(b, path, z0, z1, thick=.25, mat=METAL, tint=140, lod=ALL):
    """Parapet on a wall that ends at z0: outer face, top and inner face. path as the wall runs, the building on its left."""
    b.sweep(path, Profile(0, 0).to(0, z1 - z0).to(-thick, z1 - z0).to(-thick, 0), mat, z=z0, tint=tint, bevel=0, lod=lod, tol=(0, 0, 0), min_out=(0, 0, 0), path_tol=(0, 0, 0))


# ---------------------------------------------------------------- side toward the Quad
def shelf(p, w=1.86):
    """White sunshade in front of a tall window."""
    p.box(-w / 2, w / 2, -.76, -.71, 0, .19, FRAME, lod=MID)
    for s in (-1, 1): p.box(s * w / 2 - (.05 if s > 0 else 0), s * w / 2 + (.05 if s < 0 else 0), -.71, .2, .02, .17, FRAME, skip="F", lod=FINE)
    for y in np.arange(-.64, .1, .15): p.quad((-w / 2, y, .03), (w / 2, y, .03), (w / 2, y + .09, .15), (-w / 2, y + .09, .15), FRAME, lod=FINE); p.quad((w / 2, y, .03), (-w / 2, y, .03), (-w / 2, y + .09, .15), (w / 2, y + .09, .15), FRAME, lod=FINE)


def ladder(b, p, q, d, z0=10.84, z1=11.07, step=.88):
    """Edge of the roof with an opening every .88 m."""
    p, q = np.array(p, float), np.array(q, float); L = float(np.hypot(*(q - p))); h = z1 - z0
    with b.at(*p, z0, rot=float(np.degrees(np.arctan2(*(q - p)[::-1])))) as a:
        a.box(0, L, 0, .17, 0, h, COL, lod=FINE); a.box(0, L, d - .12, d, 0, h, COL, lod=FINE); a.box(0, L, 0, d, 0, h, COL, lod=COARSE)
        for x in np.arange(step * .7, L, step): a.box(x - .16, x + .16, .17, d - .12, 0, h, COL, skip="FB", bevel=0, lod=FINE)


def west_low(b):
    """Two storeys along the brick path: solid wall with a trough on top in the north, colonnade in the south, both under one ribbon of glass."""
    lo = [(22.4, -134), (27.3, -159.7), (34.5, -157.9), (34.5, -161.1), (56.72, -161.1), (56.72, -157.3)]
    a = run(b, lo, 7.66, mat=W, closed=False, name="north wall"); b.sweep([(24.9, -134.0)] + lo, Profile(0, 0).to(.05, 0).to(.05, .31).to(-.35, .31).to(-.35, -.46), STONE, z=7.66); run(b, [(24.9, -134.0), (22.4, -134.0)], 7.66, mat=W, closed=False, name="end of the north wall")
    level(b, lo + [(29.4, -157.3), (24.9, -134)], 7.2, GRAV, tint=110)
    up = [(24.9, -134), (29.4, -157.3), (113.25, -157.3), (113.25, -155.2), (117, -155.2), (117, -137.4), (110.1, -137.4), (110.1, -134.26)]
    w = run(b, up, 11.2, mat=W, closed=False, name="west front"); f = w[1]; x0 = 29.4; w.band(7.66, P.band(.05, .31), STONE, sides=[w[0], f]); f.zone(-9, 2.5, W, tint=100)
    gravel(b, [(24.9, -134), (29.4, -157.3), (113.25, -157.3), (113.25, -155.2), (117, -155.2), (117, -137.4), (110.1, -137.4), (110.1, -134.26), (102.84, -134.26), (102.84, -137.4), (36, -137.4), (36, -134)], 11.2, FRONT); ladder(b, (24.0, -134), (28.6, -158.15), .86); ladder(b, (28.6, -158.15), (113.25, -158.15), .85)
    # ribbon: a mullion .872 m on both sides of every column, transom at 9.64
    xs = [x for x in U(0) + .872 + 1.7435 * np.arange(-24, 32) if 29.7 < x < 113]; Wd = 113.05 - 29.55; rib = dict(rows=[(9.64 - 7.97) / 2.86], cap=(.06, .10), hcap=(.06, .08), mat="aluminium", glass="glass_curtain", depth=.28)
    f.put(Curtain(Wd, 2.86, cols=[(x - 29.55) / Wd for x in xs], **rib), 29.55 - x0 + Wd / 2, 7.97, use="lobby", floor=6.9)
    n = w[0]; n.put(Curtain(n.L - .5, 2.86, cols=13, **rib), n.L / 2, 7.97, use="lobby", floor=6.9)
    # columns, beam, sunshade
    for k in range(-8, 14):
        b.box(U(k) - .2, U(k) + .2, -158.9, -158.5, 7.2 if k < -1 else 1.9, 9.63, COL, skip="TD", collide=k > -2, lod=MID); b.quad((U(k) - .2, -158.9, 7.2 if k < -1 else 1.9), (U(k) + .2, -158.9, 7.2 if k < -1 else 1.9), (U(k) + .2, -158.9, 9.63), (U(k) - .2, -158.9, 9.63), COL, lod=FAR)
        b.box(U(k) - .03, U(k) + .03, -158.5, -157.3, 9.70, 9.83, COL, skip="FB", lod=FINE)
        for y, s in ((-158.905, 1), (-158.495, -1)): q = [(U(k) - .007 * s, y, 9.63), (U(k) + .007 * s, y, 9.63), (U(k) + .007 * s, y, 10.07), (U(k) - .007 * s, y, 10.07)]; b.quad(*q, "sign_dark", lod=FINE)
    b.box(U(-8) - .2, U(13) + .2, -158.9, -158.5, 9.63, 10.07, COL); slats(b, U(-8), U(13) + .2, -158.5, -157.05, 9.83)
    # tall windows between the columns, each with its white shelf
    win = Window(1.85, 3.04, Fixed(1, [.745]), depth=.30, frame=.08, muntin=.05, mat="metal_taupe", glass="glass_dark", sill=dict(h=.11, out=.05, ext=.05, mat=STONE)); us = [U(k) + 1.7435 - x0 for k in range(1, 13)]
    f.row(win, 3.14, us, use="office")
    for u in us:
        with f.on(u, 5.31) as p: shelf(p)
    joints(f, [U(k) - x0 for k in range(2, 14)], [(6.22, U(2) - x0, f.L)], lo=2.5, hi=7.66)
    f.put(Door(1.0, 2.95, leaves=1, leaf=Leaf("g", (), stile=.10, handle="bar"), transom=.7, mat="metal_taupe", depth=.25, kind="exit", use="stair"), 111.0 - x0, 2.6)
    # solid part
    g = a[3]; us = [x - 34.5 for x in (36.87, 40.35, 43.84, 47.33, 50.81, 54.30)]; sill = dict(h=.09, out=.05, ext=.05, mat=FRAME)
    g.row(Window(1.67, 1.65, Fixed(1, 1), depth=.2, frame=.06, mat="aluminium", sill=sill), 3.85, us, use="office"); g.row(Window(1.67, 1.3, Fixed(1, 1), depth=.2, frame=.06, mat="aluminium"), -.3, us, use="office")
    joints(g, [U(k) - 34.5 for k in range(-8, -1)], [2.65, 6.22], lo=-2, hi=7.66); joints(a[0], [5.2, 10.4, 15.6, 20.8], [2.65, 6.22], lo=0, hi=7.66)
    a[0].row(Window(2.4, 1.5, Fixed(2, 1), depth=.2, frame=.06, mat="aluminium", sill=sill), 4.0, [2.8, 7.8, 13.0, 18.2, 23.2], use="office")
    s = w[4]; s.row(Window(1.67, 1.65, Fixed(1, 1), depth=.2, frame=.06, mat="aluminium", sill=sill), 7.9, [2.6, 6.1, 9.6, 13.1], use="office"); s.put(Door(1.9, 2.3, leaves=2, leaf=Leaf("p", ()), mat="paint_grey", kind="service", use="stair"), 11.4, 2.62)
    return f, x0


def entrance(b, f, x0):
    """Revolving door in a white ring under a round canopy, beside it an automatic double door."""
    v = run(b, [(59.73, -157.3), (59.73, -158.5), (62.82, -158.5), (62.82, -157.3)], 6.52, 1.3, mat=W, closed=False, name="vestibule", shadow=False)[1]
    v.put(Curtain(v.L - .04, 4.0, cols=2, rows=[(4.95 - 2.48) / 4, (5.62 - 2.48) / 4], cap=(.07, .06), hcap=(.07, .06), mat="aluminium", glass="glass_window", spandrel=(0,), spandrel_mat="glass_dark", depth=.10), v.L / 2, 2.48, use="lobby", floor=2.5)
    f.put(Curtain(2.45, 3.71, cols=2, rows=[(5.3 - 2.6) / 3.71], cap=(.07, .06), mat="aluminium", glass="glass_window", depth=.25), 58.12 - x0, 2.6, use="lobby", floor=2.6)
    f.put(Door(2.3, 3.71, leaves=2, leaf=Leaf("g", (), stile=.07, handle=None), transom=.91, transom_cols=1, mat="aluminium", depth=.30, use="lobby", button=True), 64.45 - x0, 2.6)
    with f.on(66.3 - x0, 4.95) as p: p.camera("bullet")
    # the revolving door: ring, fixed glass at both sides, three wings
    with b.at(61.29, -159.41, 2.46) as p:
        p.revolve(Profile(1.52, 2.12).to(1.63, 2.12).to(1.63, 2.45).to(0, 2.47), FRAME, n=(16, 10, 0), caps=False); p.revolve(Profile(0, 2.125).to(1.55, 2.125), "paint_black", n=(16, 0, 0), caps=False)
        R = 1.57; arcs = [np.radians(np.linspace(a, a + 96, 5)) for a in (-48, 132)]
        for t in arcs:
            for i, (c, d) in enumerate(zip(t[:-1], t[1:])):
                A, B = (R * np.cos(c), R * np.sin(c)), (R * np.cos(d), R * np.sin(d)); p.quad((*A, .1), (*B, .1), (*B, 2.12), (*A, 2.12), "glass_curtain", lod=MID); p.quad((*B, .1), (*A, .1), (*A, 2.12), (*B, 2.12), "glass_curtain", lod=MID)
            for a in t[[0, 2, 4]]: p.bar([(R * np.cos(a), R * np.sin(a), .0), (R * np.cos(a), R * np.sin(a), 2.12)], .07, .07, FRAME, caps=False)
            p.bar([(R * np.cos(a), R * np.sin(a), .07) for a in t], .07, .14, FRAME); p.bar([(R * np.cos(a), R * np.sin(a), 1.04) for a in t], .05, .06, FRAME)
        for a in (100, 220, 340):
            with p.at(rot=a, lod=FINE) as q:
                q.frame(.06, 1.48, .03, 2.1, (.05, .05, .16, .08), -.02, .02, FRAME); q.mbar(.1, 1.02, 1.44, 1.02, .05, -.02, .02, FRAME); q.quad((.1, 0, .1), (1.44, 0, .1), (1.44, 0, 2.05), (.1, 0, 2.05), "glass_curtain"); q.quad((1.44, 0, .1), (.1, 0, .1), (.1, 0, 2.05), (1.44, 0, 2.05), "glass_curtain")
        p.pipe([(0, 0, 0), (0, 0, 2.12)], .05, FRAME); p.revolve(Profile(1.55, .012).to(0, .012), "paint_black", n=(16, 0, 0), caps=False)
    b.mark("door", 61.29, -161.0, 2.46, w=1.7, h=2.1)
    for x in (59.86, 63.35):                                  # white lamps at the columns
        with b.at(x, -158.72, 5.3) as p: p.revolve(Profile(.02, 0).to(.085, 0).to(.085, .4).to(.02, .4), "lamp_glow", n=(10, 0, 0)); p.box(-.075, .075, -.075, .075, 0, .4, "lamp_glow", lod=(1,)); p.mark("light", 0, -.1, .2, light="wall")
    # pavement: level in front of both doors, then a gentle slope to the top of the steps, with a yellow line there
    pad(b, [(62.85, -158.85, 2.6), (66.1, -158.85, 2.6), (66.1, -157.2, 2.6), (62.85, -157.2, 2.6)]); pad(b, [(62.85, -161.2, 2.46), (66.1, -161.2, 2.46), (66.1, -158.85, 2.6), (62.85, -158.85, 2.6)])
    pad(b, [(59.73, -161.2, 2.46), (62.85, -161.2, 2.46), (62.85, -158.4, 2.46), (59.73, -158.4, 2.46)]); pad(b, [(59.73, -162.55, 2.46), (66.1, -162.55, 2.46), (66.1, -161.2, 2.46), (59.73, -161.2, 2.46)]); pad(b, [(59.73, -164.4, 2.24), (66.1, -164.4, 2.24), (66.1, -162.55, 2.46), (59.73, -162.55, 2.46)])
    b.quad((59.8, -164.32, 2.254), (63.2, -164.32, 2.254), (63.2, -164.2, 2.268), (59.8, -164.2, 2.268), "paint_lime", lod=FINE)
    b.foot_ok(4, "the pavement of the entrance lies a hand below the measured terrain, the earth is cut there", 61.3, -159.0, 3.0); b.foot_ok(7, "end of the frame behind the pavement of the door", 65.6, -157.1, .8)
    # canopy: a disc of 12 m radius cut off by the wall, ribs with frosted panes
    c, R = np.array([61.2, -149.35]), 12.0; a0, a1 = np.arcsin((56.74 - c[0]) / R), np.arcsin((70.2 - c[0]) / R); on = lambda a, r: (c[0] + r * np.sin(a), c[1] - r * np.cos(a)); back = lambda a: (c[1] + 157.3) and (c[1] + 157.3) / np.cos(a)
    T = np.linspace(a0, a1, 25); T2 = np.linspace(a0, a1, 7); b.bar([(*on(a, R - .07), 6.50) for a in T], .14, .30, FRAME, lod=MID); b.grid(np.array([[(*on(a, R), 6.65), (*on(a, R), 6.35)] for a in T2]), FRAME, lod=FAR); b.bar([(*on(a, 10.35), 6.47) for a in np.linspace(np.arcsin((56.74 - c[0]) / 10.35), np.arcsin(6.6 / 10.35), 17)], .10, .20, FRAME, lod=FINE)
    for a in np.linspace(a0, a1, 18)[:-1]: b.bar([(*on(a, back(a)), 6.48), (*on(a, R - .1), 6.48)], .07, .20, FRAME, lod=FINE)
    for t, l in ((T, MID), (T2, FAR)): Q = np.array([[(*on(a, max(r, back(a))), 6.60) for r in (R - .1, 7.95)] for a in t]); b.grid(Q, "glass_frosted", lod=l); b.grid(Q[::-1] - [0, 0, .015], "plaster_ceiling", tint=150, lod=MID)


def stairs(b):
    """Eighteen low steps from the brick path to the terrace in three flights that turn a little, black railings, cheek walls of rough granite below."""
    rise = 2.41 / 18; w = 3.1; ax = lambda r: (np.array([np.cos(np.radians(r)), np.sin(np.radians(r))]), np.array([-np.sin(np.radians(r)), np.cos(np.radians(r))]))
    fl = [((61.16, -166.28), 2.08, -13.7, 10, .385, 1.2), ((59.92, -170.86), .741, -22.0, 5, .2985, 1.5), ((59.02, -172.99), .0715, -24.0, 3, .31, 1.35)]
    for (x, y), z, r, n, run, land in fl:
        e, up = ax(r); o = np.array([x, y]) + up * land
        with b.at(*o, z, rot=r, tint=84, lod=MID) as p: p.steps(w, n, rise, run, "step_concrete", landing=land, nosing=.015, below=.4)
    L = {-1: [], 1: []}                                       # foot lines of both sides: top, foot of every flight
    for (x, y), z, r, n, run, land in fl:
        e, up = ax(r)
        for s in (-1, 1): L[s] += [(*(np.array([x, y]) + e * s * (w / 2 - .14)), z), (*(np.array([x, y]) + e * s * (w / 2 - .14) - up * run * (n - 1)), z - rise * (n - 1))]
    for s in (-1, 1):
        q = np.array(L[s]); q[-1, 2] -= rise; b.bar(q + [0, 0, .93], .045, .05, "paint_black", lod=(1,))
        with b.lod(FINE): b.handrail(q, h=.93, mat="paint_black", kind="bar", post=1.05, rails=1); b.bar(q + [0, 0, .13], .012, .035, "paint_black")
    for s, tops in ((-1, (1.0, .64, .42)), (1, (.86, .54, .36))):          # walls beside the two lower flights, spreading at the foot
        q = [np.array(fl[1][0]) + ax(-20)[1] * .4 + ax(-20)[0] * s * (w / 2 + .24), np.array(fl[2][0]) + ax(-24)[1] * .5 + ax(-24)[0] * s * (w / 2 + .24), np.array(fl[2][0]) - ax(-24)[1] * 1.0 + ax(-24)[0] * s * (w / 2 + .75)]
        with b.lod(MID): b.garden_wall([tuple(p) for p in q], list(tops), "granite_ashlar", thick=.42, base=-.75, coping=.09, coping_mat="granite", over=.03)
    b.paving.append(np.round(b.campus(np.array([(59.7, -166.2), (62.6, -166.95), (62.8, -166.2), (106.5, -166.3), (106.5, -163.2), (104, -161.2), (70.4, -161.2), (70.4, -157.4), (57.0, -157.4), (57.0, -161.6), (58.4, -164.2)])), 2).tolist())


def upper_level(b):
    """Second level with a round north end, a teal window over the entrance and plain panels."""
    t = np.radians(np.linspace(125, 233.4, 11)); arc = [(42.2 + 9.1 * np.cos(a), -147.5 + 9.1 * np.sin(a)) for a in t]; ring = [(36.9, -137.0)] + arc + [(67.7, -154.8), (67.7, -137.0)]
    w = run(b, ring, 15.43, 11.0, mat=METAL, closed=False, name="second level", tint=150); gravel(b, ring, 15.3, ROUND); b.sweep(ring, Profile(0, .13).to(-.4, .13).to(-.4, 0), FRAME, z=15.3, bevel=0, lod=MID, tol=(0, 0, 0), min_out=(0, 0, 0))
    w.zone(15.0, 15.45, FRAME); w.zone(11, 11.75, FRAME); w.band(15.0, P.band(.05, .43), FRAME)
    pan = Panel(1.62, 2.25, "stucco_taupe", .05)
    for f in w[1:11]: f.put(pan, f.L / 2, 11.75)
    f = w[11]; x0 = arc[-1][0]; f.row(pan, 11.75, [38.35 - .88 + 1.755 * k - x0 for k in range(9) if 38.35 - .88 + 1.755 * k - x0 > .85 and 38.35 + 1.755 * k < 52.6])
    xs = [58.55 + 1.755 * k for k in range(5)]; f.put(Curtain(10.2, 2.6, cols=[(x - 57) / 10.2 for x in xs], rows=[2.2 / 2.6], cap=(.07, .06), mat=FRAME, glass="glass_curtain", spandrel=(1,), spandrel_mat=TEAL, depth=.08), 62.1 - x0, 11.75, use="office", floor=11.2)
    w[12].put(Curtain(1.05, 2.6, cols=1, rows=[2.2 / 2.6], cap=(.07, .06), mat=FRAME, glass="glass_curtain", spandrel=(1,), spandrel_mat=TEAL, depth=.08), .73, 11.75, use="office", floor=11.2)
    joints(f, [x - x0 for x in (52.35, 54.7, 56.9)], [14.35], lo=11.75, hi=15.0); joints(w[12], np.arange(2.6, 17, 1.755), [14.35], lo=11.4, hi=15.0)
    mass(b, rect(32, 36.2, -140, -134.6), 15.0, METAL, GRAV, z0=11.0, edge=FRAME, rtint=30)


# ---------------------------------------------------------------- concrete block
SLOTS = ((59.9, 61.05), (65.3, 67.45), (71.95, 74.15), (78.6, 80.85), (85.3, 87.5), (92.0, 94.2), (98.7, 100.9))


def block(b):
    """Raw board marked concrete: piers and dark slots, three ribbons, a crown on inclined brackets."""
    p = [(36.3, -108.5), (36.3, -137.6)]
    for a, c in SLOTS: p += [(a, -137.6), (a, -136.6), (c, -136.6), (c, -137.6)]
    p += [(102.84, -137.6), (102.84, -134.26), (110.1, -134.26), (110.1, -113.86), (102.76, -113.86), (102.76, -109.9)]
    for a, c in SLOTS[:2:-1]: p += [(c, -109.9), (c, -110.9), (a, -110.9), (a, -109.9)]
    back = [(58.2, -109.9), (58.2, -111.3), (55.7, -111.3), (41.0, -108.5)]; p += back; w = run(b, p, 33.25, 10.8, mat=RAW, name="concrete block", collide=False, shadow=False, lod=MID)
    run(b, [(36.3, -108.5), (36.3, -137.6), (102.84, -137.6), (102.84, -134.26), (110.1, -134.26), (110.1, -113.86), (102.76, -113.86), (102.76, -109.9)] + back, 33.25, 10.8, mat=RAW, name="concrete block far", collide=False, shadow=False, lod=FAR)
    for a, c in SLOTS:
        for q in ([(a, -137.75), (c, -137.75)], [(c, -109.75), (a, -109.75)]) if a > 75 else ([(a, -137.75), (c, -137.75)],): (x0, y0), (x1, y1) = q; b.quad((x0, y0, 11), (x1, y1, 11), (x1, y1, 33.2), (x0, y0, 33.2), "glass_dark", lod=FAR)
    for z, h in ((27.68, 1.51), (23.76, 1.59), (19.83, 1.65)): b.quad((40.6, -137.75, z), (51.4, -137.75, z), (51.4, -137.75, z + h), (40.6, -137.75, z + h), "glass_dark", lod=FAR)
    lines = (14.95, 19.1, 23.0, 26.95, 31.14)
    for f in w:
        if f.point(f.L / 2)[1] > -111.5: f.zone(10.9, 33.25, AGED)
        if f.L > 2.5: joints(f, [f.L / 2] if 3 < f.L < 7 else np.arange(3.6, f.L - 1, 3.6) if f.L > 7 else (), lines, lo=11, hi=33.25, w=.02)
    pane = lambda W_, h: Window(W_ - .08, h, Fixed(1, 1, stile=.05), div_x=[0] if W_ > 1.5 else (), mullion=.34, frame=.05, mat=BROWN, glass="glass_dark", depth=.14)
    for a, c in SLOTS:
        for y in (-136.6, -110.9):
            f = w.near((a + c) / 2, y)
            if abs(f.L - (c - a)) > .02 or abs(f.point(f.L / 2)[1] - y) > .1: continue
            quad = y < -130; f.zone(11, 29.68 if quad else 30.45, BROWN); quad and f.zone(31.6, 33.25, BROWN)      # toward the street the slots end under a pale field
            for z, h in ((15.9, 2.0), (19.8, 2.0), (23.65, 2.05), (27.6, 2.0), (31.6, 1.62))[:5 if quad else 4]: f.put(pane(c - a, h), f.L / 2, z, use="bedroom")
    f = w[1]; rib = lambda h: Curtain(10.8, h, cols=12, rows=1, cap=(.28, .10), hcap=(.09, .10), mat=BROWN, glass="glass_dark", depth=.30)
    for z, h in ((27.68, 1.51), (23.76, 1.59), (19.83, 1.65)): f.put(rib(h), 46.0 - 36.3, z, use="bedroom")
    n = w[0]
    for z in (27.68, 23.76, 19.83, 15.9, 31.6): n.put(Curtain(21.6, 1.58, cols=24, rows=1, cap=(.28, .10), hcap=(.09, .10), mat=BROWN, glass="glass_dark", depth=.30), 16.3, z, use="bedroom")
    s = run(b, [(102.84, -134.26), (110.1, -134.26), (110.1, -113.86), (102.76, -113.86)], 10.9, mat=RAW, closed=False, name="foot of the concrete block"); joints(s[1], np.arange(3.6, 19, 3.6), (3.2, 7.1), lo=1, hi=10.9, w=.02)
    # foot toward the lane behind the house: no photograph shows it, doors where a delivery yard has them (guess)
    y = run(b, [(102.84, -113.86), (102.84, -109.9), (58.2, -109.9), (58.2, -111.3), (36.3, -111.3), (36.3, -134.0), (24.9, -134.0)], 10.9, mat=RAW, closed=False, name="foot toward the lane"); f, g, h = y[1], y[3], y[4]; level(b, rect(24.9, 36.3, -137.6, -134.0), 10.85, GRAV, tint=110)
    for q in (f, h): joints(q, np.arange(3.6, q.L - 1, 3.6), (3.2, 7.1), lo=1.5, hi=10.9, w=.02)
    z = lambda q, u: float(b.ground(*q.point(u, .7))) + .03
    shut = lambda wd, hh: Door(wd, hh, leaves=1, leaf=Leaf("p" * 9, tuple((i + 1) / 9 for i in range(8)), handle=None, hardware=False, stile=.04, kick=.0), mat=METAL, frame=.08, depth=.2, kind="dock", reader=False)
    h.put(shut(3.4, 3.4), 8.4, z(h, 8.4))
    for q, u in ((f, 34.2), (h, 16.2)): q.put(Door(1.0, 2.2, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", kind="service"), u, z(q, u))
    for q, u in ((f, 34.2), (h, 12.3)):
        with q.on(u, z(q, u) + 3.75) as p: p.wall_light("pack")
    for q, us in ((f, (30.6, 37.8, 41.4)), (h, (3.6, 19.8))): [q.put(Panel(1.8, 1.0, "louver", .06), u, 5.6) for u in us]
    # crown: a parapet half a metre wide, a metre higher than the roof (lidar); behind its north end a gap of 1.3 m to the tower
    c = [(35.25, -109.85), (35.25, -138.45), (59.9, -138.45), (59.9, -138.08), (102.84, -138.08), (102.84, -134.26), (110.1, -134.26), (110.1, -113.86), (102.76, -113.86), (102.76, -109.3), (58.2, -109.3), (58.2, -111.3), (55.7, -111.3), (41.0, -108.5), (36.3, -108.5), (36.3, -109.85)]
    k = run(b, c, [36.2] * 10 + [35.2] * 5 + [36.2], 33.25, mat=RAW, name="crown", tint=70); level(b, c, 33.25, RAW, down=True, lod=MID)
    for n in (11, 12, 13): k[n].skip = True                  # inside the tower
    i = offset_ring(np.array(c), -.47); i[1:5, 1] = -137.6; i[2:4, 0] = 59.9; i[0] = (35.72, -110.32); i[10] = (58.2, -109.77); i[11:] = c[11:]
    for j in (0, 1, 3, 4, 5, 6, 7, 8, 9):
        b.quad((*c[j], 36.2), (*c[j + 1], 36.2), (*i[j + 1], 36.2), (*i[j], 36.2), RAW, tint=60); b.quad((*i[j + 1], 35.2), (*i[j], 35.2), (*i[j], 36.2), (*i[j + 1], 36.2), RAW, tint=60)
    b.quad((58.2, -109.3, 35.2), (58.2, -109.77, 35.2), (58.2, -109.77, 36.2), (58.2, -109.3, 36.2), RAW, tint=60)
    with b.at(tint=60) as p: p.bar([(35.25, -110.085, 35.7), (39.0, -110.085, 35.7), (41.6, -111.3, 35.7)], .47, 1.0, RAW)
    i = np.array([i[1], *i[3:15], (36.3, -110.2), (35.72, -110.2)])
    q = Polygon(i); parts = [np.array(q.intersection(h).exterior.coords)[:-1] for h in (box(0, -200, 50, 0), box(50, -200, 200, 0))]; gravel(b, parts[0], 35.2, BLOCK); level(b, parts[1], 35.2, GRAV, tint=TAN); joints(k[2 - 1], np.arange(3.6, 24, 3.6), lo=33.25, hi=36.2, w=.02); joints(k[3], np.arange(3.6, 42, 3.6), lo=33.25, hi=36.2, w=.02)
    # projecting top storey between the brackets
    q = run(b, [(38.87, -137.6), (38.87, -138.45), (52.75, -138.45), (52.75, -137.6)], 33.25, 30.23, mat=RAW, closed=False, name="top storey", shadow=False, collide=False); q.zone(31.64, 33.22, COL)
    shade = lambda c: Ribbon(1.76, 1.35, c, (None,), (FRAME, 128), rows=1, cap=(.06, .05), hcap=(.06, .05), mat="bronze_dark", depth=.12); [q[1].put(shade(c), x - 38.87, 31.8, use="bedroom") for x, c in ((41.0, "9"), (46.75, "6"), (50.0, "7"))]; level(b, rect(38.87, 52.75, -138.45, -137.6), 30.23, RAW, down=True)
    side(b, [(-137.6, 26.8), (-139.35, 30.2), (-139.35, 34.5), (-137.6, 34.5)], 38.86, 39.45, RAW, lod=MID)
    for x in (52.71, 59.55): side(b, [(-137.6, 11), (-138.4, 11), (-138.4, 27.45), (-140.4, 29.45), (-140.4, 35.05), (-137.6, 35.05)], x, x + .35, RAW, lod=MID)
    b.box(53.06, 59.55, -140.25, -140.05, 30.0, 32.03, RAW, skip="LR"); level(b, rect(53.06, 59.55, -140.05, -138.45), 31.17, RAW); level(b, rect(53.06, 59.55, -140.25, -137.6), 30.0, RAW, down=True)
    q = run(b, [(53.06, -138.45), (59.55, -138.45)], 33.25, 31.1, mat=COL, closed=False, name="tray", shadow=False, collide=False)[0]; q.put(shade("4"), 57.4 - 53.06, 31.8, use="bedroom")
    # open balcony at the corner
    for x0, x1, y0, y1 in ((35.25, 38.87, -138.45, -138.25), (35.25, 35.45, -138.25, -134.6)): b.box(x0, x1, y0, y1, 30.03, 31.62, RAW)
    level(b, rect(35.25, 38.87, -138.45, -134.6), 30.03, RAW, down=True); level(b, rect(35.25, 38.87, -138.45, -134.6), 30.35, RAW); b.handrail([(35.4, -134.6, 31.62), (35.4, -138.3, 31.62), (38.8, -138.3, 31.62)], h=.44, mat=BROWN, kind="bar", post=1.2)
    b.box(35.25, 36.35, -134.6, -134.4, 30.03, 33.25, RAW); f.zone(11, 30.0, RAW)


def thin_rail(b, path, h=1.0, post=2.4, mat="galvanized"):
    """Light railing on the edge of a deck: posts and two rods, near the camera only."""
    q = np.array(path, float); b.bar(q + [0, 0, h], .04, .04, mat, lod=FINE); b.bar(q + [0, 0, h * .5], .03, .03, mat, lod=FINE)
    for a, c in zip(q[:-1], q[1:]):
        for t in np.linspace(0, 1, max(2, int(np.hypot(*(c - a)[:2]) / post) + 1)): x, y, z = a + (c - a) * t; b.box(x - .02, x + .02, y - .02, y + .02, z, z + h, mat, skip="TD", lod=FINE)


def fan_stack(p, r=2.0, h=1.9):
    """Fan of a cooling tower in its ring, origin on the deck."""
    p.revolve(Profile(r * 1.04, 0).to(r * .96, h * .4).to(r, h).to(r * .94, h).to(r * .9, h * .4), "hvac", n=(22, 0, 0), caps=False, tint=165); p.revolve(Profile(r, 0).to(r, h), "hvac", n=(0, 11, 0), caps=False, tint=165)
    for l, m, z in ((0, 22, .5), (1, 11, .9)): a = 2 * np.pi * np.arange(m) / m; c = np.c_[np.cos(a), np.sin(a)]; p.poly(np.c_[c * r * .95, np.full(m, h * z)], "paint_black", lod=(l,))
    for a in np.arange(7) * 2 * np.pi / 7: e, n = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)]); p.quad((*(e * .3 - n * .16), h * .62), (*(e * r * .9 - n * .24), h * .6), (*(e * r * .9 + n * .24), h * .7), (*(e * .3 + n * .16), h * .74), "hvac", tint=150, lod=FINE)      # blades
    p.revolve(Profile(.34, h * .5).to(.34, h * .8).to(0, h * .84), "metal_panel_dark", n=(8, 0, 0), caps=False)
    p.box(-1.8, 1.8, -1.8, 1.8, 0, h, "hvac", skip="D", top="metal_panel_dark", lod=FAR)


def roof_plant(b):
    """On the concrete block, places and heights from the lidar: landing pad for helicopters with its ramp and the landing of the lift, a sunk place beside it, the long box of the four
    cooling fans, machine room. The smaller machines are in tools/buildings/roofs/emory-university-hospital-west.json."""
    z = 35.2
    for x0, x1, y0, y1 in ((73.3, 102.29, -113.6, -109.77), (59.6, 102.37, -137.6, -134.2), (105.7, 109.63, -133.79, -114.33)): b.box(x0, x1, y0, y1, z, z + .28, GRAV, skip="D", tint=TAN, bevel=0, lod=MID)     # strips along the crown, a step higher
    # the pad: a white deck with an H that has nearly gone, read from the ramp, on stub columns over a base of concrete; round it a safety net, of which one sees the frame of pipes and the roof below (aerial of 2025,
    # double returns of the lidar, euh/022)
    x0, x1, y0, y1 = 54.0, 66.9, -130.2, -117.9; t = 40.79; b.box(x0 + 1.6, x1 - 1.0, y0 + 1.6, y1 - 1.0, z, 39.5, RAW, skip="D", tint=90); b.box(x0, x1, y0, y1, 40.38, t, RAW, skip="TD", bevel=0); level(b, rect(x0, x1, y0, y1), 40.38, "bronze_dark", down=True, lod=MID); level(b, rect(x0, x1, y0, y1), t, FRAME, tint=150)
    for x, y in [(x, y) for x in np.linspace(x0 + 1.8, x1 - 1.2, 5) for y in (y0 + 1.8, y1 - 1.2)] + [(x0 + 1.8, y) for y in np.linspace(y0 + 1.8, y1 - 1.2, 5)[1:-1]]: b.box(x - .1, x + .1, y - .1, y + .1, 39.5, 40.38, RAW, skip="TD", bevel=0, lod=FINE)
    for e in (.08, .3):                                       # faded double line along the edge
        for r in (rect(x0 + e, x1 - e, y0 + e, y0 + e + .1), rect(x0 + e, x1 - e, y1 - e - .1, y1 - e), rect(x0 + e, x0 + e + .1, y0 + e + .1, y1 - e - .1), rect(x1 - e - .1, x1 - e, y0 + e + .1, y1 - e - .1)): level(b, r, t + .012, "paint_brickred", tint=230, lod=FINE)
    with b.at(60.1, -123.8, t + .012) as p: [level(p, r, 0, "paint_brickred", tint=200, lod=MID) for r in (rect(-2.2, 2.2, -1.55, -1.2), rect(-2.2, 2.2, 1.2, 1.55), rect(-.2, .2, -1.2, 1.2))]
    with b.at(55.85, -128.2, t + .012) as p: a = np.radians(np.linspace(0, 360, 17)); p.grid(np.array([[(.6 * np.cos(i), .6 * np.sin(i), 0), (.5 * np.cos(i), .5 * np.sin(i), 0)] for i in a]), "paint_brickred", tint=230, lod=FINE)
    net = [(52.5, -119.0, 40.5), (52.5, -129.3, 40.5), (53.1, -130.7, 40.6), (54.3, -131.45, 40.72), (66.7, -131.45, 40.72), (67.7, -130.8, 40.6), (68.3, -129.9, 40.4)]; b.bar(net, .08, .08, "galvanized", lod=FINE); b.bar([(53.3, -119.0, 39.65), (53.3, -129.6, 39.65)], .06, .06, "galvanized", lod=FINE)
    for p, q in ((net[0], net[1]), (net[1], net[3]), (net[3], net[4])): p, q = np.array(p), np.array(q); n = np.array([(p - q)[1], (q - p)[0], 0]); n *= .06 / np.linalg.norm(n); b.quad(p - n, q - n, q + n, p + n, "galvanized", lod=(1,))
    for x in np.linspace(54.6, 66.2, 7): b.bar([(x, y0, 40.7), (x, -131.45, 40.72)], .05, .06, "galvanized", caps=False, lod=FINE)
    for y in np.linspace(-129.3, -119.0, 6): b.bar([(x0, y, 40.7), (53.3, y, 39.65), (52.5, y, 40.5)], .05, .05, "galvanized", caps=False, lod=FINE)
    for y in (-130.6, -131.0): b.bar([(54.2, y, 40.7), (66.7, y, 40.7)], .02, .02, "galvanized", caps=False, lod=FINE)
    # east of it: sunk place with a kerb, a step up to the deck, gangway to the cooling towers, two lamps on poles
    b.box(66.9, 71.2, -119.9, -119.0, z, 40.28, RAW, skip="DL", lod=MID); b.box(70.2, 71.2, -125.0, -119.9, z, 40.28, RAW, skip="DB", lod=MID); level(b, rect(65.2, 70.2, -125.0, -119.9), 39.55, GRAV, tint=TAN, lod=MID)
    b.box(66.9, 70.3, -128.1, -125.0, z, 40.65, RAW, skip="D", lod=MID); b.box(66.9, 70.3, -129.8, -128.1, z, 40.35, RAW, skip="DB", lod=MID); b.box(66.9, 71.2, -129.8, -119.0, z, 40.3, RAW, skip="D", lod=FAR)
    b.box(70.3, 73.5, -126.9, -125.7, 40.5, 40.6, "grating", bevel=0, lod=MID); [thin_rail(b, [(70.3, y, 40.6), (73.5, y, 40.6)], post=1.6) for y in (-126.88, -125.72)]
    b.box(67.25, 67.75, -125.45, -124.95, 40.65, 41.3, FRAME, skip="D", lod=MID)
    for x, y, h in ((70.1, -126.9, 41.7), (70.1, -127.9, 42.8)): b.box(x - .035, x + .035, y - .035, y + .035, 40.6, h, "galvanized", skip="D", lod=FINE); b.box(x - .16, x + .16, y - .12, y + .12, h, h + .22, "paint_ivory", lod=MID)
    # ramp from the pad down to the landing of the lift, white parapets of .95 m
    y0, y1 = -116.9, -114.0; b.poly([(50.3, y0, 39.0), (64.0, y0, t), (64.0, y1, t), (50.3, y1, 39.0)], FRAME, tint=140); level(b, rect(46.4, 50.3, y0, y1), 39.0, FRAME, tint=140); level(b, rect(64.0, 66.9, -117.9, y1), t, FRAME, tint=140)
    b.poly([(50.3, y1, 38.5), (66.9, y1, 40.3), (66.9, y0, 40.3), (50.3, y0, 38.5)], RAW, lod=MID); level(b, rect(64.0, 66.9, -117.9, -116.9), 40.3, RAW, down=True, lod=MID); b.box(46.45, 50.3, y0 + .05, y1 - .05, z, 38.6, RAW, skip="TD")
    for y, x in ((y0 + .09, 64.0), (y1 - .09, 66.9)): b.bar([(46.4, y, 39.2), (50.3, y, 39.2), (64.0, y, t + .2)] + [(x, y, t + .2)] * (x > 64), .18, 1.5, METAL, lod=ALL)
    for x, c in ((46.5, 39.2), (66.8, t + .2)): b.box(x - .09, x + .09, y0 + .18, y1 - .18, c - .74, c + .74, METAL, skip="FBD")
    for x in (54.5, 59.5, 64.5): b.box(x - .2, x + .2, y0 + .4, y1 - .4, z, 38.5 + (x - 50.3) * .108, RAW, skip="TD", lod=MID)
    # cooling towers: four fans on one long box, catwalks at both sides, a duct at either end
    x0, x1, y0, y1 = 73.5, 81.95, -133.9, -114.2; w = run(b, rect(x0, x1, y0, y1), 41.9, z, mat=METAL, name="cooling towers", tint=124); level(b, rect(x0, x1, y0, y1), 41.9, METAL, tint=112); b.box(71.6, x0, y0, y1, z, 38.45, METAL, skip="DR", tint=120)
    for f in (w[1], w[3]):
        for k in range(4): f.put(Panel(4.1, 2.2, "louver", .12), 2.5 + 4.9 * k, z + (3.7 if f is w[1] else 3.5))
    b.box(x1, 83.1, y0, y1, 38.38, 38.5, "grating", bevel=0, lod=MID); thin_rail(b, [(83.05, y0, 38.5), (83.05, y1, 38.5)])
    for y in np.linspace(y0 + .3, y1 - .3, 9): b.bar([(x1, y, 37.4), (83.05, y, 38.34)], .06, .06, "galvanized", lod=FINE)
    for k in range(4):
        with b.at(77.7, -131.25 + 4.92 * k, 41.9) as p: fan_stack(p)
    b.box(74.4, 74.9, y0 + .5, y1 - .5, 41.9, 42.35, "insulation_white", skip="D", bevel=0, lod=MID)
    for q in ((73.35, 80.05, -113.25, -111.25), (73.7, 80.3, -135.95, -134.45)): b.box(*q, z, 37.4, "hvac", skip="D", tint=150, lod=MID)
    mass(b, rect(86.9, 93.1, -128.6, -119.3), 39.85, RAW, GRAV, z0=z, name="penthouse", rim=.4, rtint=TAN, edge=FRAME)


# ---------------------------------------------------------------- tower with the glass ribbons
class Ribbon(Curtain):
    """Band of windows. fills: its rows from the bottom up, None for the windows; white rows stand out like rails. what: one sign for every window, 0 to 9: how many ninths of it the blind covers, w: closed with a white
    panel. Behind the green glass a blind looks like a pale turquoise panel (.28 .41 .44 of the white wall on the street side, obliques of June 2024; the same on euh/021), below it the room is dark. In the middle
    stage the blinds are one sheet with the open parts on it and bars of flat strips, in the far stage two strips. blind: its material as seen through the glass, and the tint. lit: from which window to which the blinds
    are of milky glass, as bright as the others by day, a shade greyer: that is the only material whose lamps shine through a closed blind at night."""
    def __init__(self, w, h, what, fills, blind=(TEAL, 60), lit=None, **kw): self.lit = lit; super().__init__(w, h, cols=len(what) if "cols" not in kw else kw.pop("cols"), **kw); self.what, self.fills, self.blind = what, fills, blind
    def parts(self):
        X, Z = _cuts(-self.w / 2, self.w / 2, self.cols), _cuts(0, self.h, self.rows); j = self.fills.index(None); return X, Z, j, [Z[j] + (0 if c == "w" else 1 - int(c) / 9) * (Z[j + 1] - Z[j]) for c in self.what]
    def fill(self, p, mat):
        X, Z, main, low = self.parts(); d = self.depth; a = self.w / 2; (w, o), (wh, oh) = self.cap, self.hcap; sheet = lambda x0, x1, z0, z1, m, **k: p.quad((x0, d, z0), (x1, d, z0), (x1, d, z1), (x0, d, z1), m, lod=FINE, **k)
        for z0, z1, m in zip(Z[:-1], Z[1:], self.fills):
            if m in (FRAME, METAL): p.box(-a, a, d - oh * .9, d, z0, z1, m, skip="BLR", lod=FINE)
            elif m: p.panes(X, (z0, z1), d, m, lod=FINE, under=False)
        for i, (c, zb) in enumerate(zip(self.what, low)):
            if self.lit and self.lit[0] <= i < self.lit[1] and c != "w": p.panes(X[i:i + 2], (zb, Z[main + 1]), d, "glass_frosted", lod=FINE, under=False)
            elif Z[main + 1] - zb > .02: sheet(X[i], X[i + 1], zb, Z[main + 1], METAL if c == "w" else self.blind[0], tint=128 if c == "w" else self.blind[1] - 8 + (i * 37 + int(c) * 11) % 17)
            if zb - Z[main] > .02: p.panes(X[i:i + 2], (Z[main], zb), d, "glass_teal", lod=FINE, under=False)
        for x in np.clip(X, -a + w / 2, a - w / 2): p.box(x - w / 2, x + w / 2, d - o, d, 0, self.h, self.mat, skip="BTD" if o <= d else "B", lod=FINE)
        for j, z in enumerate(np.clip(Z, wh / 2, self.h - wh / 2)):
            if not {FRAME, METAL} & set(self.fills[max(j - 1, 0):j + 1]): p.box(-a, a, d - oh * .98, d, z - wh / 2, z + wh / 2, self.mat, skip="BLR", lod=FINE)
    def blinds(self, sheet, X, z0, z1):
        i, k = self.lit or (0, 0)
        for x0, x1, m in ((X[0], X[i], None), (X[i], X[k], "glass_frosted"), (X[k], X[-1], None)):
            if x1 - x0 > .01: sheet(x0, x1, z0, z1, m) if m else sheet(x0, x1, z0, z1, self.blind[0], tint=self.blind[1])
    def _paint_fill(self, p, l, y):
        X, Z, main, low = self.parts(); a = self.w / 2; sheet = lambda x0, x1, z0, z1, m, out=0.0, **k: p.quad((x0, y - out, z0), (x1, y - out, z0), (x1, y - out, z1), (x0, y - out, z1), m, lod=(l,), **k)
        top = Z[main + 1]; w, wh = self.cap[0], self.hcap[0]; mean = float(np.dot(low, np.diff(X)) / self.w)
        if l == 1:
            if main and self.fills[0] == FRAME: sheet(-a, a, 0, Z[main], FRAME); sheet(-a, a, Z[1], Z[2], self.fills[1], .045)
            elif main: sheet(-a, a, 0, Z[1], self.fills[0])
            if len(Z) > main + 2: sheet(-a, a, top, self.h, self.fills[main + 1]); sheet(-a, a, top - wh / 2, top + wh / 2, self.mat, .09)
            self.blinds(sheet, X, Z[main], top); i = 0
            while i < len(low):                               # neighbours with much the same blind are one piece
                k = i
                while k + 1 < len(low) and self.what[k + 1] not in "w9" and self.what[i] not in "w9" and abs(low[k + 1] - low[i]) < .25 * (top - Z[main]): k += 1
                if self.what[i] == "w": sheet(X[i], X[k + 1], Z[main], top, METAL, .045)
                elif int(self.what[i]) < 8: sheet(X[i], X[k + 1], Z[main], float(np.mean(low[i:k + 1])), "glass_teal", .045)
                i = k + 1
            for x in X[1:-1]: sheet(x - w / 2, x + w / 2, Z[main], self.h, self.mat, .09)
        else:
            if mean - Z[main] > .1: sheet(-a, a, Z[main], mean, "glass_teal")
            self.blinds(sheet, X, mean if mean - Z[main] > .1 else Z[main], top)
            if len(Z) > main + 2: sheet(-a, a, top, self.h, self.fills[main + 1])


# windows of the tower from the lowest floor up, seen from outside. Street side: which are open and which one is closed as in June 2024; west end, corner and strip of the north side: the upper floors as on euh/021 and
# 022; the rest is guessed
STREET = ("018920119902108910", "999789999869899979", "789999879999999861", "999879918999979889", "987299999099998979", "999978999991998799", "8799999998799w9982")
SLANT = ("997990899796999", "879999299989969", "999689997999089", "998999379998999", "789991999978996", "996999989929978", "889697998969889")
LIT = ((0, 3), (10, 14), (0, 4), (11, 14), None, (10, 14), (0, 3)), ((14, 18), (0, 4), (13, 18), None, (0, 5), (14, 18), (0, 4))      # rooms with light behind the blinds in the evening, slanted side and street: guessed
NORTH = dict(zip(range(-1, 7), ("7", "9", "8", "9", "4", "9", "7", "6"))); SLOT = dict(zip(range(-1, 7), ("99", "79", "98", "96", "89", "99", "69", "59"))); BAY = {3: "78", 4: "69", 5: "47", 6: "31"}
GREY = "paint_bluegrey"                                       # panels between the ribbons of the slanted side, the bay and the strips of glass in the north wall
PALE = ("spandrel_mint", 128)                                 # the blinds of the west end are paler: .56 .87 .95 of the white wall in the sun (022)


def tower(b):
    """Seven storeys of rooms over older floors: ribbons of glass toward the street and on the slanted side, a strip of glass where that meets the north wall, which is blank but for a slot. The west end has a bay beside
    a flush wall and on top an attic that stands back behind a terrace, in two parts with an open passage between them. Above the roof the north wall goes on as four cross walls with a dark louvre
    between them, under a wide flat slab with a grille of eight openings. Read from euh/021 and 022 (cameras solved from corners of the lidar), the lidar, and the aerials of June 2024 (street side .1 m) and of 2025."""
    T = [(35.3, -104.1), (35.3, -105.3), (35.3, -108.5), (39.9, -108.5), (42.15, -110.7), (44.2, -110.7), (44.2, -111.6), (55.7, -111.6), (55.7, -91.5), (60.85, -91.5), (60.85, -72.34), (52.6, -72.34), (18.05, -72.34), (18.05, -85.1), (18.25, -85.1), (18.25, -87.05)]
    w = run(b, T, [50.95, 54.0, 54.0] + [50.95] * 13, [23.0] * 3 + [35.0] * 4 + [.4] * 9, mat=METAL, name="tower", tint=140); level(b, T, 50.95, **MOSSY); attic, bay, flank, end, stair, street, north, strip, slant = [w[i] for i in (2, 3, 4, 6, 10, 11, 12, 14, 15)]
    b.extrude([(17.3, -75.6), (17.3, -87.5), (19.26, -89.35), (19.26, -88.0), (18.35, -87.0), (18.15, -75.6)], .4, 1.75, RAW)      # the ground was drawn for a wall .75 m farther out and a sharp corner; a low kerb of concrete fills that
    band = lambda W_, what, **kw: Ribbon(W_, 3.18, what, (FRAME, "glass_dark", FRAME, None, "paint_teal"), **{**dict(rows=[.066, .135, .182, .72], cap=(.14, .08), hcap=(.06, .07), mat=FRAME, depth=.10), **kw})
    L = slant.L - .1; cuts = [(1.45 - .05 + 1.81 * k) / L for k in range(13)]
    for f in (slant, strip, bay): f.zone(18.0 if f is strip else 23.35, 50.95, GREY)
    slot = north.recess(Void(2.1, 32.9, passage=False, depth=.45), 7.36, 18.0); slot.zone(17.0, 51.0, GREY)
    for k in range(7): slant.put(band(L, SLANT[k][1:], cols=cuts, lit=LIT[0][k]), slant.L / 2, F(k) + .62, use="bedroom", floor=F(k))
    for k in range(-1, 7): strip.put(band(strip.L - .1, NORTH[k]), strip.L / 2, F(k) + .62, use="bedroom", floor=F(k)); slot.put(band(2.0, SLOT[k]), slot.L / 2, F(k) + .62, use="stair", floor=F(k))
    for k in range(7): street.put(Ribbon(27.4, 2.4, STREET[k], ("glass_dark", METAL, None), rows=[.104, .1875], cap=(.06, .06), hcap=(.06, .06), mat=FRAME, depth=.12, lit=LIT[1][k]), 13.77, F(k) + .3, use="bedroom", floor=F(k))
    for k in range(3, 7): stair.put(Window(1.2, 1.4, Fixed(1, 1), depth=.15, mat="bronze_dark", glass="glass_dark"), 4.08, F(k) + 1.5, use="stair")
    cut = lambda v0, h, zs: [(z - v0) / h for z in zs if v0 + .1 < z < v0 + h - .1]
    zs = [F(k) + c for k in range(1, 7) for c in (.4, 2.9)]; street.put(Curtain(1.5, 22.7, cols=1, rows=cut(27.7, 22.7, zs), cap=(.06, .06), mat=FRAME, glass="glass_curtain", spandrel=(1, 3, 5, 7, 9, 11), spandrel_mat=TEAL, depth=.85), 52.6 - 19.65, 27.7, use="stair", floor=F(3))     # deep notch near the corner
    zs = [F(k) + c for k in range(-4, 7) for c in (.6, 3.82)]; joints(north, [11.46], [(z, a, c) for z in zs for a, c in ((0, 6.3), (8.42, north.L))], lo=2, hi=50.95)
    # west end: a tall window in the flush wall, the bay with grey bands on the slant and white ones beside it, one window in the wall under the terrace
    for k in range(4, 7):
        attic.put(Ribbon(1.22, 2.93, "6", (FRAME, "glass_dark", FRAME, None, TEAL), PALE, rows=[.068, .147, .205, .751], cap=(.06, .07), hcap=(.05, .06), mat=FRAME, depth=.10), 3.1, F(k) + .35, use="lobby", floor=F(k))
        end.put(Ribbon(1.5, 1.64, "7", (None,), PALE, rows=1, cap=(.06, .07), hcap=(.05, .06), mat=FRAME, depth=.10), 48.03 - 44.2, F(k) + 1.12, use="lobby", floor=F(k))
    for k in range(3, 7): bay.put(band(bay.L - .16, BAY[k]), bay.L / 2, F(k) + .62, use="lobby", floor=F(k)); flank.put(band(flank.L - .16, "9", blind=PALE), flank.L / 2, F(k) + .62, use="lobby", floor=F(k))
    # attic behind the terrace: closed at both ends, open to the sky in the middle of the left part; under the roof between the two parts one looks through
    y0, y1 = -108.5, -105.3; run(b, [(39.9, y0), (47.3, y0), (47.3, y1), (35.3, y1)], 54.0, 50.95, mat=METAL, closed=False, name="attic, left part", tint=140, shadow=False); run(b, rect(48.85, 55.7, -108.4, -104.5), 54.0, 50.95, mat=METAL, name="attic, right part", tint=140, shadow=False)
    rim(b, [(47.3, y1), (35.3, y1), (35.3, y0), (47.3, y0)], 54.0, 54.42); rim(b, [(48.85, -108.4), (55.7, -108.4), (55.7, -104.5), (48.85, -104.5)], 54.0, 54.42); b.box(47.3, 48.85, -108.45, -106.4, 53.6, 54.02, FRAME, skip="LRD", tint=140); level(b, rect(47.3, 48.85, -108.45, -106.4), 53.6, "bronze_dark", down=True, lod=MID)
    for x0, x1, a, c in ((35.55, 40.5, y0 + .25, y1 - .25), (46.0, 47.3, y0 + .25, y1 - .25), (48.85, 55.45, -108.15, -104.75)): level(b, rect(x0, x1, a, c), 54.0, **MOSSY)
    h = rect(40.5, 46.0, y0 + .25, y1 - .25)
    for a, c in zip(h, h[1:] + h[:1]): b.quad((*c, 50.95), (*a, 50.95), (*a, 54.0), (*c, 54.0), METAL, tint=140, lod=MID)
    level(b, h, 53.98, "paint_charcoal", lod=FAR)
    b.pipe([(54.8, -107.9, 54.0), (54.8, -107.9, 59.2)], .05, "paint_signal_red"); b.pipe([(55.5, -106.9, 54.0), (55.5, -106.9, 57.6)], .035, FRAME)
    with b.at(54.8, -107.9, 58.7, tilt=(0, 70)) as p: p.revolve(Profile(.12, -1.7).to(.24, 0), "paint_signal_red", n=(10, 6, 0), caps=False)      # wind sock
    with b.at(55.3, -108.4, 52.6) as p: p.wall_light("pack")
    # storey of the machines, set back a metre from the street, under the slab; toward the Quad louvres between white piers, dark louvres behind the openings of the north wall
    q = run(b, [(20.5, -86.2), (48.5, -86.2), (48.5, -91.5), (60.85, -91.5), (60.85, -72.34), (52.6, -72.34), (52.6, -73.3), (20.5, -73.3)], [56.5, 55.4, 55.4, 55.4, 55.4, 56.5, 56.5, 56.5], 50.95, mat=METAL, name="storey of the machines", tint=140)
    for k in range(8): q[0].put(Panel(2.85, 4.3, "louver", .25), 2.15 + 3.47 * k, 51.35)
    run(b, [(48.5, -86.2), (52.6, -86.2), (52.6, -73.3)], 56.5, 55.4, mat=METAL, closed=False, name="step under the slab", tint=140, shadow=False)
    level(b, rect(48.5, 60.85, -91.5, -72.34), 55.4, **MOSSY)
    rim(b, [(48.5, -86.2), (48.5, -91.5), (60.85, -91.5), (60.85, -72.34), (54.4, -72.34)], 55.4, 55.75)
    # north end: four cross walls that go back to one dark louvre, a beam in front of its head; all of it in the middle under the grille of the slab
    for a, c, x in ((-85.1, -84.55, 20.5), (-81.45, -80.8, 19.7), (-78.8, -78.15, 19.7), (-75.05, -73.3, 20.5)): b.box(18.05, x, a, c, 50.95, 56.5, METAL, skip="TDLR", tint=140, bevel=0); b.quad((18.05, c, 51.3), (18.05, a, 51.3), (18.05, a, 56.5), (18.05, c, 56.5), METAL, tint=140)
    b.quad((19.7, -75.05, 50.95), (19.7, -84.55, 50.95), (19.7, -84.55, 55.7), (19.7, -75.05, 55.7), "paint_charcoal"); b.box(19.0, 19.7, -84.55, -75.05, 55.68, 56.5, METAL, skip="FBRT", tint=140, bevel=0)
    for y in np.arange(-84.4, -75.1, .31): b.box(19.63, 19.7, y - .03, y + .03, 51.0, 55.68, "sign_dark", skip="RTD", bevel=0, lod=FINE)
    rim(b, [(18.05, -72.34), (18.05, -85.1)], 50.95, 51.3, .5)
    s = rect(16.2, 54.3, -87.4, -72.0); field = [(16.7, -86.8), (53.8, -86.8), (53.8, -72.6), (16.7, -72.6), (16.7, -74.47), (19.66, -74.47), (19.66, -84.87), (16.7, -84.87)]; H = [rect(17.0, 19.0, y - .3, y + .3) for y in (-75.3, -76.6, -77.8, -79.05, -80.3, -81.5, -82.7, -84.0)]; at = lambda ring, z: [(*p, z) for p in ring]
    b.extrude(s, 56.5, 57.13, FRAME, top=False, tint=140); b.poly(at(s, 57.13), FRAME, holes=[at(h, 57.13) for h in H + [field]], tint=140, lod=MID); gravel(b, field, 57.13, SLAB, rim=(), far=0); level(b, s, 57.13, **paint(97), lod=FAR)
    b.poly(at(s[::-1], 56.5), FRAME, holes=[at(h, 56.5) for h in H], lod=MID); level(b, s, 56.5, FRAME, down=True, lod=FAR)
    for h in H:
        for j, (a, c) in enumerate(zip(h, h[1:] + h[:1])): b.quad((*c, 56.5), (*a, 56.5), (*a, 57.13), (*c, 57.13), FRAME, lod=FINE if j % 2 else MID)
    rim(b, [(18.25, -85.1), (18.25, -87.05), (35.3, -104.1), (35.3, -105.3)], 50.95, 51.3, mat=GREY, tint=None); rim(b, [(52.6, -72.34), (18.55, -72.34)], 50.95, 51.26)
    rim(b, [(39.9, y0), (42.15, -110.7)], 50.95, 51.24, mat=GREY, tint=None, lod=MID); rim(b, [(42.15, -110.7), (44.2, -110.7), (44.2, -111.6), (55.7, -111.6), (55.7, -108.4)], 50.95, 51.25, lod=MID); rim(b, [(55.7, -104.5), (55.7, -91.5)], 50.95, 51.25, lod=MID)
    sector(b, (57.9, -86.4), (60.6, -89.7), 55.4, 2.75); sector(b, (55.0, -90.9), (56.6, -90.9), 55.4, 2.4); sector(b, (58.8, -72.75), (54.9, -72.75), 55.4, 2.6)
    # lower block at the lane, a ledge between it and the tower
    m = [(20.55, -89.35), (19.26, -89.35), (19.26, -113.17), (36.3, -113.17)]; t = run(b, m, 23.25, .4, mat=METAL, closed=False, name="block at the lane", tint=134); level(b, m + [(36.3, -108.4), (35.3, -108.4), (35.3, -104.1)], 23.25, **SHADY); rim(b, m, 23.25, 23.45, tint=134)
    run(b, [(19.26, -88.06), (19.26, -89.35)], 18.9, .4, mat=METAL, closed=False, name="ledge at the lane", tint=134); level(b, [(19.26, -88.06), (19.26, -89.35), (20.55, -89.35)], 18.9, **SHADY, lod=MID)
    for z in (20.6, 16.7, 12.7, 8.8): t[1].put(Curtain(22.0, 1.75, cols=14, rows=1, cap=(.07, .06), mat=FRAME, glass="glass_curtain", depth=.12), 12.05, z, use="lab"); t[2].put(Curtain(12.4, 1.75, cols=8, rows=1, cap=(.07, .06), mat=FRAME, glass="glass_curtain", depth=.12), 7.6, z, use="lab")
    t[1].put(Door(3.4, 3.3, leaves=1, leaf=Leaf("p" * 6, tuple(k / 6 for k in range(1, 6)), handle=None, hardware=False), mat="paint_grey", kind="dock", use="office"), 5.15, 1.55); t[1].put(Door(1.0, 2.2, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", kind="exit", use="stair"), 9.75, 1.55)


def sector(b, p, q, z, h):
    """Aerials of a mobile phone company at the edge of a roof: three tall panels on a frame of pipes from p to q that look away to the right of that line, radio boxes behind them, ballast at the feet."""
    p, q = np.array(p, float), np.array(q, float); L = float(np.hypot(*(q - p)))
    with b.at(*p, z, rot=float(np.degrees(np.arctan2(*(q - p)[::-1])))) as a:
        for i in range(3):
            x = L * (i + .5) / 3; a.box(x - .16, x + .16, -.34, -.18, h - 1.85, h, "paint_ivory", skip="D", lod=MID); a.box(x - .04, x + .04, -.14, -.06, .1, h - .1, "galvanized", skip="D", lod=FINE); a.box(x - .17, x + .17, 0, .16, h - 1.5, h - .85, "paint_grey", lod=FINE)
            a.bar([(x, -.1, h - .9), (x, 1.5, .15)], .05, .05, "galvanized", lod=FINE); a.box(x - .3, x + .3, 1.2, 1.8, 0, .2, "concrete_cast", skip="D", bevel=0, lod=FINE)
        for v in (h - 1.6, h - .4): a.bar([(0, -.1, v), (L, -.1, v)], .06, .06, "galvanized", lod=FINE)
        a.box(0, L, -.4, .1, 0, .14, "galvanized", skip="D", bevel=0, lod=MID)


# ---------------------------------------------------------------- behind it: court building, link to the Annex
def court(b):
    """One storey higher than the road, roof at 19.4, between the concrete block and the rear wing; link to the Annex over the service road."""
    co = mass(b, [(73.7, -104.0), (107.55, -104.0), (107.55, -71.5), (89.6, -71.5), (89.6, -76.6), (76.6, -76.6), (76.6, -71.5), (73.7, -71.5)], 19.35, WHITE, GRAV, name="court building", rtint=100, edge=COL); level(b, rect(76.6, 89.6, -76.6, -71.5), 11.3, GRAV, tint=100)
    mass(b, [(73.7, -110.6), (102.76, -110.6), (102.76, -113.86), (107.55, -113.86), (107.55, -104.0), (73.7, -104.0)], 11.2, WHITE, GRAV, name="link", rtint=TAN, edge=COL)
    co[1].grid(WING, (12.2, 15.8), [3.0, 8.2, 13.4, 18.6, 23.8, 28.4], rooms=1); co[1].row(Window(1.67, 1.65, Fixed(1, 1), depth=.2, mat="aluminium"), 7.6, [3.0, 8.2, 13.4, 18.6, 23.8, 28.4], use="office")
    co[1].row(Door(3.4, 3.3, leaves=1, leaf=Leaf("p" * 6, tuple(k / 6 for k in range(1, 6)), handle=None, hardware=False), mat="paint_grey", kind="dock"), 1.78, [15.4, 20.0], use="office"); co[1].put(Door(1.0, 2.2, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", kind="service", use="stair"), 23.4, 1.75)
    br = mass(b, rect(107.55, 123.35, -108.2, -104.1), 10.8, METAL, GRAV, z0=7.0, name="link over the road", rim=.35, rtint=235, edge=FRAME, inner=True); level(b, rect(107.55, 123.35, -108.2, -104.1), 7.0, "concrete_smooth", down=True)
    for g in (br[0], br[2]): g.put(Curtain(14.2, 1.7, cols=9, rows=1, cap=(.06, .05), mat="aluminium", glass="glass_curtain", depth=.1), g.L / 2, 8.1, use="lobby", floor=7.2)
    mass(b, rect(107.55, 111.8, -114.5, -108.75), 6.3, RAW, GRAV, name="low building at the road", rim=.15, rtint=100, edge=COL)      # only the lidar knows it
    # flat roofs beside the tower: a higher one behind a kerb, a gutter with five beams over it, wells down to older roofs
    old = dict(mat=METAL, roof="roof_gravel", rtint=60, edge=FRAME)      # these are grey
    mass(b, [(60.3, -109.3), (70.8, -109.3), (70.8, -103.2), (72.3, -103.2), (72.3, -87.5), (60.3, -87.5)], 34.8, z0=20, rim=.6, **old); b.box(63.45, 63.75, -109.0, -87.8, 34.8, 35.38, METAL, skip="D", lod=FINE)
    mass(b, [(60.85, -87.5), (72.3, -87.5), (72.3, -103.2), (70.8, -103.2), (70.8, -109.3), (73.7, -109.3), (73.7, -73.2), (60.85, -73.2)], 31.2, z0=11, rim=.2, **old); rim(b, [(73.7, -109.3), (73.7, -73.2), (60.85, -73.2)], 31.4, 32.2)
    for y in (-87.7, -91.4, -95.3, -98.9, -102.6): b.box(72.25, 73.95, y - .37, y + .37, 34.0, 34.7, RAW, skip="L", lod=MID); b.box(73.55, 73.95, y - .37, y + .37, 31.2, 34.0, RAW, skip="TD", lod=FINE)
    mass(b, [(55.7, -95.0), (58.1, -95.0), (60.3, -95.0), (60.3, -91.5), (55.7, -91.5)], 27.1, z0=15, rim=.2, **old); mass(b, rect(55.7, 57.8, -111.3, -95.0), 26.3, z0=15, rim=.2, **old); mass(b, rect(57.8, 60.3, -111.0, -103.1), 23.2, z0=15, rim=.2, **old); mass(b, rect(57.8, 60.3, -103.1, -95.0), 32.3, z0=15, rim=.2, **old)
    # stair of the 1970s between the walls of the old hospital, the same raw concrete as in centre_hospital.py beside it: two piers, between them a slot with one window to a storey (studentcenter/138)
    raw = dict(mat="concrete_beige", tint=45, roof=GRAV, rtint=150, edge="concrete_cast"); mass(b, rect(8.2, 12.2, -75.6, -67.4), 26.3, z0=25.4, name="head of the stair", **raw); level(b, rect(9.4, 11.85, -75.6, -75.1), 25.4, "concrete_beige", down=True, tint=45, lod=MID)
    s = run(b, [(8.2, -75.6), (9.4, -75.6), (9.4, -75.1), (11.85, -75.1), (11.85, -75.6), (12.2, -75.6), (12.2, -67.4), (8.2, -67.4)], 25.4, mat="concrete_beige", tint=45, name="stair")
    for k in range(5): s[2].put(Window(2.41, 2.07, Fixed(2, 1, stile=.06), depth=.14, frame=.05, mat="bronze_dark", glass="glass_dark"), 1.225, 5.8 + 4.135 * k, use="stair")
    mass(b, rect(12.2, 18.05, -75.6, -72.3), 11.2, **raw)


def build():
    b = Building("emory-university-hospital-west", "Emory University Hospital, west side", osm=["way/61494982"], origin=(234.3, 233.1), angle=-63.83, floors=(2.6, 6.9, 11.2, 15.1, 19.1, 23.35, 27.3, 31.25, 35.2, 39.15, 43.1, 47.05)); b.paving = getattr(b, "paving", [])
    b.thrift = "far"
    f, x0 = west_low(b); entrance(b, f, x0); stairs(b); upper_level(b); block(b); roof_plant(b); tower(b); court(b)
    b.note("emory-university-hospital-west: north side at the service lane (roller door, exit) and the south end are not on any photograph; their windows and doors are guesses.")
    b.note("emory-university-hospital-west: ribbons of the north side of the concrete block are read from aerial photographs (+-.5 m); windows of the tower below the fifth storey, the inside of its attic and the slot in its north wall are guesses.")
    return b


if __name__ == "__main__": build().save(budget=(60000, 9000, 2200), check="--check" in sys.argv)
