"""West part of Emory University Hospital, toward the Quad: two storeys with a colonnade and the round canopy of the entrance (about 2004), the raw concrete block of the
1970s with its landing pad, the tower with ribbons of glass, court building and link to the Annex. Way 61494982; the old front on Clifton Road is centre_hospital.py.

Frame and sources as there: x along Clifton Road to the south-south-east, y toward the street, z height minus 280 m; this side looks to -y."""
import os, sys
sys.path.insert(0, os.environ.get("EMORY_KIT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from centre_hospital import pad, COL, FRAME, GRAV, MEMB, METAL, RAW, S11, STONE, W, WHITE, WING, level, mass, rect, run
import numpy as np

BROWN, TEAL = "metal_taupe", "spandrel_teal"
U = lambda k: 63.02 + 3.487 * k                               # columns of the west front, k = -8 .. 13
F = lambda k: 23.35 + 3.95 * k                                # floors of the glass ribbon tower


def side(b, pts, x0, x1, mat, **kw):
    """Side view (y, z), any direction, drawn from x0 to x1."""
    q = np.array(pts, float); a, c = q.T; b.slab([tuple(p) for p in (q if (a * np.roll(c, -1) - np.roll(a, -1) * c).sum() < 0 else q[::-1])], x0, x1, mat, **kw)


def joints(f, us=(), zs=(), lo=None, hi=None, w=.014):
    """Open joints of wall panels: thin dark lines, near the camera only. zs: heights, or (height, u0, u1)."""
    for u in us:
        with f.on(u, 0) as p: p.quad((-w / 2, -.005, lo), (w / 2, -.005, lo), (w / 2, -.005, hi), (-w / 2, -.005, hi), "sign_dark", lod=FINE)
    for z in zs:
        z, a, c = z if isinstance(z, tuple) else (z, 0, f.L)
        with f.on(0, z) as p: p.quad((a, -.005, 0), (c, -.005, 0), (c, -.005, w), (a, -.005, w), "sign_dark", lod=FINE)


def slats(b, x0, x1, y0, y1, z, pitch=.217, lean=.10, h=.10, mat=COL):
    """Leaning strips across a gap, seen from both sides; far away every fourth one, four times as wide."""
    for l, s in ((0, 1), (1, 4)):
        x = np.arange(x0 + pitch * s / 2, x1, pitch * s); a = lean * s / 2; n = len(x); o = np.ones(n)
        q = np.stack([np.c_[x - a, o * y0, o * z], np.c_[x + a, o * y0, o * (z + h)], np.c_[x + a, o * y1, o * (z + h)], np.c_[x - a, o * y1, o * z]], 1)
        i = np.arange(n)[:, None, None] * 4; I = np.concatenate([i + np.array([[0, 1, 2], [0, 2, 3]]), i + np.array([[2, 1, 0], [3, 2, 0]])]).reshape(-1, 3); b.tris(q.reshape(-1, 3), I, mat, crease=1, lod=(l,))


# ---------------------------------------------------------------- side toward the Quad
def shelf(p, w=1.86):
    """White sunshade in front of a tall window."""
    p.box(-w / 2, w / 2, -.76, -.71, 0, .19, FRAME, lod=MID)
    for s in (-1, 1): p.box(s * w / 2 - (.05 if s > 0 else 0), s * w / 2 + (.05 if s < 0 else 0), -.71, .2, .02, .17, FRAME, skip="F", lod=MID)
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
    level(b, lo + [(29.4, -157.3), (24.9, -134)], 7.2, MEMB)
    up = [(24.9, -134), (29.4, -157.3), (113.25, -157.3), (113.25, -155.2), (117, -155.2), (117, -137.4), (110.1, -137.4), (110.1, -134.26)]
    w = run(b, up, 11.2, mat=W, closed=False, name="west front"); f = w[1]; x0 = 29.4; w.band(7.66, P.band(.05, .31), STONE, sides=[w[0], f]); f.zone(-9, 2.5, W, tint=100)
    level(b, [(24.9, -134), (29.4, -157.3), (113.25, -157.3), (113.25, -155.2), (117, -155.2), (117, -137.4), (110.1, -137.4), (110.1, -134.26), (102.84, -134.26), (102.84, -137.4), (36, -137.4), (36, -134)], 11.2, GRAV); ladder(b, (24.0, -134), (28.6, -158.15), .86); ladder(b, (28.6, -158.15), (113.25, -158.15), .85)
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
        with b.at(x, -158.72, 5.3) as p: p.revolve(Profile(.02, 0).to(.085, 0).to(.085, .4).to(.02, .4), "lamp_glow", n=(10, 6, 0)); p.mark("light", 0, -.1, .2, light="wall")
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
        q = np.array(L[s]); q[-1, 2] -= rise; b.handrail(q, h=.93, mat="paint_black", kind="bar", post=1.05, rails=1)
        b.bar(q + [0, 0, .13], .012, .035, "paint_black")
    for s, tops in ((-1, (1.0, .64, .42)), (1, (.86, .54, .36))):          # walls beside the two lower flights, spreading at the foot
        q = [np.array(fl[1][0]) + ax(-20)[1] * .4 + ax(-20)[0] * s * (w / 2 + .24), np.array(fl[2][0]) + ax(-24)[1] * .5 + ax(-24)[0] * s * (w / 2 + .24), np.array(fl[2][0]) - ax(-24)[1] * 1.0 + ax(-24)[0] * s * (w / 2 + .75)]
        with b.lod(MID): b.garden_wall([tuple(p) for p in q], list(tops), "granite_ashlar", thick=.42, base=-.75, coping=.09, coping_mat="granite", over=.03)
    b.paving.append(np.round(b.campus(np.array([(59.7, -166.2), (62.6, -166.95), (62.8, -166.2), (106.5, -166.3), (106.5, -163.2), (104, -161.2), (70.4, -161.2), (70.4, -157.4), (57.0, -157.4), (57.0, -161.6), (58.4, -164.2)])), 2).tolist())


def upper_level(b):
    """Second level with a round north end, a teal window over the entrance and plain panels."""
    t = np.radians(np.linspace(125, 233.4, 11)); arc = [(42.2 + 9.1 * np.cos(a), -147.5 + 9.1 * np.sin(a)) for a in t]; ring = [(36.9, -137.0)] + arc + [(67.7, -154.8), (67.7, -137.0)]
    w = run(b, ring, 15.43, 11.0, mat=METAL, closed=False, name="second level", tint=150); level(b, ring, 15.3, MEMB)
    w.zone(15.0, 15.45, FRAME); w.zone(11, 11.75, FRAME); w.band(15.0, P.band(.05, .43), FRAME)
    pan = Panel(1.62, 2.25, "stucco_taupe", .05)
    for f in w[1:11]: f.put(pan, f.L / 2, 11.75)
    f = w[11]; x0 = arc[-1][0]; f.row(pan, 11.75, [38.35 - .88 + 1.755 * k - x0 for k in range(9) if 38.35 - .88 + 1.755 * k - x0 > .85 and 38.35 + 1.755 * k < 52.6])
    xs = [58.55 + 1.755 * k for k in range(5)]; f.put(Curtain(10.2, 2.6, cols=[(x - 57) / 10.2 for x in xs], rows=[2.2 / 2.6], cap=(.07, .06), mat=FRAME, glass="glass_curtain", spandrel=(1,), spandrel_mat=TEAL, depth=.08), 62.1 - x0, 11.75, use="office", floor=11.2)
    w[12].put(Curtain(1.05, 2.6, cols=1, rows=[2.2 / 2.6], cap=(.07, .06), mat=FRAME, glass="glass_curtain", spandrel=(1,), spandrel_mat=TEAL, depth=.08), .73, 11.75, use="office", floor=11.2)
    joints(f, [x - x0 for x in (52.35, 54.7, 56.9)], [14.35], lo=11.75, hi=15.0); joints(w[12], np.arange(2.6, 17, 1.755), [14.35], lo=11.4, hi=15.0)
    mass(b, rect(32, 36.2, -140, -134.6), 15.0, METAL, MEMB, z0=11.0)


# ---------------------------------------------------------------- concrete block
SLOTS = ((59.9, 61.05), (65.3, 67.45), (71.95, 74.15), (78.6, 80.85), (85.3, 87.5), (92.0, 94.2), (98.7, 100.9))


def block(b):
    """Raw board marked concrete: piers and dark slots, three ribbons, a crown on inclined brackets."""
    p = [(36.3, -111.3), (36.3, -137.6)]
    for a, c in SLOTS: p += [(a, -137.6), (a, -136.6), (c, -136.6), (c, -137.6)]
    p += [(102.84, -137.6), (102.84, -134.26), (110.1, -134.26), (110.1, -113.86), (102.76, -113.86), (102.76, -109.9)]
    for a, c in SLOTS[:2:-1]: p += [(c, -109.9), (c, -110.9), (a, -110.9), (a, -109.9)]
    p += [(58.2, -109.9), (58.2, -111.3)]; w = run(b, p, 33.25, 10.8, mat=RAW, name="concrete block", collide=False, shadow=False, lod=MID)
    run(b, [(36.3, -111.3), (36.3, -137.6), (102.84, -137.6), (102.84, -109.9), (58.2, -109.9), (58.2, -111.3)], 33.25, 10.8, mat=RAW, name="concrete block far", collide=False, shadow=False, lod=FAR)
    for a, c in SLOTS:
        for q in ([(a, -137.75), (c, -137.75)], [(c, -109.75), (a, -109.75)]) if a > 75 else ([(a, -137.75), (c, -137.75)],): (x0, y0), (x1, y1) = q; b.quad((x0, y0, 11), (x1, y1, 11), (x1, y1, 33.2), (x0, y0, 33.2), "glass_dark", lod=FAR)
    for z, h in ((27.68, 1.51), (23.76, 1.59), (19.83, 1.65)): b.quad((40.6, -137.75, z), (51.4, -137.75, z), (51.4, -137.75, z + h), (40.6, -137.75, z + h), "glass_dark", lod=FAR)
    lines = (14.95, 19.1, 23.0, 26.95, 31.14)
    for f in w:
        if f.L > 2.5: joints(f, [f.L / 2] if 3 < f.L < 7 else np.arange(3.6, f.L - 1, 3.6) if f.L > 7 else (), lines, lo=11, hi=33.25, w=.02)
    pane = lambda W_, h: Window(W_ - .08, h, Fixed(1, 1, stile=.05), div_x=[0] if W_ > 1.5 else (), mullion=.34, frame=.05, mat=BROWN, glass="glass_dark", depth=.14)
    for a, c in SLOTS:
        for y in (-136.6, -110.9):
            f = w.near((a + c) / 2, y)
            if abs(f.L - (c - a)) > .02 or abs(f.point(f.L / 2)[1] - y) > .1: continue
            f.zone(11, 29.68, BROWN); f.zone(31.6, 33.25, BROWN)
            for z, h in ((15.9, 2.0), (19.8, 2.0), (23.65, 2.05), (27.6, 2.0), (31.6, 1.62)): f.put(pane(c - a, h), f.L / 2, z, use="bedroom")
    f = w[1]; rib = lambda h: Curtain(10.8, h, cols=12, rows=1, cap=(.28, .10), hcap=(.09, .10), mat=BROWN, glass="glass_dark", depth=.30)
    for z, h in ((27.68, 1.51), (23.76, 1.59), (19.83, 1.65)): f.put(rib(h), 46.0 - 36.3, z, use="bedroom")
    n = w[0]
    for z in (27.68, 23.76, 19.83, 15.9, 31.6): n.put(Curtain(21.6, 1.58, cols=24, rows=1, cap=(.28, .10), hcap=(.09, .10), mat=BROWN, glass="glass_dark", depth=.30), 13.5, z, use="bedroom")
    s = run(b, [(102.84, -134.26), (110.1, -134.26), (110.1, -113.86), (102.76, -113.86)], 10.9, mat=RAW, closed=False, name="foot of the concrete block"); joints(s[1], np.arange(3.6, 19, 3.6), (3.2, 7.1), lo=1, hi=10.9, w=.02)
    # foot toward the lane behind the house: no photograph shows it, doors where a delivery yard has them (guess)
    y = run(b, [(102.84, -113.86), (102.84, -109.9), (58.2, -109.9), (58.2, -111.3), (36.3, -111.3), (36.3, -134.0), (24.9, -134.0)], 10.9, mat=RAW, closed=False, name="foot toward the lane"); f, g, h = y[1], y[3], y[4]; level(b, rect(24.9, 36.3, -137.6, -134.0), 10.85, GRAV)
    for q in (f, h): joints(q, np.arange(3.6, q.L - 1, 3.6), (3.2, 7.1), lo=1.5, hi=10.9, w=.02)
    z = lambda q, u: float(b.ground(*q.point(u, .7))) + .03
    shut = lambda wd, hh: Door(wd, hh, leaves=1, leaf=Leaf("p" * 9, tuple((i + 1) / 9 for i in range(8)), handle=None, hardware=False, stile=.04, kick=.0), mat=METAL, frame=.08, depth=.2, kind="dock", reader=False)
    h.put(shut(3.4, 3.4), 8.4, z(h, 8.4))
    for q, u in ((f, 34.2), (h, 16.2)): q.put(Door(1.0, 2.2, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", kind="service"), u, z(q, u))
    for q, u in ((f, 34.2), (h, 12.3)):
        with q.on(u, z(q, u) + 3.75) as p: p.wall_light("pack")
    for q, us in ((f, (30.6, 37.8, 41.4)), (h, (3.6, 19.8))): [q.put(Panel(1.8, 1.0, "louver", .06), u, 5.6) for u in us]
    # crown, its outer edge higher than the roof
    c = [(35.25, -111.3), (35.25, -138.45), (59.9, -138.45), (59.9, -138.08), (102.84, -138.08), (102.84, -134.26), (110.1, -134.26), (110.1, -113.86), (102.76, -113.86), (102.76, -109.3), (58.2, -109.3), (58.2, -111.3)]
    k = run(b, c, 36.2, 33.25, mat=RAW, name="crown"); level(b, c, 33.25, RAW, down=True, lod=MID); i = offset_ring(np.array(c), -1.0); m = len(c)
    for j in range(m):
        h = (j + 1) % m
        if j != 11 and j != 10: b.quad((*c[j], 36.2), (*c[h], 36.2), (*i[h], 35.45), (*i[j], 35.45), COL, tint=112)
    level(b, i, 35.3, GRAV); joints(k[2 - 1], np.arange(3.6, 24, 3.6), lo=33.25, hi=36.2, w=.02); joints(k[3], np.arange(3.6, 42, 3.6), lo=33.25, hi=36.2, w=.02)
    # projecting top storey between the brackets
    q = run(b, [(38.87, -137.6), (38.87, -138.45), (52.75, -138.45), (52.75, -137.6)], 33.25, 30.23, mat=RAW, closed=False, name="top storey", shadow=False, collide=False); q.zone(31.64, 33.22, COL)
    q[1].row(Window(1.76, 1.35, Fixed(1, 1, stile=.07), depth=.12, frame=.05, mat="aluminium"), 31.8, [41.1 - 38.87, 46.82 - 38.87, 50.06 - 38.87], use="bedroom"); level(b, rect(38.87, 52.75, -138.45, -137.6), 30.23, RAW, down=True)
    side(b, [(-137.6, 26.8), (-139.35, 30.2), (-139.35, 34.5), (-137.6, 34.5)], 38.86, 39.45, RAW, lod=MID)
    for x in (52.71, 59.55): side(b, [(-137.6, 11), (-138.4, 11), (-138.4, 27.45), (-140.4, 29.45), (-140.4, 35.05), (-137.6, 35.05)], x, x + .35, RAW, lod=MID)
    b.box(53.06, 59.55, -140.25, -140.05, 30.0, 32.03, RAW, skip="LR"); level(b, rect(53.06, 59.55, -140.05, -138.45), 31.17, RAW); level(b, rect(53.06, 59.55, -140.25, -137.6), 30.0, RAW, down=True)
    q = run(b, [(53.06, -138.45), (59.55, -138.45)], 33.25, 31.1, mat=COL, closed=False, name="tray", shadow=False, collide=False)[0]; q.put(Window(1.76, 1.35, Fixed(1, 1, stile=.07), depth=.12, frame=.05, mat="aluminium"), 57.55 - 53.06, 31.8, use="bedroom")
    # open balcony at the corner
    for x0, x1, y0, y1 in ((35.25, 38.87, -138.45, -138.25), (35.25, 35.45, -138.25, -134.6)): b.box(x0, x1, y0, y1, 30.03, 31.62, RAW)
    level(b, rect(35.25, 38.87, -138.45, -134.6), 30.03, RAW, down=True); level(b, rect(35.25, 38.87, -138.45, -134.6), 30.35, RAW); b.handrail([(35.4, -134.6, 31.62), (35.4, -138.3, 31.62), (38.8, -138.3, 31.62)], h=.44, mat=BROWN, kind="bar", post=1.2)
    b.box(35.25, 36.35, -134.6, -134.4, 30.03, 33.25, RAW); f.zone(11, 30.0, RAW)


def roof_plant(b):
    """On the concrete block: landing pad for helicopters, four cooling fans, lift heads."""
    z = 35.3; x0, x1, y0, y1 = 52.4, 66.3, -131.4, -118.4; b.box(x0 + 2.5, x1 - 1.5, y0 + 2.5, y1 - 1.5, z, 39.9, RAW, skip="TD")
    b.box(x0, x1, y0, y1, 40.35, 40.8, "bronze_dark", skip="T", bevel=0); level(b, rect(x0, x1, y0, y1), 40.8, MEMB, tint=170)
    with b.at((x0 + x1) / 2, (y0 + y1) / 2, 40.812) as p:     # the red H
        for a in (-1.6, 1.0): p.quad((a, -2.6, 0), (a + .6, -2.6, 0), (a + .6, 2.6, 0), (a, 2.6, 0), "paint_signal_red", lod=MID)
        p.quad((-1.0, -.3, 0), (1.0, -.3, 0), (1.0, .3, 0), (-1.0, .3, 0), "paint_signal_red", lod=MID)
    for (a, c), (d, e) in (((x0, y0), (x1, y0)), ((x0, y1), (x0, y0))):      # safety net on brackets round the deck
        n = np.array([(e - c), -(d - a)], float); n /= np.hypot(*n); o = n * 1.3; b.bar([(a + o[0], c + o[1], 40.95), (d + o[0], e + o[1], 40.95)], .06, .06, "bronze_dark"); L = np.hypot(d - a, e - c)
        for t in np.linspace(.03, .97, max(4, int(L / 1.8))): x, y = a + (d - a) * t, c + (e - c) * t; b.bar([(x, y, 40.6), (x + o[0], y + o[1], 40.93)], .05, .05, "bronze_dark", lod=FINE)
    b.box(x1, 71.4, -130.6, -120.3, 39.1, 39.5, MEMB, skip="L"); b.box(67.6, 70.8, -129, -122, z, 39.1, RAW, skip="TD", lod=MID)
    y0, y1 = -118.36, -114.5      # ramp from the pad to the lift, white parapets
    b.poly([(50.2, y0, 39.0), (65.9, y0, 40.8), (65.9, y1, 40.8), (50.2, y1, 39.0)], MEMB, tint=160); level(b, rect(46.8, 50.2, y0, y1), 39.0, MEMB, tint=160); b.box(46.8, 50.2, y0, y1, z, 39.0, RAW, skip="TD")
    for y, r in ((y0, 1), (y1, -1)):
        e = [(50.2, y, 38.4), (65.9, y, 40.2), (65.9, y, 41.7), (50.2, y, 39.9)]; b.poly(e if r > 0 else e[::-1], METAL, tint=150); b.poly(e[::-1] if r > 0 else e, METAL, tint=150)
    for x in (54.5, 59.5, 64.5): b.box(x - .2, x + .2, -118.0, -114.9, z, 38.4 + (x - 50.2) * .115, RAW, skip="TD", lod=MID)
    x0, x1, y0, y1 = 73.5, 81.95, -133.9, -114.2; w = run(b, rect(x0, x1, y0, y1), 41.9, z, mat=METAL, name="cooling towers", tint=112); level(b, rect(x0, x1, y0, y1), 41.9, METAL, tint=100); b.box(71.4, x0, y0, y1, z, 38.4, METAL, skip="DR", tint=112)
    for f in (w[1], w[3]):
        for k in range(4): f.put(Panel(4.1, 2.6, "louver", .12), 2.5 + 4.9 * k, z + 1.0)
    b.box(76, 79.4, y0 + .7, y1 - .7, 41.9, 42.95, "hvac", skip="D", top="metal_panel_dark", lod=FAR)
    for k in range(4):
        with b.at(77.7, y0 + 2.5 + 4.9 * k, 41.9, lod=MID) as p: p.revolve(Profile(2.0, 0).to(1.85, .5).to(1.95, 1.15).to(1.8, 1.15).to(1.72, .5), "hvac", n=(20, 12, 6), caps=False); p.revolve(Profile(1.8, .62).to(0, .62), "shadow_void", n=(20, 12, 6), caps=False); p.box(-1.75, 1.75, -.12, .12, .75, .95, "hvac", lod=MID); p.revolve(Profile(.32, .6).to(.32, 1.2).to(0, 1.25), "hvac", n=(8, 5, 0), caps=False)
    mass(b, rect(87.0, 93.0, -128.4, -119.7), 39.65, RAW, GRAV, z0=z, name="penthouse", rim=.25)
    with b.at(96.5, -123, z) as p: p.box(-2.2, 2.2, -2.2, 2.2, 0, .5, COL, skip="D", lod=MID); p.box(-1.8, 1.8, -1.8, 1.8, .5, .52, GRAV, skip="D", lod=MID)
    for x, y, r in ((44, -124, 0), (47.5, -131, 90), (105.5, -120, 0), (77, -133.5, 0)):
        with b.at(x, y, z, rot=r, lod=MID) as p: p.equipment(2.6, 1.6, 1.3)


# ---------------------------------------------------------------- tower with the glass ribbons
def tower(b):
    T = [(35.3, -111.3), (55.7, -111.3), (55.7, -91.5), (60.85, -91.5), (60.85, -72.34), (17.3, -72.34), (17.3, -87.5), (35.0, -104.4)]
    w = run(b, T, [54.3, 50.95, 50.95, 50.95, 50.95, 50.95, 50.95, 54.0], .4, mat=METAL, name="tower", tint=140); level(b, T, 50.95, MEMB)
    f = w[6]; f.zone(23.3, 50.95, "metal_taupe_light"); f.zone(1, 23.3, METAL)                              # slanted side: sixteen bays, seven storeys
    for k in range(7): f.put(Curtain(f.L - .5, 2.8, cols=16, rows=[.13, .80], cap=(.09, .10), hcap=(.06, .07), mat=FRAME, glass="glass_curtain", spandrel=(0, 2), spandrel_mat=TEAL, depth=.10), f.L / 2, F(k) + .45, use="bedroom", floor=F(k))
    f = w[4]
    for k in range(7): f.put(Curtain(27.5, 1.95, cols=18, rows=[.28], cap=(.06, .06), hcap=(.08, .06), mat=FRAME, glass="glass_curtain", spandrel=(0,), spandrel_mat=TEAL, depth=.12), 60.85 - 39.75, F(k) + .75, use="bedroom", floor=F(k)); f.put(Window(1.0, 1.7, Fixed(1, 1), depth=.15, mat="bronze_dark", glass="glass_dark"), 3.35, F(k) + .9, use="stair")
    f.put(Curtain(2.0, 26.6, cols=2, rows=14, cap=(.06, .06), mat=FRAME, glass="glass_curtain", depth=.12), 60.85 - 20.5, 24.0, use="stair", floor=F(3))
    w[5].put(Curtain(1.7, 26.0, cols=1, rows=7, cap=(.06, .06), mat="bronze_dark", glass="glass_dark", depth=.5), w[5].L / 2, 24.2, use="stair", floor=F(3))
    e = w[0]; bay = lambda x, W_, k, h=3.45: e.put(Window(W_, h, Fixed(1, [.28, .8]), depth=.12, frame=.06, muntin=.05, mat=FRAME, glass="glass_curtain"), x - 35.3, F(k) + .45, use="lobby", floor=F(k))
    for k in (6, 5, 4): bay(39.15, 1.1, k); bay(48.2, 1.6, k, 2.4)
    for k in (6, 5):                                          # pointed bay window
        z = F(k) + .45
        for (x, y), (u, v) in (((40.6, 0), (42.4, -1.0)), ((42.4, -1.0), (44.2, 0))):
            A, B = (x, -111.3 + y), (u, -111.3 + v); b.quad((*A, z), (*B, z), (*B, z + 3.45), (*A, z + 3.45), "glass_curtain")
            for h in (0, .95, 2.75, 3.4): b.bar([(*A, z + h), (*B, z + h)], .07, .07, FRAME)
        for c, s in ((z, True), (z + 3.45, False)): level(b, [(40.6, -111.3), (42.4, -112.3), (44.2, -111.3)], c, FRAME, down=s)
        b.bar([(42.4, -112.3, z), (42.4, -112.3, z + 3.45)], .09, .09, FRAME)
    # screen wall over the west end with a gap, penthouse under a wide slab
    b.box(35.3, 55.7, -111.0, -110.9, 50.95, 54.3, METAL, skip="FD", tint=140)
    for x0, x1, y0, y1 in ((45.7, 55.7, -108.1, -104.9), (35.5, 40.0, -108.9, -105.6)): b.box(x0, x1, y0, y1, 50.95, 54.0, METAL, skip="D", tint=140, top=MEMB)
    b.box(55.4, 55.7, -111.0, -108.1, 50.95, 54.0, METAL, skip="D", tint=140)
    q = run(b, [(18.2, -85.34), (48.5, -85.34), (48.5, -91.5), (60.85, -91.5), (60.85, -72.34), (52.75, -72.34), (52.75, -74.1), (18.2, -74.1)], [56.5, 56.5, 55.4, 55.4, 55.4, 55.4, 56.5, 56.5], 50.95, mat=METAL, name="penthouse", tint=128); level(b, rect(48.5, 60.85, -91.5, -72.34), 55.4, GRAV)
    for g in (q[0], q[6]): g.put(Curtain(g.L - 1.2, 2.2, cols=int(g.L / 2.2), rows=1, cap=(.5, .08), hcap=(.1, .08), mat=METAL, glass="glass_dark", depth=.15), g.L / 2, 53.6, use="office")
    s = rect(16.45, 54.5, -87.09, -72.34); b.extrude(s, 56.5, 57.13, FRAME, top=False, tint=140); level(b, s, 56.5, "metal_taupe_light", down=True); level(b, s, 57.13, GRAV, tint=110)
    r = run(b, [(18.2, -72.34), (17.3, -72.34), (17.3, -87.5), (35.0, -104.4), (35.3, -111.3)], [52.0, 52.0, 52.0, 54.0], 50.95, mat=METAL, closed=False, name="tower rim", tint=140, thick=.2, inner=METAL)
    run(b, [(48.5, -72.34), (18.2, -72.34)], 52.0, 50.95, mat=METAL, closed=False, name="tower rim street", tint=140, thick=.2, inner=METAL)
    with b.at(54.6, -108, 54.0) as p:                         # wind sock
        p.pipe([(0, 0, -3), (0, 0, 5.2)], .05, "paint_signal_red")
        with p.at(0, 0, 4.7, tilt=(0, 70)) as s: s.revolve(Profile(.12, -1.7).to(.24, 0), "paint_signal_red", n=(10, 6, 0), caps=False)
    # lower block at the lane
    m = [(19.26, -89.5), (19.26, -113.17), (35.0, -113.17), (35.0, -104.4)]; t = run(b, m, 23.6, .4, mat=METAL, closed=False, name="block at the lane", tint=134); level(b, m, 23.25, GRAV)
    for z in (20.6, 16.7, 12.7, 8.8): t[0].put(Curtain(22.0, 1.75, cols=14, rows=1, cap=(.07, .06), mat=FRAME, glass="glass_curtain", depth=.12), 11.9, z, use="lab"); t[1].put(Curtain(12.4, 1.75, cols=8, rows=1, cap=(.07, .06), mat=FRAME, glass="glass_curtain", depth=.12), 7.6, z, use="lab")
    t[0].put(Door(3.4, 3.3, leaves=1, leaf=Leaf("p" * 6, tuple(k / 6 for k in range(1, 6)), handle=None, hardware=False), mat="paint_grey", kind="dock", use="office"), 5.0, 1.55); t[0].put(Door(1.0, 2.2, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", kind="exit", use="stair"), 9.6, 1.55)

# ---------------------------------------------------------------- behind it: court building, link to the Annex
def court(b):
    """One storey higher than the road, roof at 19.4, between the concrete block and the rear wing; link to the Annex over the service road."""
    co = mass(b, [(73.7, -104.0), (107.55, -104.0), (107.55, -71.5), (89.6, -71.5), (89.6, -76.6), (76.6, -76.6), (76.6, -71.5), (73.7, -71.5)], 19.35, WHITE, name="court building"); li = mass(b, rect(73.7, 107.55, -110.6, -104.0), 11.2, WHITE, name="link"); level(b, rect(76.6, 89.6, -76.6, -71.5), 11.3, GRAV)
    mass(b, rect(104.6, 113.6, -108.6, -105.2), 12.85, METAL, MEMB, z0=10.9, rim=.15, name="hood of the link")
    co[1].grid(WING, (12.2, 15.8), [3.0, 8.2, 13.4, 18.6, 23.8, 28.4], rooms=1); co[1].row(Window(1.67, 1.65, Fixed(1, 1), depth=.2, mat="aluminium"), 7.6, [3.0, 8.2, 13.4, 18.6, 23.8, 28.4], use="office")
    co[1].row(Door(3.4, 3.3, leaves=1, leaf=Leaf("p" * 6, tuple(k / 6 for k in range(1, 6)), handle=None, hardware=False), mat="paint_grey", kind="dock"), 1.78, [15.4, 20.0], use="office"); co[1].put(Door(1.0, 2.2, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", kind="service", use="stair"), 23.4, 1.75)
    br = run(b, rect(107.55, 123.35, -108.2, -104.9), 10.8, 7.0, mat=METAL, name="link over the road", collide=False); level(b, rect(107.55, 123.35, -108.2, -104.9), 10.8, MEMB); level(b, rect(107.55, 123.35, -108.2, -104.9), 7.0, "concrete_smooth", down=True)
    for g in (br[0], br[2]): g.put(Curtain(14.2, 1.7, cols=9, rows=1, cap=(.06, .05), mat="aluminium", glass="glass_curtain", depth=.1), g.L / 2, 8.1, use="lobby", floor=7.2)
    # flat roofs beside the tower
    mass(b, rect(60.3, 69.9, -109.3, -88.7), 34.6, METAL, z0=20, rim=.2); mass(b, [(60.85, -88.7), (69.9, -88.7), (69.9, -109.3), (73.7, -109.3), (73.7, -73.2), (60.85, -73.2)], 31.15, METAL, z0=11, rim=.2)
    mass(b, rect(55.7, 60.3, -99.0, -91.5), 27.0, METAL, z0=15, rim=.2); mass(b, rect(55.7, 57.4, -111.3, -99.0), 26.2, METAL, z0=15, rim=.2); mass(b, rect(57.4, 60.3, -109.9, -99.0), 23.1, METAL, z0=15, rim=.2)
    mass(b, rect(8.2, 12.2, -75.6, -67.4), 26.3, METAL); mass(b, rect(12.2, 17.3, -75.6, -72.3), 11.2, METAL)
    for x, y, w_, d, z, h, m in ((94.9, -91.8, 3.2, 13.7, 19.35, 2.75, "hvac"), (79.2, -91.9, 2.6, 12.8, 19.35, 3.25, "hvac"), (76.8, -80.3, 5.2, 1.7, 19.35, 1.45, "hvac"), (76.8, -101.8, 5.2, 1.7, 19.35, 1.45, "hvac"), (92.2, -76.3, 2.4, 3.0, 19.35, 1.2, "hvac"), (64.8, -76.4, 3.0, 4.4, 31.15, 2.7, "hvac"), (70.2, -77.0, 3.2, 5.0, 31.15, 3.4, "hvac"), (69.6, -82.0, 1.6, 6.0, 31.15, 1.2, "hvac"),
                                (65.0, -98.5, 1.2, 14, 34.6, .5, "hvac"), (64.0, -84.0, 2.4, 2.0, 31.15, 1.6, "hvac")):
        with b.at(x, y, z, lod=ALL if h > 2 else MID) as p: p.equipment(w_, d, h, mat=m)
    for q in ([(79.2, -98.2, 20.4), (79.2, -101.0, 20.4)], [(79.2, -85.6, 20.4), (79.2, -81.1, 20.4)], [(26, -98.5, 24.0), (32.5, -108.5, 24.0)]): b.duct(q, 1.3, 1.1)


def build():
    b = Building("emory-university-hospital-west", "Emory University Hospital, west side", osm=["way/61494982"], origin=(234.3, 233.1), angle=-63.83, floors=(2.6, 6.9, 11.2, 15.1, 19.1, 23.35, 27.3, 31.25, 35.2, 39.15, 43.1, 47.05)); b.paving = getattr(b, "paving", [])
    b.thrift = "far"
    f, x0 = west_low(b); entrance(b, f, x0); stairs(b); upper_level(b); block(b); roof_plant(b); tower(b); court(b)
    b.note("emory-university-hospital-west: north side at the service lane (roller door, exit) and the south end are not on any photograph; their windows and doors are guesses.")
    b.note("emory-university-hospital-west: ribbons of the tower toward the street and of the north side of the concrete block are read from aerial photographs (+-.5 m); plant on the roofs is simplified.")
    return b


if __name__ == "__main__": build().save(budget=(60000, 9000, 2200), check="--check" in sys.argv)
