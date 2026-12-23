"""The old row of shops in Emory Village, 1561 to 1583 North Decatur Road (1920s), OSM way/51278051.

Frame: x runs west along the street front from the north-east corner, y into the building, z = world height; origin (-146.53, -301.61), angle 198.37. The side walls lean: x = x0 + .247 y.
Heights of roofs, parapets and walks from the 2018 lidar; fronts from a photograph of 2012 and an evening picture solved together (rms 1.9 px), single shops from close-ups of 2020 to 2024.
Signs are left blank on purpose; house numbers are the real ones."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, ".."), HERE]
import numpy as np
from kit import *
from kit.mesh import prism_mesh
from shapely.geometry import Polygon
from _quad_village import *

K = .247; side = lambda x0, y: (x0 + K * y, y)
BR, RED, TILE, WALK, GRA = "brick_buff", "brick_red", "roof_tile", "walk_concrete", "granite_ashlar"
BLK, CRM, WHT, NVY, SLT, WOD = "paint_black", "paint_cream", "paint_white", "paint_navy", "paint_grey", "metal_taupe"
YA, YC, YD, YE = .20, .10, .0, .28                                                      # planes of the fronts: 1583 to 1579, dark row, tan front, western shops
C1, C2 = (.083, YA), (-2.426, 2.729)                                                    # corners of the splayed entrance of no. 1583
T0, B0, WC, W0 = -10.66, -11.50, -12.36, -13.45                                         # levels: terrace, middle walk, western walk (east and west end)


def mission(half, d1, r, flat, top=-3.42):
    """Upper edge of a mission gable as distances from its middle, left to right: arch, block, two shoulders, a hollow and the flat end that carries an urn."""
    a = [(d, top - .10 * (d / .47) ** 2) for d in (0, .12, .24, .36, .47)] + [(.47, -3.45), (.62, -3.45), (.62, -3.70), (.77, -3.70), (.77, -3.93), (d1, -3.93)]
    if flat: a += arc(d1 + r, -4.43 + r, r, 180, 270, 5) + [(flat - .02, -4.435)] + [(flat + t * .26, -4.43 + .15 * (3 * t * t - 2 * t ** 3)) for t in np.linspace(.1, 1, 6)]
    else: a += arc(d1 + r, -4.27, r, 180, 360, 9)
    a.append((half, -4.28)); return [(-x, z) for x, z in a[::-1][:-1]] + a


def mission_gable(b, f, u, line, *, t=.46, seed=1, ends=(False, False)):
    """Brick gable with its terra cotta on the facade f: the facade's own top edge has to follow the line (see set_top). u: middle of the gable."""
    L = np.asarray(line, float); half = L[-1, 0]; d1 = max(x for x, z in L if abs(z + 3.93) < .01); q = (.16, .47, .62, .77, d1)
    with f.on(u, 0) as p:
        coping(p, L, -.045, t, h=.17, cuts=[*q, *(-v for v in q)], seed=seed); p.poly([(x, t - .02, z) for x, z in [(half, -5.1), (-half, -5.1)] + [tuple(v) for v in lowered(L, .1)]], BR, lod=MID)
        for s, on in zip((-1, 1), ends):
            if on: x = s * half; q = [(x, .0, -5.75), (x, t - .02, -5.75), (x, t - .02, L[-1, 1] - .1), (x, .0, L[-1, 1] - .1)]; p.poly(q[::-1] if s < 0 else q, BR, lod=MID)
        p.plate([(-.57, -4.33), (.57, -4.33), (.57, -3.62), (-.57, -3.62)], .03, TC, lod=MID); medallion(p, 0, -4.09, y=-.03)
        for w, z0, z1 in ((.21, -4.62, -4.334), (.165, -5.04, -4.624), (.055, -5.27, -5.16)): p.plate([(-w, z0), (w, z0), (w, z1), (-w, z1)], .03, TC, lod=FINE)


def set_top(f, *parts):
    """Top edge of the facade f from pieces [(u of the middle, line)] or plain points."""
    P = []
    for u, line in parts: P += [(u + x, z) for x, z in (lowered(line, .09) if np.ndim(line) == 2 else [(0, line)])]
    f.gable(*[(float(np.clip(x, 0, f.L)), float(z)) for x, z in P])


