"""Parts of the Woodruff Memorial Research Building (centre_woodruff_memorial.py): frames, entrance with its broken pediment, hanging lattice, glass drum, roof plant."""
from kit import *
import numpy as np

O, _A = np.array([213.334, 239.1915]), np.radians(102.06); _R = np.array([[np.cos(_A), np.sin(_A)], [-np.sin(_A), np.cos(_A)]])
C = lambda x, y: tuple(map(float, _R @ (np.array([x, y], float) - O)))                                     # campus metres -> frame of the script
V = lambda u, v: C(115 + .5878 * u + .8090 * v, 256 - .8090 * u + .5878 * v)                               # West Wing: u along the lattice to the south-east, v into the building
S = lambda t, d=0.0: (-.5092 * t - .8607 * d, .8607 * t - .5092 * d)                                       # south-east side: t from its corner with the front, d out of the wall
_c, _s = np.cos(np.radians(.95)), np.sin(np.radians(.95)); N = lambda x, y: C(150 + x * _c - y * _s, 254 + x * _s + y * _c)      # north wing: x east, y north
RV, RN = -156.06, -101.11                                               # directions of u and x of these frames
ST, LS, SL, TN, FR, GR, WH = "stucco_weathered", "stucco_sand", "cast_stone", "cast_stone_tan", "metal_khaki", "roof_gravel", "paint_white"; LT = 84          # tones of nelson_000: base (LS, tint LT) warmer than the stucco, entrance lighter, sills and belts (TN) tan


def cut(p, q, r, s):
    """Where the lines p-q and r-s meet."""
    p, q, r, s = (np.array(k, float) for k in (p, q, r, s)); t = np.linalg.solve(np.c_[q - p, r - s], r - p); return tuple(map(float, p + t[0] * (q - p)))


def shifted(path, d, closed=False):
    """Plan path moved d metres to its left (into the building), corners mitred."""
    q = np.array(path, float); n = len(q); e = np.roll(q, -1, 0) - q; e /= np.linalg.norm(e, axis=1)[:, None]; m = np.c_[-e[:, 1], e[:, 0]]; out = []
    for i in range(n):
        a, c = m[i - 1], m[i]
        if not closed and i == 0: a = c
        if not closed and i == n - 1: c = a
        k = a + c; out.append(q[i] + d * k * 2 / max(k @ k, .5))
    return np.array(out)


def parapet(b, path, top, roof, t=.3, mat=ST, closed=False, coping=None, lod=MID):
    """Top and inner face of a parapet whose outer face is the wall under `path`."""
    q = np.array(path, float); i = shifted(q, t, closed); n = len(q)
    for a in range(n if closed else n - 1):
        c = (a + 1) % n; b.quad((*q[a], top), (*q[c], top), (*i[c], top), (*i[a], top), coping or mat, lod=lod); b.quad((*i[c], roof), (*i[a], roof), (*i[a], top), (*i[c], top), mat, lod=lod, tint=116)
    if coping: b.sweep(q, Profile(0, -.10).to(.03, -.10).to(.03, .025).to(-.02, .025), coping, z=top, closed=closed, lod=FINE, caps=False); b.sweep(q, Profile(0, -.10).to(0, .0), coping, z=top, closed=closed, lod=(1,), caps=False)


def white_edge(b, ring, z, w=.32):
    """The white coping of a closed parapet at the middle distance: from the air these lines draw the plan of the house."""
    q = np.array(ring, float); i = shifted(q, w, True)
    for a in range(len(q)): c = (a + 1) % len(q); b.quad((*q[a], z), (*q[c], z), (*i[c], z), (*i[a], z), "paint_white", lod=(1,))


def ledge(b, outer, inner, z, mat, lod=MID, tint=None):
    for (p, q), (r, s) in zip(zip(outer[:-1], outer[1:]), zip(inner[:-1], inner[1:])): b.quad((*p, z), (*q, z), (*s, z), (*r, z), mat, lod=lod, tint=tint)


def smooth(pts, step):
    """Catmull-Rom curve through plan points, resampled at about `step` metres."""
    p = np.array(pts, float); p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); t = np.linspace(0, 1, 24, endpoint=False)[:, None]; out = []
    for a, c, d, e in zip(p[:-3], p[1:-2], p[2:-1], p[3:]): out.append(.5 * (2 * c + (d - a) * t + (2 * a - 5 * c + 4 * d - e) * t ** 2 + (3 * c - a - 3 * d + e) * t ** 3))
    q = np.vstack(out + [p[-2:-1]]); s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; k = np.linspace(0, s[-1], int(round(s[-1] / step)) + 1); return np.c_[np.interp(k, s, q[:, 0]), np.interp(k, s, q[:, 1])]


# ---------------------------------------------------------------- entrance on Woodruff Circle
# White relief over the door (1952): a physician at his table, a family, a half round behind them. Outlines traced from h_549g4f4r9d, pulled flat; pixels of 1/700 m, from
# (-.7, 11.0) to the right and down. Each piece: (tint, thickness, points).
RELIEF = ((86, .030, [(155, 765), (265, 782), (285, 812), (400, 840), (500, 845), (665, 835), (680, 800), (790, 805), (805, 790), (805, 755), (812, 735), (800, 690), (800, 610), (835, 575), (840, 535), (815, 490), (800, 460), (785, 395), (775, 320), (745, 270), (718, 255), (718, 205), (690, 178), (645, 180), (630, 230), (603, 235), (603, 165), (575, 150), (540, 155), (530, 190), (500, 180), (440, 175), (370, 195), (300, 245), (255, 325), (190, 330), (160, 360), (170, 395), (190, 415), (205, 450), (170, 500), (152, 560), (152, 620), (165, 640), (165, 715), (155, 722)]),
          (112, .055, [(155, 765), (480, 768), (482, 722), (155, 722)]), (98, .050, [(168, 712), (465, 712), (465, 622), (165, 620)]), (108, .045, [(240, 385), (490, 386), (490, 336), (190, 331), (160, 362), (180, 405), (215, 410)]),
          (126, .070, [(155, 618), (240, 616), (435, 616), (410, 594), (290, 574), (292, 480), (262, 446), (205, 455), (168, 505), (152, 560)]), (138, .092, [(272, 440), (290, 480), (330, 498), (366, 478), (372, 445), (350, 415), (315, 408), (285, 420)]),
          (128, .072, [(490, 715), (522, 722), (526, 575), (556, 505), (575, 600), (590, 712), (630, 712), (616, 540), (612, 375), (604, 262), (560, 240), (520, 250), (482, 275), (492, 335), (470, 400), (400, 450), (420, 466), (480, 440), (515, 400), (480, 500), (486, 600)]), (140, .095, [(531, 190), (540, 218), (568, 232), (594, 218), (604, 190), (600, 160), (568, 149), (538, 158)]),
          (110, .055, [(640, 705), (662, 640), (700, 560), (712, 425), (735, 352), (770, 440), (800, 460), (786, 392), (762, 300), (722, 262), (655, 258), (612, 285), (616, 540)]), (132, .085, [(633, 235), (660, 258), (700, 256), (718, 235), (714, 200), (690, 178), (650, 180)]),
          (130, .085, [(668, 742), (805, 742), (796, 660), (800, 612), (838, 560), (836, 530), (812, 490), (772, 480), (706, 492), (708, 575), (668, 640)]), (142, .105, [(706, 440), (716, 470), (745, 478), (768, 462), (772, 432), (750, 412), (720, 416)]))