# ---------------------------------------------------------------------------------------------- shop fronts
def west_front(w, z0, *, mat, door_mat, number, panes, fan_n=6, leaves=2, trans=0.0, base=.5, base_mat=None, side_lights=(1, 1), curved=True, dw=1.72):
    """One of the three western shops (1565, 1563, 1561): fanlight over the door, transoms left and right that follow its arch, large windows. z0: floor; the heads are level all along."""
    h = -9.37 - z0; m = w / 2; s = -10.27 - z0; hd = -10.76 - z0; r = .735; a = dw / 2; R = r + .27; e = .16
    lights = [(e, m - a - .17, base, hd - .06, side_lights[0], 1), (m + a + .17, w - e, base, hd - .06, side_lights[1], 1)]; fills = [(e - .06, m - a - .11, .02, base - .07, base_mat or mat, .012), (m + a + .11, w - e + .06, .02, base - .07, base_mat or mat, .012), (.02, w - .02, hd + .03, s - .07, mat, .03)]
    if trans: lights += [(m - a + .06, m - .05, hd - trans + .05, hd - .05), (m + .05, m + a - .06, hd - trans + .05, hd - .05)]
    shapes = []
    if curved:
        g = [(e, s + .05), (m - np.sqrt(R * R - .05 ** 2), s + .05)] + [(m - R * np.cos(t), s + R * np.sin(t)) for t in np.linspace(.12, np.arcsin(min(1, (h - .12 - s) / R)), 6)] + [(e, h - .12)]; x1 = m - R * np.cos(np.arcsin(min(1, (h - .12 - s) / R)))
        g = np.array(g); q = [(e + (x1 - e) * k / panes) for k in range(1, panes)]; zm = (s + .05 + h - .12) / 2; shapes = [(g, q, [zm]), (np.c_[w - g[:, 0], g[:, 1]][::-1], [w - v for v in q[::-1]], [zm])]
    leaf = Leaf("g", (), stile=.13, kick=.24, handle="pull") if leaves == 2 else Leaf("g", (), stile=.12, kick=.25, handle="lever")
    return Front(w, h, lights, doors=[(m - a, m + a, hd - trans - (.0 if trans else .03), leaves, leaf, None, .0)], fills=fills, fans=[(m, s, r, fan_n, number)], shapes=shapes, mat=mat, door_mat=door_mat, depth=.12)


def build():
    b = Building("village-row", "Emory Village, 1561-1583 North Decatur Road", osm=["way/51278051"], origin=(-146.53, -301.61), angle=198.37, floors=(T0, B0 - .15, WC - .2, W0)); b.services = "house"
    for x in (3.33, 28.13, 37.33): b.foot_ok(4, "shop windows over a low sill, as in the pictures of 2012 and 2024", x=x, y=.45, r=2.5)
    # ------------------------------------------------------------------------------------------ 1583, 1581, 1579: buff brick
    RA = [C1, (18.46, YA), side(18.46, 21.4), side(-3.10 + .05, 21.4), C2]; wa = b.walls(RA, [-5.62, -4.62, -5.75, -5.24, -4.5], mat=BR, name="1579-1583"); f, s, e = wa[0], wa[4], wa[3]; X = lambda x: x - C1[0]
    Lf, Ls, Le = mission(3.08, 1.28, .16, 2.08), mission(s.L / 2, 1.08, .15, 0), mission(2.45, 1.2, .16, 1.62)
    set_top(f, (X(3.09), Lf), (X(6.18), -5.62), (f.L, -5.62)); set_top(s, (s.L / 2, Ls)); ue = e.L - 2.45; e.gable((0, -5.24), (ue - 7.4, -5.24), (ue - 7.4, -4.89), (ue - 2.46, -4.89), *[(ue + x, z) for x, z in lowered(Le, .09)])
    mission_gable(b, f, X(3.09), Lf, seed=3, ends=(False, True)); mission_gable(b, s, s.L / 2, Ls, seed=4); mission_gable(b, e, ue, Le, seed=5, ends=(True, False)); [g.zone(-5.5, -3, BR, tint=106) for g in (f, s, e)]
    with e.on() as p:                                                                       # light coping of the east parapet, a step down further back
        for a, c, z in ((0, ue - 7.38, -5.24), (ue - 7.42, ue - 2.44, -4.89)): p.box(a, c, -.04, .40, z, z + .09, TC, lod=MID)
        p.quad((ue - 7.4, .36, -5.2), (ue - 7.4, 0, -5.2), (ue - 7.4, 0, -4.88), (ue - 7.4, .36, -4.88), BR, lod=FINE); p.quad((0, .36, -5.8), (0, 0, -5.8), (0, 0, -5.23), (0, .36, -5.23), BR, lod=MID)
    n1, n2 = (.10, .24), (.25, .07)
    for x, y in ((C1[0] + n1[0], C1[1] + n1[1]), (C2[0] + n2[0], C2[1] + n2[1]), (5.88, YA + .23), tuple(np.array(e.point(e.L - 4.62)) + (.2, -.05))):
        with b.at(x, y, -4.28) as p: urn(p)
    for x in (11.78, 18.08):                                                                # brick stubs with an urn that rise out of the tiles
        with b.at(x, YA, 0) as p: p.box(-.325, .325, 0, .42, -5.65, -4.56, BR, skip="TD", lod=MID); p.plate([(-.165, -5.24), (.165, -5.24), (.165, -4.57), (-.165, -4.57)], .03, TC, lod=FINE); p.box(-.43, .43, -.10, .52, -4.57, -4.41, TC, lod=MID)
        with b.at(x, YA + .22, -4.41) as p: urn(p, plinth=.13)
    # cornice with lion heads, corner strips, cartouches
    wa.band(-6.06, LION, TC, sides=[f, s, e], gaps=[(f, X(6.48), f.L), (e, 0, e.L - 5.0)], across=True); lion_cornice(f, -6.06, .10, X(6.44), first=.12); lion_cornice(s, -6.06, .08, s.L - .08); lion_cornice(e, -6.06, e.L - 4.95, e.L - .1)
    for g, us in ((f, ((.36, 0, .19), (X(5.9), X(6.18) - .16, X(6.18)))), (s, ((.33, 0, .17), (s.L - .33, s.L - .17, s.L))), (e, ((e.L - .36, e.L - .19, e.L), (e.L - 4.6, e.L - 4.9, e.L - 4.74)))):
        with g.on() as p:
            for u, a, c in us: shield(p, u, -5.18, -4.47, .30); p.plate([(a, -5.52), (c, -5.52), (c, -4.46), (a, -4.46)], .028, TC, lod=MID)
    # fields and bands under the cornice
    for g, a, c, z0, z1, zb in ((f, X(.56), X(5.42), -6.70, -6.05, -6.90), (s, .34, s.L - .34, -6.56, -6.05, -6.76)):
        with g.on() as p: p.box(a, c, -.022, 0, z0, z1, CRM, skip="B", lod=ALL); p.box(-.0 if g is f else 0, X(6.22) if g is f else g.L, -.05, 0, zb, z0, TC, skip="B", lod=MID)
    e.zone(-6.90, -6.70, TC); f_ops(f, s, X)
    # ------------------------------------------------------------------------------------------ dark row
    wc = b.walls([(18.47, YC), (42.42, YC), side(42.42 - K * YC, 21.4), side(18.47 - K * YC, 21.4)], [-6.03, -6.6, -6.45, -6.2], mat=RED, name="1577"); g = wc[0]; g.zone(-7.10, -5.9, "paint_charcoal"); U = lambda x: x - 18.47
    wc.band(-7.12, Profile().to(.03, 0).to(.03, .05).to(.05, .07).to(.05, .09).to(.02, .10).to(.02, .62).to(.24, .64).to(.24, .85).to(.29, .87).to(.29, 1.05).to(.33, 1.09).to(.33, 1.13).to(0, 1.16), "paint_charcoal", sides=[g], across=True)
    with g.on() as p:
        for u in np.arange(U(19.7), g.L - .1, .49): p.box(u - .06, u + .06, -.2, -.02, -6.70, -6.49, "paint_charcoal", skip="BT", lod=FINE)
        p.box(0, U(19.5), -.02, .0, -11.9, -7.12, "sign_dark", skip="B", lod=MID)
        for u in (U(18.62), U(19.22)): p.downpipe(-11.5, -7.05, x=u, mat=WHT, r=.045, head=False, shoe=True)
        p.box(-.45, U(19.95), -.62, -.34, -7.08, -6.06, "sign_dark", skip="", lod=MID)                                  # plain black projecting sign box
    shops_c(g, U)
    # ------------------------------------------------------------------------------------------ tan front
    wd = b.walls([(42.42, YD), (52.10, YD), side(52.10, 21.4), side(42.42, 21.4)], [-5.42, -6.2, -6.45, -6.6], mat="stucco_tan", name="1569-1573"); g = wd[0]; U = lambda x: x - 42.42
    b.extrude([(42.42, YD), (52.10, YD), (52.10, YD + .30), (42.42, YD + .30)], -6.3, -5.42, "stucco_tan", top=False, skip=(0,)); b.box(42.38, 52.14, YD - .045, YD + .345, -5.42, -5.14, "terracotta_red", collide=False)
    with g.on() as p:
        board(p, U(46.3), U(49.4), -7.28, -5.88, "paint_cream", .05, edge="sign_dark"); board(p, U(44.2), U(51.9), -8.93, -7.95, "sign_dark", .11)
        p.box(U(45.3), U(50.8), -.80, 0, -9.80, -9.56, BLK, skip="B", lod=ALL); [p.bar([(u, -.72, -9.56), (u, -.02, -8.98)], .02, .02, BLK, lod=FINE) for u in (U(45.5), U(50.6))]
    w = 6.3; H = 2.56; g.put(Front(w, H, [(.10, 1.45, .45, H - .1), (4.85, w - .10, .45, H - .1), (1.62, 2.30, .45, H - .1), (4.0, 4.68, .45, H - .1)], doors=[(2.42, 3.88, 2.25, 2, Leaf("g", (), stile=.09, kick=.16, handle="long"), None)], fills=[(.04, 2.34, .02, .37, "stucco_tan", .01), (3.96, w - .04, .02, .37, "stucco_tan", .01)], mat=BLK, depth=.22), U(47.45), WC - .02, use="lobby")
    # ------------------------------------------------------------------------------------------ 1565, 1563, 1561
    we = b.walls([(52.10, YE), (74.93, YE), (79.10, 17.3), (70.75, 19.4), (71.2, 21.0), side(52.10 - K * YE, 21.4)], [-7.36, -7.36, -7.6, -7.6, -7.6, -7.3], mat=RED, name="1561-1565"); g = we[0]; g.zone(-8.02, -7.2, BLK); U = lambda x: x - 52.10
    we.band(-7.98, Profile().to(.02, 0).to(.02, .04).to(.045, .06).to(.045, .09).to(.018, .10).to(.018, .36).to(.20, .38).to(.20, .50).to(.235, .54).to(.25, .60).to(.25, .63).to(0, .66), BLK, sides=[g], across=True); we.band(-7.45, P.coping(.05, .1), BLK, sides=[we[1]])
    with we[1].on() as p: u = we[1].L; p.poly([(u, 0, -7.7), (u, .3, -7.7), (u, .3, -7.36), (u, 0, -7.36)], RED, lod=MID)
    with g.on() as p:
        for u in np.arange(.55, g.L - .1, .66): p.slab([(-.018, -7.60), (-.17, -7.60), (-.17, -7.68), (-.10, -7.72), (-.09, -7.80), (-.018, -7.84)], u - .045, u + .045, BLK, lod=FINE)
    west_shops(g, U)
    # ------------------------------------------------------------------------------------------ rear: addition and low part
    wf = b.walls([side(17.6, 21.4), (48.75, 21.4), (48.75, 25.59), (26.39, 31.2)], -4.65, mat="brick_white", name="rear", shadow=True); b.walls([(48.75, 21.4), (54.1, 21.4), (54.1, 24.25), (48.75, 25.59)], -8.35, mat="brick_white", name="rear low"); b.poly([(48.75, 21.4, -8.5), (54.1, 21.4, -8.5), (54.1, 24.25, -8.5), (48.75, 25.59, -8.5)], "roof_membrane"); roofs(b); rear(wa, we, wf)
    forecourt(b)
    for t in ("Emory Village row: the fronts show the state of 2012 to 2024 mixed (no. 1583 and the dark row from 2012, the numbered shops from newer close-ups); sign boards are blank on purpose.",
              "Emory Village row: rear walls with their doors, the east wall and the tan front's opening behind the lit branches are guesses; the first and third bay of the dark row are only known in outline.",
              "Emory Village row: the raised walks fall evenly between the heights measured along the doors and along the walls; the granite wall beside the steps at no. 1573 is a guess.",
              "Emory Village row: the splayed corner is 3.56 m wide after map and lidar, the photograph suggests up to 3.9 m; strings of lights along the parapets are left out."): b.note(t)
    return b