def entrance(b, f, u0):
    """Door in a frame of green marble between two pilasters, entablature with RESEARCH, broken segmental pediment with an egg-shaped finial. p: x from the axis, y as in the
    frame of the building (stucco -.26, limestone -.38), z height; all measured in h_549g4f4r9d and nelson_000."""
    MB = "paver_sage"; n = f.recess(Void(2.84, 4.20, depth=.38, passage=False), u0, 7.05, mat=MB); n.zone(5.0, 11.4, MB, tint=168); m = n.L / 2; AL = "paint_white"          # with tint 2: dull anodised aluminium, light grey in the photographs
    n.put(Door(1.91, 2.46, leaves=2, leaf=Leaf("gg", (.66,), stile=.125, kick=.23, handle="pull"), mat=AL, depth=.085, frame=.05, use="lobby", reader=False), m, 7.05, tint=2); n.put(Panel(1.91, 1.57, "granite_black", .085), m, 9.53)
    with b.at(17.318, 0, 0, tint=205) as p:
        p.box(-.955, .955, .0, .09, 9.47, 9.54, AL, skip="B", lod=FINE, tint=2); p.box(-.955, .955, .03, .09, 11.03, 11.10, AL, skip="BT", lod=FINE, tint=2)
        for s in (-1, 1): a, c = sorted((s * .955, s * .90)); p.box(a, c, .03, .09, 9.54, 11.03, AL, skip="BTD", lod=FINE, tint=2)
        with p.at(0, .088) as q:                              # relief on the black panel
            for k, (t, d, pts) in enumerate(RELIEF): z = [(x / 700 - .7, 11.0 - y / 700) for x, y in pts]; q.plate(z if sum(a * d1 - c * b1 for (a, b1), (c, d1) in zip(z, z[1:] + z[:1])) > 0 else z[::-1], d, "stucco_ivory", tint=t, lod=(0, 1) if k == 0 else (0,), bevel=0)
        for s in (-1, 1):
            X = lambda a, c: (min(s * a, s * c), max(s * a, s * c))
            p.box(*X(1.42, 2.22), -.475, -.37, 6.3, 11.25, LS, skip="BD", bevel=0, lod=FINE, tint=LT); p.box(*X(1.41, 2.174), -.82, -.37, 6.3, 7.04, SL, skip="BD", lod=MID); p.box(*X(1.497, 2.087), -.735, -.37, 7.30, 11.2, SL, skip="BDT")
            a, c = X(1.497, 2.087); U = [(a, -.36), (a, -.735), (c, -.735), (c, -.36)]
            p.sweep(U, Profile(0, 0).to(.079, 0).to(.079, .17).to(.062, .185).to(.075, .235).to(.062, .285).to(.03, .30).to(.02, .34).to(0, .37), SL, z=7.03, lod=MID)
            p.sweep(U, Profile(0, 0).to(.022, .02).to(.03, .06).to(.022, .10).to(0, .12), SL, z=10.97, lod=FINE); p.sweep(U, Profile(0, 0).to(.02, .02).to(.03, .10).to(.05, .13).to(.065, .19).to(.083, .20).to(.083, .31).to(0, .31), SL, z=11.17, lod=MID)
            p.box(a, c, -.737, -.25, 11.48, 12.15, SL, skip="BT", bevel=0, lod=MID)
        p.box(-1.50, 1.50, -.62, -.0, 11.235, 12.15, SL, skip="BT", bevel=0, lod=MID); p.box(-2.087, 2.087, -.72, -.25, 11.25, 12.3, SL, skip="BT", bevel=0, lod=FAR); p.box(-2.087, 2.087, -.6, -.25, 7.05, 11.25, SL, skip="BT", bevel=0, lod=FAR); p.quad((-1.0, -.62, 7.05), (1.0, -.62, 7.05), (1.0, -.62, 11.1), (-1.0, -.62, 11.1), "glass_dark", lod=FAR)
        L = [(-2.087, -.25), (-2.087, -.737), (-1.497, -.737), (-1.497, -.62), (1.497, -.62), (1.497, -.737), (2.087, -.737), (2.087, -.25)]
        p.sweep(L, Profile(0, 0).to(.03, .02).to(.035, .10).to(.02, .13).to(0, .13), SL, z=11.62, lod=FINE)
        p.sweep(L, Profile(0, 0).to(.045, .01).to(.06, .055).to(.20, .06).to(.205, .145).to(.23, .16).to(.245, .23).to(.28, .30).to(.28, .34).to(-.4, .36), SL, z=12.14, lod=MID)
        with p.at(0, -.62) as q:
            with q.at(tint=128) as l:
                for i, ch in enumerate("RESEARCH"): l.letters(ch, .17, "roof_shingle_brown", x=-1.115 + .3105 * i, z=11.91)
        # pediment: two pieces of a flat arc with a gap for the finial; the upper members reach further in than the lower ones. Profiles: (along the radius from r, out of the wall)
        R = 3.767; arc = lambda r, a0, a1, n: [(r * np.cos(k), 9.838 + r * np.sin(k)) for k in np.radians(np.linspace(a0, a1, n))]; lim = lambda x: float(np.degrees(np.arccos(x / R)))
        members = ((R - .80, .95, Profile(0, 0).to(0, .30).to(.09, .33).to(.18, .42).to(.20, .46).to(.30, .47).to(.30, 0)), (R - .52, .80, Profile(0, 0).to(0, .70).to(.15, .71).to(.17, .74).to(.24, .75).to(.24, 0)), (R - .29, .69, Profile(0, 0).to(0, .755).to(.08, .80).to(.16, .85).to(.24, .866).to(.29, .866).to(.29, 0)))
        with p.at(0, -.26) as q:
            for r0, x, g in members:
                for a0, a1 in ((47.85, lim(x)), (180 - lim(x), 132.15)): q.surround(arc(r0, a0, a1, 8), g, SL, lod=FINE); q.surround(arc(r0, a0, a1, 3), g, SL, lod=COARSE)
            k = [(.42, 12.80), (.62, 12.785), (.80, 12.86), (.92, 13.0)]; under = [(x, z) for x, z in arc(R - .78, 47.85, 78, 7) if x > 1.0]
            for s in (-1, 1): z = [(.0, 12.47), (2.36, 12.47)] + under + k[::-1] + [(.0, 12.80)]; q.plate([(s * x, zz) for x, zz in (z if s > 0 else z[::-1])], .29, SL, lod=MID)
            q.plate([(-.50, 12.47), (.50, 12.47), (.50, 12.74), (.42, 12.82), (.36, 12.96), (-.36, 12.96), (-.42, 12.82), (-.50, 12.74)], .37, SL, lod=MID)
        p.box(-.33, .33, -.66, -.25, 12.95, 13.03, SL, skip="B", lod=MID); p.box(-.37, .37, -.71, -.25, 13.03, 13.11, SL, skip="B", lod=MID); p.box(-.28, .28, -.64, -.25, 13.11, 13.2, SL, skip="B", lod=FINE)
        with p.at(0, -.44, 13.2) as q:
            q.revolve(Profile(.13, 0).to(.17, .05).to(.255, .15).to(.29, .29).to(.31, .33).to(.31, .37).to(.283, .39).to(.28, .46).to(.26, .56).to(.205, .67).to(.12, .75).to(0, .785), SL, n=(14, 7, 0), lod=MID, caps=False)
            for k in range(8):                                # leaves of the cup
                with q.at(rot=k * 45, lod=FINE) as l: l.quad((-.10, -.262, .10), (.10, -.262, .10), (.05, -.322, .33), (-.05, -.322, .33), SL, tint=136)
    b.note("Entrance: the relief in the black panel over the door is a simplified tracing of the print h_549g4f4r9d. The green marble of the door frame has no material of its own (nearest: paver_sage, without the dark veins).")