def f_ops(f, s, X):
    """Shop fronts of 1583, 1581 and 1579 with piers, capital, urn piers and the pent roof of tiles."""
    # 1583, street side: transoms, two big panes, doorway set back at the right
    w, h = 4.80, 3.73; n = 13; f.put(Front(w, h, [(.13, .13 + n * .327, 2.88, 3.60, n, 1), (.13, 1.78, .46, 2.72), (1.86, 3.44, .46, 2.72)], doors=[(3.70, 4.72, 2.66, 1, Leaf("g", (), stile=.10, kick=.2, handle="pull"), None, .95)], fills=[(.06, 3.52, .02, .38, CRM, .012)], mat=CRM, door_mat="wood_door", depth=.22), X(.56) + w / 2, T0 - .02, use="lobby")
    with f.on(X(5.84), T0) as p: capital_at(p, .74, 3.40); p.box(-.40, .40, -.05, 0, 0, .13, TC, skip="B", lod=MID)
    # 1583, splayed corner: pair of brown doors, two rows of upright panes, narrow windows beside
    w, h = 2.86, 3.62; m = w / 2; s.put(Front(w, h, [(m - 1.36, m + 1.36, 2.86, 3.58 - .06, 8, 1), (m - .72, m + .72, 2.24, 2.62, 4, 1), (.10, .47, .5, 2.62), (w - .47, w - .10, .5, 2.62)], doors=[(m - .77, m + .77, 2.13, 2, Leaf("g", (), stile=.115, kick=.24, handle="pull"), "1583")], fills=[(.05, .52, .02, .42, CRM, .012), (w - .52, w - .05, .02, .42, CRM, .012)], mat=CRM, door_mat="wood_door", depth=.20), s.L / 2, T0 - .02, use="lobby")
    # 1581: blue-grey timber (purple-brown until about 2015), white board, three groups of upright panes
    w, h = 5.23, 4.66; z = lambda q: q + 10.70; f.put(Front(w, h, [(.27, 1.21, z(-7.79), z(-7.05), 3, 1), (1.39, 2.93, z(-7.79), z(-7.05), 5, 1), (3.11, 4.92, z(-7.79), z(-7.05), 6, 1), (.27, 1.21, .47, z(-7.97)), (3.11, 4.92, .47, z(-7.97)), (1.50, 2.82, z(-8.47), z(-7.97))], doors=[(1.48, 2.84, 2.10, 2, Leaf("gp", (.80,), stile=.10, kick=.14, handle="pull"), "1581")], fills=[(.16, 1.31, .02, .33, BR, .02), (3.01, 5.06, .02, .33, BR, .02), (.12, 1.34, .34, .40, SLT, .05), (2.98, 5.10, .34, .40, SLT, .05), (.10, 5.13, z(-6.75), z(-6.20), WHT, .05), (.02, 5.21, z(-7.02), z(-6.80), SLT, .06)], mat=SLT, depth=.16), X(6.22) + w / 2, -10.70, use="lobby")
    # 1579: brown timber, white fascia with a plain dark board, black metal door unit with narrow side lights
    unit = Front(1.44, 2.14, [(.05, .20, .10, 2.09), (1.24, 1.39, .10, 2.09), (.27, 1.17, 1.93, 2.09)], doors=[(.23, 1.21, 1.90, 1, Leaf("g", (), stile=.085, kick=.16, handle="pull"), "1579")], mat=BLK, depth=.12, bead=.012)
    w, h = 5.65, 4.66; f.put(Front(w, h, [(.13, 1.84, z(-7.86), z(-7.06), 5, 1), (2.05, 3.60, z(-7.86), z(-7.06), 4, 1), (3.81, w - .13, z(-7.86), z(-7.06), 5, 1), (.13, 1.84, .42, z(-8.03)), (3.81, w - .13, .42, z(-8.03)), (2.12, 3.53, z(-8.50), z(-8.02), 4, 1)], subs=[(2.105, .01, unit)], fills=[(.04, 1.95, .02, .34, BR, .02), (3.70, w - .04, .02, .34, BR, .02), (.01, w - .01, z(-6.93), z(-6.06), WHT, .012), (.55, 5.0, z(-6.88), z(-6.22), "wood_door", .07), (.0, w, z(-7.03), z(-6.93), WOD, .05), *((q, q + .13, .36, z(-7.0), WOD, .03) for q in (1.88, 3.64))], mat=WOD, depth=.16), X(12.10) + w / 2, -10.70, use="lobby")


def capital_at(p, w, z):
    with p.at(0, 0, z) as q: capital(q, w)


def shops_c(g, U):
    """Four bays of the dark row: awning, the restaurant with goose-neck lamps, its deep doorway, another bay of the restaurant."""
    F = "paint_charcoal"; h = 4.38; L = Leaf("g", (), stile=.08, kick=.12, handle="long")
    w = 5.98; g.put(Front(w, h, [(.10 + k * 1.02, 1.06 + k * 1.02, .32, 2.55) for k in range(2)] + [(3.72 + k * 1.09, 4.75 + k * 1.09, .32, 2.55) for k in range(2)] + [(.10 + k * 1.45, 1.47 + k * 1.45, 2.66, 3.30) for k in range(4)], doors=[(2.16, 3.68, 2.5, 2, L, None)], fills=[(.06, w - .06, 3.44, h - .02, F, .03)], mat=BLK, depth=.13), U(23.83), -11.52, use="lobby")
    z = lambda q: q + 11.74; w = 4.34; rest = lambda w, n: [(.10 + k * (w - .14) / n, .10 + (k + 1) * (w - .14) / n - .06, a, c) for k in range(n) for a, c in ((z(-8.75), z(-8.07)), (.50, z(-9.44)))]
    for x, w, n in ((30.22, 4.34, 3), (39.335, 4.23, 3)):
        g.put(Front(w, h + .22, rest(w, n), fills=[(.02, w - .02, z(-9.40), z(-8.80), "sign_dark", .02), (.05, w - .05, .02, .42, F, .02), (.02, w - .02, z(-7.98), z(-7.16), "metal_panel_dark" if n < 0 else "sign_dark", .035)], mat=BLK, depth=.13), U(x), -11.74, use="lobby")
        with g.on(U(x), 0) as p:
            for k in range(int(w / .15) + 1): u = -w / 2 + .04 + k * (w - .08) / int(w / .15); p.box(u - .008, u + .008, .13 - .034, .13 - .018, -9.39, -8.81, BLK, skip="BTD", lod=FINE)
            for u in ((-1.62, -.54, .54, 1.62) if x < 32 else (-1.2, 1.2)): gooseneck(p, u, -7.33, light=x < 32 and abs(u) < 1)
    w = 2.49; g.put(Front(w, h + .22, doors=[(.22, w - .22, 2.45, 2, Leaf("g", (), stile=.09, kick=.18, handle="long"), "1577", 1.1)], lights=[(.27, w - .27, 2.62, 3.60, 3, 1)], fills=[(.02, w - .02, z(-7.98), z(-7.16), "sign_dark", .035)], mat=BLK, depth=.13), U(34.835), -11.80 + .02, use="lobby")
    with g.on(U(23.83), -8.10) as p: p.awning(5.8, 1.95, 1.35, BLK, valance=.30)
    for u0, u1 in ((19.51, 20.84), (26.82, 28.05), (32.39, 33.59), (36.08, 37.22), (41.45, 42.42)): g.pier(U(u0), min(U(u1), g.L), -12.3, -7.12, .07, mat=RED, top=False, collide=False)


def west_shops(g, U):
    z1 = -9.37
    A = west_front(5.64, -12.82, mat=WHT, door_mat=WHT, number=None, panes=4, base=.52, side_lights=(1, 2)); g.put(A, U(56.41), -12.82, use="lobby")
    B = west_front(5.89, -13.27, mat=BLK, door_mat=NVY, number="1563", panes=4, base=.30, leaves=1, trans=.42, dw=1.12, curved=False); g.put(B, U(63.445), -13.27, use="lobby")
    D = west_front(5.33, -13.52, mat=BLK, door_mat=WHT, number="1561", panes=4, base=.42, trans=.60, dw=1.78); g.put(D, U(70.485), -13.52, use="lobby")
    with g.on() as p:
        p.letters("1565", .10, "sign_dark", x=U(56.41), z=-10.70, y=.085, font="DejaVu Sans")
        for x, w in ((56.41, 5.64), (63.445, 5.89), (70.485, 5.33)): p.box(U(x) - w / 2, U(x) + w / 2, -.03, 0, -9.35, -8.04, BLK, skip="B", lod=ALL); p.box(U(x) - w / 2, U(x) + w / 2, -.075, -.03, -8.62 + .5, -8.04, BLK, skip="B", lod=FINE)
        board(p, U(62.0), U(65.1), -9.12, -8.42, WHT, .065, edge=BLK)
    for a, c in ((52.10, 53.59), (59.23, 60.50), (66.39, 67.82), (73.15, 74.93)): g.pier(U(a), min(U(c), g.L), -14.9, -8.05, .08, mat=RED, top=False, collide=False)