# ---------------------------------------------------------------- West Wing: curtain wall behind the hanging lattice
WALK, TUBE = (21.06, 17.52, 13.97, 10.45, 6.40), (23.50, 19.95, 16.38, 12.90, 8.81, 5.31)


PO = "paint_grey"


def lattice(b, L0, L1):
    """Glass from 2.75 to 25.2 with uprights every 1.244 m; in front of it a screen of white tubes on thirty dark grey posts, hung by rods from five knuckles in the concrete wall above.
    Heights and tones: brightness profiles of 138 up the front and across the bays, against the model from the same camera under the same sun (21 June, 13.5 h)."""
    w = b.walls([L0, L1], 33.66, z0=25.2, mat="concrete_formed", closed=False, name="lattice wing, concrete", shadow=False, tint=128); k = b.walls([L0, L1], 2.05, mat="concrete_beige", closed=False, name="lattice wing, base", shadow=False, tint=120)
    f = k[0]; rec = f.recess(Void(5.4, 3.15, depth=2.6), f.u_of(*V(31.35, .2)), -1.6, mat="concrete_beige"); rec.put(Door(1.15, 2.1, leaves=1, leaf=Leaf("p", ()), mat="paint_white", kind="exit", use="stair"), rec.L - .95, -1.6); b.pit([V(28.65, .25), V(34.05, .25), V(34.05, 2.75), V(28.65, 2.75)], -1.8)
    b.note("West Wing, foot of the lattice: only the opening at u 28.6 to 34.1 m with a white door in it shows in the drone picture (studentcenter/138); the rest of the beige base is hidden behind the telecommunications building and drawn plain.")
    with b.at(*V(0, 0), 0, rot=RV) as p:
        us = np.r_[3.40, 4.36 + 1.2443 * np.arange(48), 63.70]; z0s = (2.75,) + tuple(z + .12 for z in WALK[::-1]); z1s = tuple(z - .30 for z in WALK[::-1]) + (25.2,)
        for i, (a, c) in enumerate(zip(z0s, z1s)):
            for j in range(0, len(us) - 1, 5):
                u = us[j:j + 6]
                with p.at(room=(i * 37 + j * 11) % 251, floor=a - .1, use="lab") as q: q.panes(u, [a, a + (.60 if i else .79), c], .2, "glass_dark")
            h = a + (.60 if i else .79); p.quad((3.4, .19, h - .035), (63.7, .19, h - .035), (63.7, .19, h + .035), (3.4, .19, h + .035), WH, lod=FINE); p.quad((3.4, .2, a), (63.7, .2, a), (63.7, .2, c), (3.4, .2, c), "glass_dark", lod=COARSE)
            if i: p.box(3.4, 63.7, .13, .2, a - .42, a, "metal_panel_dark", skip="BLR", tint=20)
        for u in us[:-1]: p.box(u - .03, u + .03, .07, .2, 2.75, 25.2, WH, skip="BTD", lod=FINE)
        for u in us[1:-1:2]: p.quad((u - .05, .16, 2.75), (u + .05, .16, 2.75), (u + .05, .16, 25.2), (u - .05, .16, 25.2), WH, lod=(1,))
        p.box(3.0, 63.7, .06, .2, 2.05, 2.75, "concrete_white", skip="B"); p.box(2.88, 3.42, .1, .2, 2.05, 25.2, "metal_panel_light", skip="BTD"); p.collide_box(2.9, 63.7, .2, .5, 2.0, 25.2)
        # the beam on top
        p.slab([(.2, 24.75), (.2, 25.70), (-1.96, 25.97), (-1.96, 24.75)], 3.35, 63.8, "metal_panel_light", lod=ALL, tint=100); p.slab([(-1.95, 24.88), (-1.99, 24.88), (-2.15, 24.72), (-1.95, 24.70)], 3.35, 63.8, WH, lod=MID, skip="LR", tint=150)
        posts = 4.36 + 2.047 * np.arange(30)
        for u in posts:
            p.pipe([(u, -2.1, 2.42), (u, -2.1, 26.0)], .085, PO, n=(8, 0, 0), caps=False, lod=FINE); p.quad((u - .085, -2.16, 2.1), (u + .085, -2.16, 2.1), (u + .085, -2.16, 26.0), (u - .085, -2.16, 26.0), PO, lod=(1, 2))
            with p.at(u, -2.1, 2.0) as q: q.revolve(Profile(0, 0).to(.1, .43), PO, n=(6, 0, 0), lod=FINE)
            p.box(u - .20, u + .20, -1.86, -1.80, 5.3, 24.75, "metal_panel_dark", skip="T", lod=FINE); p.quad((u - .20, -1.86, 5.3), (u + .20, -1.86, 5.3), (u + .20, -1.86, 24.75), (u - .20, -1.86, 24.75), "metal_panel_dark", lod=(1,))
            for z in TUBE: p.bar([(u, -2.65, z), (u, -2.1, z)], .06, .06, WH, lod=FINE, caps=False)
            for z in (24.35, 23.05, 21.95, 20.65, 19.55, 18.35, 17.15, 15.85, 14.85, 13.65, 12.25, 11.35, 10.05, 8.25, 7.35, 6.0): p.quad((u + .19, -1.88, z), (u + .30, -1.88, z), (u + .30, -1.88, z + .10), (u + .19, -1.88, z + .10), WH, lod=FINE)
        for zw, zt in zip((24.75,) + WALK, TUBE):             # short panels between a walkway and the tube below it
            for u in posts: p.quad((u - .74, -1.45, zt), (u - .19, -1.45, zt), (u - .19, -1.45, zw - .12), (u - .74, -1.45, zw - .12), "metal_panel_dark", lod=FINE, tint=20)
        for z in TUBE: p.pipe([(3.2, -2.65, z), (64.0, -2.65, z)], .064, WH, n=(8, 3, 0)); p.quad((3.2, -2.6, z - .06), (64.0, -2.6, z - .06), (64.0, -2.6, z + .06), (3.2, -2.6, z + .06), WH, lod=FAR)
        for z in WALK: p.box(3.4, 63.8, -1.76, -.62, z - .05, z, "metal_panel_dark", top="grating", skip="", lod=ALL); p.box(3.4, 63.8, -1.79, -1.73, z - .09, z + .03, "metal_panel_light", skip="B", lod=FINE)
        for k in range(5):
            u = 9.48 + 12.283 * k; p.box(u - .25, u + .25, -.10, .2, 29.98, 30.42, WH, skip="B", lod=MID)
            with p.at(u, -.02, 30.25) as q: q.revolve(Profile(0, -.17).to(.12, -.12).to(.17, 0).to(.12, .12).to(0, .17), WH, n=(8, 0, 0), caps=False, lod=FINE)
            for j in range(6):
                a, c = np.array([u, -.02, 30.2]), np.array([posts[6 * k + j], -2.0, 26.0]); d = c - a; p.pipe([a, c], .034, WH, n=(3, 0, 0), caps=False, lod=FINE); p.quad(a - [.06, 0, 0], c - [.06, 0, 0], c + [.06, 0, 0], a + [.06, 0, 0], WH, lod=(1,)); e = d / np.linalg.norm(d); x = np.cross(e, [0, 0, 1.0]); x /= np.linalg.norm(x); y = np.cross(x, e)
                for t0, t1 in ((.02, .27), (.42, .64), (.82, 1.0)):      # three spindles on every rod
                    k0, k1, m = a + d * t0, a + d * t1, a + d * (t0 + t1) / 2; g = [m + .095 * q for q in (x, y, -x, -y)]
                    for i in range(4): p.poly([k0, g[i - 1], g[i]], WH, lod=FINE, tint=150); p.poly([k1, g[i], g[i - 1]], WH, lod=FINE, tint=150)