def roofs(b):
    """Pent roof of tiles over 1581 and 1579, white membranes falling to the rear, party walls, units."""
    b.roof([(6.24, YA - .22), (18.60, YA - .22), (18.60, YA + .64), (6.24, YA + .64)], z=-5.87, pitch=66.7, gables=[1, 3], mat=TILE, name="pent")
    for x0, x1, m, br in ((6.22, 11.80, SLT, 11.52), (11.80, 18.62, WHT, 12.02), (0, 0, WHT, 17.98)):             # eave boards, soffits, brackets
        if x1: b.box(x0, x1, YA - .20, YA - .15, -6.07, -5.86, m, lod=ALL, collide=False); b.box(x0, x1, YA - .23, YA - .20, -5.95, -5.87, m, skip="B", lod=FINE); b.box(x0, x1, YA - .15, YA + .02, -6.03, -5.98, m, skip="FB", lod=MID)
        with b.at(br, YA, -6.03) as p: p.box(-.085, .085, -.19, 0, -.12, 0, m, skip="BT", lod=MID); p.slab([(-.0, -.12), (-.155, -.12), (-.12, -.22), (-.07, -.30), (-.045, -.42), (-.045, -.84), (-.075, -.90), (-.0, -.92)], -.06, .06, m, lod=MID)
    for x in (7.0, 8.5, 10.0, 11.2, 12.75, 14.1, 15.5, 16.9):                                                    # small black spot lamps under the eave
        with b.at(x, YA - .07, -6.05, tilt=(28, 0)) as p: p.pipe([(0, 0, .04), (0, 0, -.09)], .012, BLK, n=(5, 0, 0), lod=FINE); p.revolve(Profile(.045, -.25).to(.055, -.20).to(.045, -.10).to(.0, -.085), BLK, n=(7, 0, 0), lod=FINE)
    pl = lambda R, z: b.poly([(x, y, z(y)) for x, y in R], "roof_membrane")
    pl([(.4, .6), (18.4, .42), side(18.3, 21.3), side(-2.9, 21.3), (-2.0, 3.0)], lambda y: -4.95 - .05 * y)
    pl([(18.6, YC + .1), (42.42, YC + .1), side(42.42, 21.4), side(18.6, 21.4)], lambda y: -6.06 - .02 * y); pl([(42.42, YC + .1), (52.1, YC + .1), side(52.0, 21.4), side(42.42, 21.4)], lambda y: -6.06 - .02 * y); pl([(52.3, YE), (74.8, YE), (78.9, 17.2), (70.6, 19.3), (71.0, 20.9), side(52.1, 21.3)], lambda y: -7.42 - .022 * y)
    b.poly([(*q, -4.85) for q in (side(17.7, 21.4), (48.74, 21.4), (48.74, 25.58), (26.4, 31.18))], "roof_membrane")
    for x0, z, y in ((6.05, -4.82, .5), (18.30, -4.62, .5), (52.02, -6.0, YD + .29)): b.extrude([side(x0, y), side(x0 + .3, y), side(x0 + .3, 21.39), side(x0, 21.39)], z - 1.6, z, BR if x0 < 20 else RED, lod=MID)
    b.poly([(18.47, YC + .5, -6.25), (18.47, YC, -6.25), (18.47, YC, -6.0), (18.47, YC + .5, -6.0)], RED, lod=FINE)      # party wall beside the cornice of the dark row
    y = YA + .21; b.quad((6.24, y, -5.0), (18.60, y, -5.0), (18.60, y, -4.835), (6.24, y, -4.835), TILE, tint=60, lod=FINE); b.quad((18.60, y, -5.0), (6.24, y, -5.0), (6.24, y, -4.835), (18.60, y, -4.835), TILE, tint=60, lod=FINE); b.quad((6.24, YA - .19, -5.88), (18.60, YA - .19, -5.88), (18.60, YA - .285, -5.88), (6.24, YA - .285, -5.88), TILE, tint=60, lod=FINE)      # mortar under the ridge tiles, underside of the tiles at the eave
    for x, y, w, d, h in ((3.5, 15.5, 1.6, 1.1, .8), (16.5, 14.5, 1.2, 1.0, .8), (19.5, 15.5, 1.2, 1.0, .9), (24.5, 6.5, 1.7, 1.2, .9), (30.8, 6.5, 1.7, 1.2, .9), (32.5, 10.3, 1.3, 1.3, .8), (42.5, 10.3, 1.7, 1.2, .9), (26.5, 15, 1.4, 1.1, .8), (44, 15, 1.4, 1.1, .8), (49.3, 14.5, 1.4, 1.1, .8)):
        with b.at(x, y, (-4.95 - .05 * y if x < 18.4 else -6.06 - .02 * y)) as p: p.equipment(w, d, h)


def rear(wa, we, wf):
    """Service side (guessed): one steel door with a lamp per shop, small high windows."""
    D = Door(1.02, 2.15, leaves=1, leaf=Leaf("p", (), handle="lever"), mat="paint_grey", kind="service", depth=.12, reader=False); W = Window(1.1, .7, Fixed(2, 1), mat="paint_grey", depth=.1, use="lobby")
    g = wa[2]
    for u, z in ((g.L - 3.0, -10.55), (g.L - 9.5, -10.72), (g.L - 15.5, -10.80)): g.put(D, u, z)
    for u in (g.L - 5.6, g.L - 12.2): g.put(W, u, -8.4)
    g = wf.near(40, 28)
    for u in (g.L * .2, g.L * .52, g.L * .82): x, y = g.point(u); g.put(D, u, round(float(wf.b.ground(x, y + .5)) if hasattr(wf, "b") else -11.8, 2) + .03)
    g = we.near(76, 18)
    if g.L > 5: g.put(D, g.L / 2, -13.95)


# ---------------------------------------------------------------------------------------------- raised walks
def forecourt(b):
    """Terrace of 1579 to 1583, middle and western walk with granite walls, black railings, steps and tree beds (plan and levels from the lidar)."""
    def walk(ring, z, low, **k): platform(b, ring, z[0], xs=z[1], ys=z[2], **k); pave(b, ring, low)
    def fall(I, O, y0, y1): i, o = np.array(I).T, np.array(O).T; return lambda x, y: (lambda w: np.interp(x, *i) * w + np.interp(x, *o) * (1 - w))(np.clip((np.asarray(y) - y0) / (y1 - y0), 0, 1)), sorted({*i[0], *o[0]}), (y0, y1)      # heights along the doors (level from y1 to the wall) and along the outer edge, an even fall between them
    walk([(3.3, -3.95), (8, -3.2), (18.5, -2.9), (18.5, YA), (3.3, YA)], fall([(3.3, -10.672), (18.5, -10.69)], [(3.3, -10.76), (8, -10.75), (18.5, -10.76)], -3.2, -.4), -11.1, edge=[1]); pave(b, [(18.5, -2.98), (20.15, -2.98), (20.15, YA), (18.5, YA)], -11.9)      # terrace; east of it the ground itself is level with the walk
    def wl(path, top, **k):
        with b.lod(MID): b.garden_wall(path, top, GRA, thick=.34, coping=.09, coping_mat="granite", over=.03, **k)
    A = [(3.3, -4.08), (8.0, -3.35), (13.2, -3.16), (20.45, -2.98)]; wl(A, -10.70); railing(b, [(*q, -10.70) for q in A])
    with b.at(18.5, -1.40, -10.735, rot=90) as p: p.steps(3.06, 5, rise=.151, run=.34, mat="step_concrete", landing=0, below=.3); p.handrail([(1.46, 0, 0), (1.46, -1.7, -.755)], h=.92, mat=BLK, end=.28)      # their street end runs into the granite wall
    # tapering planter box at its east end (crape myrtle in the picture of 2012)
    q = [(-.2, -4.15), (.15, -5.72), (3.35, -4.35), (3.35, -3.98)]; g = Polygon(q); inner = lambda d: (lambda r: r if Polygon(r).exterior.is_ccw else r[::-1])(np.array(g.buffer(-d, join_style=2, mitre_limit=2.5).exterior.coords)[:-1]); wl(inner(.17).tolist(), -10.45, base=-11.6, closed=True); b.poly([(*v, -10.62) for v in inner(.33)], "mulch_pine", lod=MID)
    # middle walk with the lane that leads up to it
    I = [(42.3, -11.80), (36.0, -11.79), (33.6, -11.785), (28.5, -11.75), (24.9, -11.535), (22.5, -11.53), (20.1, -11.50)]; Y = -1.3      # level along the doors
    walk([(11.0, -4.5), (20.0, -4.42), (28.4, -4.30), (28.4, -2.95), (36.0, -2.95), (36.0, -2.6), (38.9, -2.6), (38.9, -3.95), (42.3, -3.95), (42.3, YC), (19.85, YC), (19.85, -2.9), (13.0, -3.25), (11.0, -3.3)], fall([(11, -11.43), (13, -11.50)] + I[::-1], [(11, -11.46), (20, -11.57), (28.4, -11.80), (36, -11.87), (42.3, -11.86)], -4.4, Y), -12.2, edge=[0, 4, 5]); pave(b, [(42.3, -3.98), (43.25, -3.98), (43.25, YC), (42.3, YC)], -12.8)
    wl([(19.7, -4.60), (22.5, -4.56), (25.3, -4.50), (28.3, -4.45)], [-11.52, -11.42, -11.32, -11.32]); bed(b, 28.45, 31.2, -4.55, -2.95, -11.34, -11.42); wl([(31.2, -3.12), (36.0, -3.12)], -11.80); bed(b, 36.0, 38.9, -4.15, -2.6, -11.40, -11.48); wl([(38.95, -4.10), (43.40, -4.10)], -11.78)      # beside the steps too, as the stepped copings in the picture of 2012 suggest
    railing(b, [(31.3, -3.12, -11.80), (35.95, -3.12, -11.80)]); railing(b, [(39.0, -4.10, -11.78), (43.3, -4.10, -11.78)])
    with b.at(42.3, -1.95, -11.845, rot=90) as p: p.steps(4.0, 4, rise=.129, run=.32, mat="step_concrete", landing=0, below=.3); p.handrail([(1.85, 0, 0), (1.85, -1.28, -.516)], h=.92, mat=BLK, end=.28)
    # western walk
    I = [(71.5, -13.535), (69.5, -13.535), (64.5, -13.285), (62.4, -13.285), (57.4, -12.835), (55.4, -12.835), (52.1, -12.62), (48.5, -12.395), (46.4, -12.395), (43.25, -12.36)]
    platform(b, [(71.5, Y), (73.51, Y), (74.4, -.55), (74.85, YE), (71.5, YE)], [-13.535, -13.68, -13.72, -13.64, -13.535])
    pave(b, [(43.25, Y), (73.51, Y), (74.4, -.55), (74.85, YE), (52.1, YE), (52.1, YD), (43.25, YD)], -14.1)
    z = fall(I[::-1], [(43.25, -12.42), (50, -12.57), (58.8, -13.03), (69, -13.68), (70.9, -13.76)], -3.7, Y); walk([(43.25, -3.62), (50, -3.68), (58.8, -3.72), (58.8, -2.0), (69.0, -2.05), (69.0, -4.2), (70.9, -4.2), (70.9, -3.5), (70.9, Y), (71.5, Y), (71.5, YE), (52.1, YE), (52.1, YD), (43.25, YD)], z, -14.1, edge=[0, 1, 2, 3, 4, 5, 6]); q = (70.9, -3.5); e = float(z[0](*q)); walk([q, (73.51, Y), (71.5, Y)], ([e, -13.68, -13.535], (), ()), -14.1); walk([q, (71.5, Y), (70.9, Y)], ([e, -13.535, -13.535], (), ()), -14.1)
    W = [(43.3, -3.78), (50, -3.84), (58.7, -3.88)]; wl(W, [-12.36, -12.52, -12.93]); railing(b, [(x, y, z) for (x, y), z in zip(W, (-12.36, -12.52, -12.93))]); bed(b, 58.8, 61.7, -4.25, -2.0, -12.72, -12.80)
    V = [(61.75, -2.18), (66, -2.2), (69.0, -2.22)]; wl(V, [-13.12, -13.36, -13.58]); railing(b, [(x, y, z) for (x, y), z in zip(V, (-13.12, -13.36, -13.58))])
    walk([(61.7, -4.2), (69.0, -4.2), (69.0, -2.2), (61.7, -2.2)], fall([(61.7, -13.88), (69, -13.70)], [(61.7, -13.90), (69, -13.72)], -4.2, -2.2), -14.3, edge=[0]); wl([(62.6, -4.35), (66.5, -4.35), (71.0, -4.35)], [-13.80, -13.62, -13.60])
    d = np.array((74.4 - 70.9, -.55 + 3.5)); L = np.linalg.norm(d); m = ((74.4 + 70.9) / 2, (-.55 - 3.5) / 2)
    n = np.array((d[1], -d[0])) / L * 1.42; pave(b, [(70.9, -3.5), tuple(np.array((70.9, -3.5)) + n), tuple(np.array((74.4, -.55)) + n), (74.4, -.55)], -14.9)
    for x, y, z in ((24.6, -3.37, -11.67), (41.65, -2.9, -11.85), (53.5, -2.8, -12.77), (72.5, -4.28, -14.50)):          # lanterns (aerial of 2025, the first three also in the picture of 2012)
        with b.at(x, y, z) as q: lantern(q)
    with b.at(m[0], m[1], -13.72, rot=float(np.degrees(np.arctan2(d[1], d[0])))) as p: p.steps(L, 5, rise=.152, run=.34, mat="step_concrete", landing=0, below=.4); [p.handrail([(u, 0, 0), (u, -1.7, -.76)], h=.9, r=.021, mat="aluminium", end=.3) for u in (-.75, .75)]


def bed(b, x0, x1, y0, y1, z, soil):
    """Tree bed with a granite kerb wall; the tree itself comes from the vegetation."""
    t = .3
    with b.lod(MID): b.garden_wall([(x0 + t / 2, y0 + t / 2), (x1 - t / 2, y0 + t / 2), (x1 - t / 2, y1 - t / 2), (x0 + t / 2, y1 - t / 2)], z, GRA, thick=t, coping=.09, coping_mat="granite", over=.03, base=z - 1.9, closed=True)
    s = soil - .05; b.poly([(x0 + t, y0 + t, s), (x1 - t, y0 + t, s), (x1 - t, y1 - t, s), (x0 + t, y1 - t, s)], "mulch_pine", lod=MID)      # the ground itself fills the bed up to `soil`


if __name__ == "__main__": build().save(budget=(40000, 5000, 900), check="--check" in sys.argv)