# ---------------------------------------------------------------- drum
RIM = [(132.35, 265.4), (130.85, 265.75), (129.2, 266.5), (127.3, 267.22), (125.3, 267.78), (123.0, 268.1), (121.0, 268.12), (119.5, 267.95), (118.0, 267.5), (116.6, 266.85), (115.4, 265.95), (114.4, 264.85), (113.6, 263.6), (112.7, 262.1), (112.05, 261.0), (111.7, 259.9), (111.56, 258.8), (111.8, 257.6), (112.35, 256.6), (113.15, 255.55), (114.0, 254.95), (114.85, 254.45)]
SCREEN = [(131.9, 261.1), (129.55, 262.85), (126.25, 264.25), (124.85, 264.55), (122.5, 264.65), (120.55, 264.25), (119.55, 263.55), (117.9, 262.4), (117.35, 261.75), (116.3, 260.1), (115.7, 259.25), (115.55, 258.05), (115.3, 256.2), (116.3, 254.6)]
RINGS = (28.3, 24.83, 21.36, 17.89, 14.42, 10.95)


def drum(b, L0, NWD, HIGH):
    """Glass drum: five storeys of glass over a plain base, panes .61 m wide between white fins, a white band at every floor. On the west and south side a shelf in front of every
    band and a blade above eye height. The curve is the rim in the lidar, not a circle."""
    D = smooth([C(*p) for p in RIM], 1.22); n = len(D) - 1; out = shifted(D, -1.18); i0 = int(np.argmin(np.hypot(*(D - C(115.03, 265.54)).T))); i1 = int(np.argmin(np.hypot(*(D - C(113.3, 263.1)).T)))
    b.walls([*map(tuple, D)], 10.78, mat="concrete_beige", closed=False, name="drum, base", shadow=False, tint=126); s = b.walls([tuple(D[-1]), C(115.6, 254.0), C(116.35, 253.55), L0], 29.15, mat="concrete_white", closed=False, name="drum, concrete strip", shadow=False, tint=100)
    for i in range(n):
        a, c = D[i], D[i + 1]; L = float(np.hypot(*(c - a))); rot = float(np.degrees(np.arctan2(*(c - a)[::-1])))
        with b.at(*a, 0, rot=rot) as p:
            for k, (zt, zb) in enumerate(zip(RINGS[:-1], RINGS[1:])):
                with p.at(room=(k * 41 + i // 4 * 17) % 251, floor=zb - .05, use="office") as q: q.panes([0, L / 2, L], [zb + .08, zb + 1.02, zt - .08], .05, "glass_curtain")
                p.quad((0, .02, zb + .985), (L, .02, zb + .985), (L, .02, zb + 1.055), (0, .02, zb + 1.055), WH, lod=FINE)
            for z in RINGS: h = .62 if z == RINGS[0] else 0; p.quad((0, .0, z - .17), (L, .0, z - .17), (L, .0, z + .17 + h), (0, .0, z + .17 + h), WH, lod=FINE)
            for u in (0, L / 2): p.box(u - .03, u + .03, -.045, .05, 10.95, 28.95, WH, skip="BT", lod=FINE)
    M = D[::2] if n % 2 == 0 else np.vstack([D[:-1:2], D[-1:]])
    for a, c in zip(M[:-1], M[1:]):
        d = (c - a) / np.hypot(*(c - a)); o = np.array([d[1], -d[0]]) * .06; b.quad((*a, 10.78), (*c, 10.78), (*c, 28.1), (*a, 28.1), "glass_dark", lod=(1,))
        for z in RINGS[1:]: b.quad((*(a + o), z - .17), (*(c + o), z - .17), (*(c + o), z + .2), (*(a + o), z + .2), WH, lod=(1,))
        b.quad((*a, 28.1), (*c, 28.1), (*c, 29.15), (*a, 29.15), WH, lod=(1,)); t, u = a + (c - a)[::-1] * [-1, 1] * .12, c + (c - a)[::-1] * [-1, 1] * .12; b.quad((*a, 29.15), (*c, 29.15), (*u, 29.15), (*t, 29.15), "metal_panel_light", lod=(1,)); b.quad((*u, 28.62), (*t, 28.62), (*t, 29.15), (*u, 29.15), "metal_panel_light", lod=(1,))
    F = D[::4] if n % 4 == 0 else np.vstack([D[:-2:4], D[-1:]])
    for a, c in zip(F[:-1], F[1:]):
        b.quad((*a, 10.78), (*c, 10.78), (*c, 28.1), (*a, 28.1), "glass_dark", lod=FAR); b.quad((*a, 28.1), (*c, 28.1), (*c, 29.1), (*a, 29.1), WH, lod=FAR)
        for z in RINGS[1:-1]: d = (c - a) / np.hypot(*(c - a)); o = np.array([d[1], -d[0]]) * .1; b.quad((*(a + o), z - .17), (*(c + o), z - .17), (*(c + o), z + .17), (*(a + o), z + .17), WH, lod=FAR)
    # shelves and blades, west and south side only
    end = np.array(C(116.35, 253.55)); e2 = np.array(V(2.75, -1.35)); In = np.vstack([D[i0:], [end]]); Ou = np.vstack([D[i0:i0 + 1], out[i0 + 1:], [e2]])
    for z in RINGS[:-1]:
        for l, I, U in ((FINE, In, Ou), ((1,), *(np.vstack([X[:-1:2], X[-1:]]) for X in (In, Ou)))):
            for (a, c), (o, q) in zip(zip(I[:-1], I[1:]), zip(U[:-1], U[1:])):
                b.quad((*o, z + .08), (*q, z + .08), (*c, z + .06), (*a, z + .06), "metal_panel_dark", lod=l, tint=200); b.quad((*a, z - .12), (*c, z - .12), (*q, z - .12), (*o, z - .12), "metal_panel_dark", lod=l if l == FINE else ()); b.quad((*o, z - .14), (*q, z - .14), (*q, z + .09), (*o, z + .09), WH, lod=l, tint=128)
        b.quad((*Ou[-1], z - .14), (*In[-1], z - .14), (*In[-1], z + .08), (*Ou[-1], z + .09), WH, lod=FINE, tint=128)
    lo, hi = shifted(D, -.52), shifted(D, -.86)               # blades: one short tilted plate per bay, a gap between two
    for z in (27.0, 23.53, 20.06, 16.6, 13.13):
        for i in range(i1, n):
            g = .10; a, c, o, q = (P + (Q - P) * g for P, Q in ((lo[i], lo[i + 1]), (lo[i + 1], lo[i]), (hi[i], hi[i + 1]), (hi[i + 1], hi[i])))
            b.quad((*o, z - .10), (*q, z - .10), (*c, z + .08), (*a, z + .08), "metal_pewter", lod=FINE, tint=150); b.quad((*a, z + .075), (*c, z + .075), (*q, z - .105), (*o, z - .105), "metal_panel_dark", lod=FINE); e = D[i] + (D[i + 1] - D[i]) * .5; h = (hi[i] + hi[i + 1]) / 2; b.bar([(*e, z), (*h, z - .06)], .03, .05, "metal_panel_light", lod=FINE, caps=False)
    # roof of the drum, rail, screen wall
    b.sweep(np.vstack([D, [C(115.6, 254.0), C(116.35, 253.55), L0]]), Profile(0, -.30).to(.09, -.26).to(.12, -.05).to(.03, .10).to(-.20, .10).to(-.32, -.04).to(-.32, -.5), WH, z=29.12, lod=FINE, caps=False)          # thick round curb (138); b.pipe([(*q, 29.62) for q in shifted(D, .14)], .02, "aluminium", n=(4, 0, 0), lod=FINE)
    for q in shifted(D, .14)[::3]: b.bar([(*q, 29.2), (*q, 29.62)], .03, .03, "aluminium", lod=FINE)
    from shapely.geometry import Polygon
    ring = Polygon([*map(tuple, D), C(115.6, 254.0), C(116.35, 253.55), L0, C(130.5, 262.0), C(131.9, 261.2)]).buffer(-.05); q = np.array(ring.exterior.coords)[:-1]; b.poly(np.c_[q if ring.exterior.is_ccw else q[::-1], np.full(len(q), 28.62)], GR, tint=118)
    K = smooth([C(*p) for p in SCREEN], 1.9); b.walls([*map(tuple, K), V(2.9, .35)], 33.7, z0=28.4, mat="stucco_smooth", closed=False, name="screen wall on the drum", shadow=False, collide=False, thick=.25, inner="stucco_white", tint=90)
    k0 = np.vstack([K, [V(2.9, .35)]]); k1 = shifted(k0, .25); j0 = shifted(k0, -.012)
    for i in range(len(k0) - 1):                              # joints of its panels, about 3.8 x 2.3 m (072)
        a, c = j0[i], j0[i + 1]; b.quad((*a, 31.38), (*c, 31.38), (*c, 31.42), (*a, 31.42), "metal_panel_dark", lod=FINE, tint=200)
        if i % 2: e = (c - a) / np.hypot(*(c - a)) * .04; b.quad((*a, 28.6), (*(a + e), 28.6), (*(a + e), 33.6), (*a, 33.6), "metal_panel_dark", lod=FINE, tint=200)
    b.sweep(k0, Profile(0, -.09).to(.03, -.09).to(.03, .025).to(-.28, .025).to(-.28, -.09), "paint_white", z=33.7, lod=FINE, caps=False)          # coping
    for i in range(len(k0) - 1): b.quad((*k0[i], 33.7), (*k0[i + 1], 33.7), (*k1[i + 1], 33.7), (*k1[i], 33.7), "paint_white", lod=(1,))
    from kit.mesh import prism_mesh
    b.shadow(*prism_mesh(np.vstack([F, [L0, C(130.5, 262.0), C(131.9, 261.2)]]), 0.0, 28.9)); b.shadow(*prism_mesh(np.vstack([K[::2], [V(2.9, .35)]]), 28.0, 33.7))
    b.note("Drum: the base below the glass (10.8 m) shows in 072 only as a beige strip behind shrubs; it is drawn plain.")


# ---------------------------------------------------------------- roof plant: the houses, cooling towers and steelwork; all other machines stand in tools/buildings/roofs/woodruff-memorial.json
PIT = [(40.9, 1.1), (57.55, 1.1), (57.55, 10.35), (40.9, 10.35)]        # hole in the high roof, frame V; its floor lies at 25.15


def block(b, ring, top, z0, mat="stucco_bright", roof=GR, rim=.25, tint=None, name=None, rtint=None):
    """Plain box on the roof with a low rim."""
    q = np.array(ring, float); q = q if (q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]).sum() > 0 else q[::-1]
    w = b.walls([*map(tuple, q)], top + rim, z0=z0, mat=mat, closed=True, name=name or f"plant {top}", shadow=False, collide=False, tint=tint, thrift=True); parapet(b, q, top + rim, top, t=.2, mat=mat, closed=True, coping="paint_white" if rim > .1 else None, lod=FINE)
    i = shifted(q, .2, True); b.poly(np.c_[i, np.full(len(i), top)], roof, lod=FINE, tint=rtint); b.poly(np.c_[q, np.full(len(q), top + rim)], roof, lod=COARSE, tint=rtint)
    if name in ("lift tower", "penthouse of the north wing"): white_edge(b, q, top + rim + .05)          # dark roofs, so the edge shows
    return w


def cooler(b, at, rot, w, d, z0, z1, nx=1, ny=1, r=1.5, low=.47, mat="paint_bluegrey", tint=20):
    """Evaporative cooling tower as 072 and 138 show it: a casing of dull galvanised sheet, two smooth bands above, dark louvres between thin posts below, and on its flat top one large
    fan per cell in a low ring. nx, ny: cells along w and d."""
    with b.at(*at, z0, rot=rot, tint=tint) as p:
        h = z1 - z0; k = h * low; cw, cd = w / nx, d / ny; p.box(0, w, 0, d, 0, h, mat, skip="D", lod=ALL, top="galvanized")
        for i, (x, y, L, n) in enumerate(((0, 0, w, nx), (w, 0, d, ny), (w, d, w, nx), (0, d, d, ny))):
            with p.at(x, y, rot=i * 90) as q:
                m = max(3, round(L / .75)); g = L / m
                for j in range(m): q.quad((j * g + .035, -.02, .25), (j * g + g - .035, -.02, .25), (j * g + g - .035, -.02, k), (j * g + .035, -.02, k), "louver", lod=FINE, tint=30)
                q.quad((.05, -.02, .25), (L - .05, -.02, .25), (L - .05, -.02, k), (.05, -.02, k), "louver", lod=(1,), tint=30); q.quad((0, -.03, k), (L, -.03, k), (L, -.03, k + .07), (0, -.03, k + .07), "galvanized", lod=FINE, tint=200); z = k + (h - k) * .5; q.quad((0, -.015, z - .015), (L, -.015, z - .015), (L, -.015, z + .015), (0, -.015, z + .015), "shadow_void", lod=FINE)
                for j in range(1, n): q.quad((j * L / n - .035, -.025, 0), (j * L / n + .035, -.025, 0), (j * L / n + .035, -.025, h), (j * L / n - .035, -.025, h), "shadow_void", lod=MID)
        p.box(-.03, w + .03, -.03, d + .03, h - .06, h + .01, "galvanized", skip="D", lod=FINE, bevel=0)
        for j in range(1, nx): p.quad((j * cw - .06, 0, h + .02), (j * cw + .06, 0, h + .02), (j * cw + .06, d, h + .02), (j * cw - .06, d, h + .02), "shadow_void", lod=MID)
        for i in range(nx * ny):
            x, y = (i % nx + .5) * cw, (i // nx + .5) * cd; t = np.arange(14) * 2 * np.pi / 14; cs = np.c_[np.cos(t), np.sin(t)]; s = (i * 67 + int(w * 31 + d * 17)) % 251
            with p.at(x, y, h + .01) as q:
                q.revolve(Profile(r * 1.10, 0).to(r, .33).to(r * .95, .33).to(r * .93, .08), "galvanized", n=(14, 0, 0), caps=False, lod=FINE); q.poly(np.c_[cs * r * .94, np.full(14, .12)], "fan", uv=cs / np.cos(np.pi / 14) - q._uv, seed=s, lod=FINE)
                t = np.arange(7) * 2 * np.pi / 7; cs = np.c_[np.cos(t), np.sin(t)]; O, I = cs * r * 1.12, cs * r * 1.02
                for a in range(7): c = (a + 1) % 7; q.quad((*O[a], 0), (*O[c], 0), (*I[c], .3), (*I[a], .3), "galvanized", lod=(1,))
                q.poly(np.c_[I, np.full(7, .3)], "fan", uv=cs / np.cos(np.pi / 7) - q._uv, seed=s, lod=(1,))


def hood(b, x, y, z, rot, w, d, h, mat="galvanized"):
    """Half-round hood of sheet metal with closed sides: a duct that rises at the back and turns over, its dark mouth cut on the slant at the front (138, aerials of 2024)."""
    with b.at(x, y, z, rot=rot) as p:
        r = d / 2; c = h - r; k = r - .55 * d; low = .22 * h; a = np.radians(np.linspace(0, 180, 9)); p.slab([(k, 0), (r, 0)] + [(r * np.cos(q), c + r * np.sin(q)) for q in a] + [(k, low)], -w / 2, w / 2, mat, lod=MID, tol=(0, .15, .3)); g = w / 2 - .06
        p.quad((-g, -r + .05, c - .08), (-g, k - .03, low), (g, k - .03, low), (g, -r + .05, c - .08), "shadow_void", lod=FINE)


def dunnage(b, a, c, w, n, z=28.45, h=.85):
    """Steel beams that carried machines once and rust on the roof: n beams from a to c, over a width w, on short posts."""
    a, c = np.array(a, float), np.array(c, float); L = float(np.hypot(*(c - a)))
    with b.at(*a, z, rot=float(np.degrees(np.arctan2(*(c - a)[::-1])))) as p:
        ys = np.linspace(-w / 2 + .1, w / 2 - .1, n) if n > 1 else [0.0]
        for y in ys: p.box(0, L, y - .09, y + .09, h, h + .2, "steel_rusty", skip="D", bevel=0, lod=FINE); p.quad((0, y - .1, h + .2), (L, y - .1, h + .2), (L, y + .1, h + .2), (0, y + .1, h + .2), "steel_rusty", lod=(1,))
        for x in np.linspace(.35, L - .35, max(2, round(L / 2.4))):
            if n > 1: p.box(x - .08, x + .08, -w / 2, w / 2, h - .18, h - .01, "steel_rusty", skip="D", bevel=0, lod=FINE)
            for y in (ys[0], ys[-1])[:min(n, 2)]: p.box(x - .07, x + .07, y - .07, y + .07, 0, h, "steel_rusty", skip="TD", bevel=0, lod=FINE)


def deck(b, at, rot, w, d, z, drop, nx, ny):
    """Steel platform on posts that carries the units; the lidar shows its level round them."""
    with b.at(*at, z, rot=rot) as p:
        p.box(0, w, 0, d, -.2, 0, "galvanized", top="grating", lod=MID)
        for x in np.linspace(.15, w - .15, nx):
            for y in np.linspace(.15, d - .15, ny): p.box(x - .08, x + .08, y - .08, y + .08, -drop, -.2, "galvanized", skip="UDT", lod=FINE)


def plant(b):
    """Sizes from the lidar (.1 m), fans and colours from the drone pictures of 2019 and the aerials of June 2024 and October 2025."""
    n4 = lambda x0, x1, y0, y1: [N(x0, y0), N(x1, y0), N(x1, y1), N(x0, y1)]; c4 = lambda x0, x1, y0, y1: [C(x0, y0), C(x1, y0), C(x1, y1), C(x0, y1)]
    block(b, n4(19.42, 27.12, -1.60, 4.98), 38.03, 28.3, name="lift tower", tint=132); block(b, n4(12.35, 26.95, .76, 10.3), 33.14, 28.3, rim=.5, name="penthouse of the north wing")
    with b.at(*N(25.7, 4.98), 35.9, rot=RN + 180) as p: p.quad((-.42, -.02, -.75), (.42, -.02, -.75), (.42, -.02, .75), (-.42, -.02, .75), "louver", lod=FINE, tint=10); p.quad((1.42, -.02, -.02), (1.76, -.02, -.02), (1.76, -.02, .32), (1.42, -.02, .32), "shadow_void", lod=FINE)          # louvre and small vent in the north face of the lift tower (072)
    with b.at(*N(20.1, 10.09), 33.14, rot=RN + 180) as p:
        for i in range(12): p.quad((6.2 - i * 1.13, .02, .06), (5.8 - i * 1.13, .02, .06), (5.8 - i * 1.13, .02, .42), (6.2 - i * 1.13, .02, .42), "metal_panel_dark", lod=FINE)          # row of dark openings inside the north parapet of the penthouse (138)
    deck(b, N(-10.2, 3.95), RN, 22.0, 6.2, 29.93, 1.5, 6, 2); cooler(b, N(-9.85, 4.8), RN, 7.35, 5.2, 29.93, 34.65, nx=2); cooler(b, N(.95, 4.85), RN, 3.8, 5.2, 29.93, 34.65); cooler(b, N(6.25, 4.85), RN, 3.7, 5.2, 29.93, 34.65)
    block(b, c4(183.0, 192.3, 255.9, 264.2), 32.65, 28.3, name="plant block east", rim=.12); cooler(b, C(183.4, 257.4), -102.06, 7.5, 5.5, 33.1, 37.3, nx=2, r=1.6); deck(b, (14.95, 17.0), 0, 6.0, 6.0, 29.93, 1.5, 3, 2); cooler(b, (16.1, 17.65), 0, 3.85, 5.2, 29.93, 34.8, low=.36)
    block(b, [(5.8, 8.95), (28.7, 8.95), (28.7, 14.1), (23.2, 16.7), (14.1, 16.7), (14.1, 24.9), (5.8, 24.9)], 35.5, 28.3, mat="stucco_bright", roof="roof_membrane", rim=.2, name="plant room behind the tiled roof")
    # open steelwork under the platform of the plant block (138): a dark hall between white columns on its south side and at the corner of the court, a wide duct, a brace, yellow pipes
    for (x, y), rot, x0, x1, cols in (((22.68, 26.17), -102.06, .1, 9.2, (.95, 5.0, 8.9)), ((30.79, 24.44), 167.94, 4.6, 8.2, (4.7, 6.5, 8.1))):
        with b.at(x, y, 28.45, rot=rot) as p:
            p.quad((x0, -.03, .9), (x1, -.03, .9), (x1, -.03, 3.55), (x0, -.03, 3.55), "shadow_void", lod=MID); p.box(x0 - .25, x1 + .12, -.42, -.02, 3.55, 4.2, "paint_white", skip="B", bevel=0, lod=FINE); p.quad((x0 - .25, -.42, 3.55), (x1 + .1, -.42, 3.55), (x1 + .1, -.42, 4.2), (x0 - .25, -.42, 4.2), "paint_white", lod=(1,))
            for c in cols: p.box(c - .1, c + .1, -.24, -.02, .9, 3.55, "paint_white", skip="BTD", bevel=0, lod=FINE)
            if x < 25:
                p.box(3.1, 4.3, -.75, -.03, .3, 3.5, "metal_panel_light", skip="BT", bevel=0, lod=MID); p.bar([(5.4, -.3, 1.1), (6.5, -.3, 3.5)], .16, .16, "paint_white", lod=FINE, caps=False)
                for z in (1.05, 1.55, 2.3): p.pipe([(5.2, -.14, z), (8.4, -.14, z)], .08, "paint_safety_yellow", n=(5, 0, 0), lod=FINE, caps=False)
            p.guard_rail([(x0, -.34), (x1, -.34)], 1.07, mat="paint_white", feet=False) if x < 25 else None
    b.pipe([(20.6, 23.4, 29.3), (20.0, 25.3, 29.3), (20.0, 25.3, 18.0)], .17, "insulation_white", n=(8, 3, 0), lod=MID); b.pipe([(21.5, 24.3, 29.3), (21.5, 25.2, 29.3), (21.5, 25.2, 16.0)], .09, "steel_rusty", n=(6, 0, 0), lod=FINE)
    # pit in the high roof: a tower of four cells between gratings, everything on lower steel ledges; low walls round it
    pit = [V(*q) for q in PIT]
    for a, c in zip(pit, pit[1:] + pit[:1]): b.quad((*c, 25.15), (*a, 25.15), (*a, 33.05), (*c, 33.05), "stucco_bright", tint=200)
    b.poly([(*q, 25.15) for q in pit], "roof_membrane_grey", tint=20); cooler(b, V(45.2, 1.5), RV, 8.6, 8.2, 25.6, 34.7, nx=2, ny=2, r=1.62, mat="galvanized", tint=170)
    with b.at(*V(0, 0), 33.05, rot=RV) as p:
        for u0, u1, v0, v1 in ((40.25, 40.9, .4, 14.35), (57.55, 58.15, .4, 14.35), (40.9, 57.55, 10.35, 11.0)): p.box(u0, u1, v0, v1, 0, .65, "stucco_white", skip="D", top="paint_white", bevel=0, lod=MID)
        for u0, u1, z in ((44.0, 45.15, .3), (53.85, 54.85, .3), (42.75, 43.95, -.25), (54.95, 56.15, -.3)): p.box(u0, u1, 1.4, 10.1, z - .1, z, "galvanized", skip="D", top="grating", lod=MID)
        for u in (42.8, 55.6): p.box(u, u + .45, 1.4, 10.1, -.24, -.18, "hvac_tan", skip="D", bevel=0, lod=FINE)          # planks (138)
        with p.at(0, 0, 1.65) as q: q.guard_rail([(44.05, 1.6), (44.05, 9.85), (54.8, 9.85), (54.8, 1.6)], 1.07, mat="paint_white", feet=False)
        p.box(13.9, 22.2, 14.85, 15.2, 0, .14, "roof_membrane_grey", skip="D", bevel=0, lod=MID)          # low curb across the roof (aerials of 2024 and 2025)
        for a, c in (((44.9, 7.6, .3), (44.9, 7.6, 3.95)), ((44.9, 7.6, 3.95), (47.4, 7.8, 3.95)), ((45.1, 3.0, .3), (45.1, 3.0, 3.8)), ((45.1, 3.0, 3.8), (47.1, 5.4, 3.8))): p.bar([a, c], .11, .11, "paint_white", lod=FINE)          # two light beams 2.2 m above the deck (138, three points of the lidar)
    # flared steel stack at the west end (072), tapering duct to the west wing on the strip by the court
    with b.at(40.8, 71.5, 28.45) as p:
        p.revolve(Profile(.40, 0).to(.40, .85).to(.95, .95).to(.88, 1.15).to(.40, 2.15).to(.36, 2.2).to(.36, 4.6).to(.30, 4.6), "galvanized", n=(12, 6, 0), caps=False); p.revolve(Profile(.12, 4.3).to(.12, 6.2), "galvanized", n=(6, 3, 0), caps=False)
        with p.at(0, 0, 6.3, tilt=(28, 0)) as q: q.revolve(Profile(0, -.02).to(.26, 0).to(.1, .1).to(0, .12), "galvanized", n=(8, 0, 0), caps=False, lod=FINE)
    q = [V(*k) for k in ((22.5, 16.4), (25.2, 16.4), (28.9, 17.6), (28.9, 22.0), (26.5, 21.6), (22.5, 19.4))]; b.extrude(q if sum(a[0] * c[1] - c[0] * a[1] for a, c in zip(q, q[1:] + q[:1])) > 0 else q[::-1], 29.7, 31.8, "galvanized", bevel=0)
    for k in ((23.0, 16.9), (23.0, 19.1), (26.4, 17.4), (28.4, 18.0), (28.4, 21.4)): x, y = V(*k); b.box(x - .07, x + .07, y - .07, y + .07, 28.45, 29.7, "galvanized", skip="TD", bevel=0, lod=FINE)
    for (x, y), r, z0, z1, m in ((C(142.0, 252.5), .17, 33.0, 37.6, "copper_brown"), (C(138.5, 238.4), .05, 33.0, 36.6, "metal_panel_dark")): b.pipe([(x, y, z0), (x, y, z1)], r, m, n=(8, 4, 0))
    for x, y, z, rot, w, d, h in ((-20.1, 50.9, 33.15, 270, 1.8, 2.1, 1.9), (-17.9, 50.9, 33.15, 270, 1.8, 2.1, 1.9), (-17.9, 53.9, 33.15, 270, 1.3, 1.45, 1.25), (22.4, 14.6, 35.5, 270, 1.1, 1.6, 1.9), (19.1, 10.4, 35.5, 238, 1.0, 1.5, 1.7), (22.3, 11.2, 35.5, 270, .95, 1.25, 1.15)): hood(b, x, y, z, rot, w, d, h)
    for a, c, w, n in (((.6, 21.7), (3.6, 16.9), 2.2, 5), ((-1.9, 20.4), (1.3, 14.8), .9, 2), ((-3.1, 19.4), (-2.0, 17.2), .5, 2), ((2.3, 16.0), (5.6, 16.0), .3, 1), ((3.9, 13.7), (5.6, 13.7), .3, 1)): dunnage(b, a, c, w, n)          # between the tiled roof and the plant room (138, stripes in the aerials)
    for x, y in ((33.7, 5.3), (33.6, 6.8), (33.5, 8.2)): z = 29.70 + (36.27 - x) * .3845; b.pipe([(x - .25, y, z - .1), (x - .25, y, z + .85), (x - .08, y, z + 1.1), (x + .14, y, z + 1.1), (x + .3, y, z + .85), (x + .3, y, z + .6)], .11, "metal_panel_dark", n=(6, 0, 0), lod=FINE)          # three bent pipes on the north slope (072)
    b.note("Roof plant: places and heights from the lidar of 2018 and the pictures of 2019, 2024 and 2025. Guessed: the steelwork inside the plant block east, the lower ends of the pipes in the court, the gratings between the units.")
