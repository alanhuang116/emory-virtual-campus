"""Woodruff Memorial Research Building (WMB), 101 Woodruff Circle. The old Woodruff Memorial Building of 1952 with its additions of 1964/65 round a light court, and the
West Wing of 1994: a curtain wall behind a hanging lattice of white tubes, and a drum of glass at its north-west end. OSM relation/1629346.

Frame: x runs north along the front on Woodruff Circle (east side), y goes west into the building, origin in the south-east corner, z height minus 280 m.
MEASURED: outlines, roofs and plant from the lidar of 2018 (.05 m); the front and the entrance from nelson_000 and h_549g4f4r9d, the old south-east side from the prints of
the 1950s (cameras in poses/woodruff-memorial.json, 1 to 4 px); lattice, drum and north side from the drone picture studentcenter/138, 072 and the aerials of 2024.
What nobody photographed is listed with b.note()."""
import os, sys
sys.path.insert(0, os.environ.get("EMORY_KIT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit.mesh import prism_mesh
from centre_hospital import level, rect, run
import numpy as np
import _wmb_parts as X
from _wmb_parts import C, V, S, N, O, ST, LS, LT, TN, FR, GR, cut, parapet, ledge

SM = "stucco_smooth"                                                      # with tint 75 the colour of the front, but clean: so the additions look in 072, 138 and the aerials
RT = dict(T=(25.76, 2.17), r2=(22.27, 2.14), r3=(18.82, 2.11), r4=(15.36, 2.10), r5=(11.89, 2.09), g=(8.03, 2.01), b=(4.65, 2.05))        # rows: sill, height
AX = 17.318; COLS = [AX + (k - 2.5) * 3.674 for k in range(6)]          # six window columns of the middle part, x from the south-east corner
T_SE = [2.911 + 3.68 * k for k in range(13)]                            # window columns of the south-east side, metres from the same corner

# ---------------------------------------------------------------- outline (counter-clockwise)
NE, NWA, NWB, NWC, NWD = (35.33, 0.0), C(184.35, 273.42), C(184.28, 269.02), C(132.4, 268.2), C(132.35, 265.4)
OLD = [S(19.81), (0.0, 0.0), (5.417, 0.0), (5.417, -.26), (29.219, -.26), (29.219, 0.0), NE, NWA, NWB]
L0, L1 = V(2.9, .2), V(63.7, .2)
SW_, SC_ = cut(V(63.7, 0), V(63.7, 10), C(161.17, 211.58), C(170.93, 200.40)), cut(S(0), S(10), C(161.17, 211.58), C(170.93, 200.40))
TS = float(np.hypot(*SC_))                                              # length of the south-east side
# The north wall of the court, second to third point, lies in one line with the north wall of the high wing: twelve laser hits on its face and the parapet. The penthouse stands 1.2 m behind it.
COURT = [C(*p) for p in ((172.31, 221.97), (149.34, 253.59), (169.5, 253.95), (169.5, 252.8), (177.05, 252.9), (177.0, 258.5), (183.66, 258.61), (188.35, 236.76))]
HI0 = cut(S(49.1, 0), S(49.1, -5), V(62.1, 0), V(62.1, 5))
HIGH = [L0, L1, SW_, SC_, S(49.1), HI0, V(62.1, 14.52), V(22.35, 14.52), V(22.35, 21.3), C(146.3, 251.0), C(146.3, 253.55), C(132.4, 253.5), C(131.9, 261.2), C(130.5, 262.0)]
G_, H_ = S(21.42, -6.25), (-12.32, 17.60)
EAVE = [H_, (-.923, -1.653), (36.685, -1.653), C(182.69, 275.04), C(182.86, 264.5), C(191.1, 263.79), (28.7, 8.95), (5.8, 8.95), (3.6, 6.4), G_]


def win(k, w=1.196, sill=True, **kw):
    """Steel or aluminium window of one light above another: narrow painted frame, thin meeting rail. Without a frame (the additions, seen from farther away) both lights lie in one plane."""
    a = dict(depth=.15, frame=.04, mat=FR, use="office"); a.update(kw)
    return Window(w, RT[k][1] if isinstance(k, str) else k, Sash(1, 1, 1, stile=.032, rail=.036, foot=.045) if a["frame"] else Fixed(1, 2, .036, .04), sill=dict(h=.106, out=.039, ext=.066, mat=TN) if sill else None, **a)


thin = lambda k, w=1.196, **kw: win(k, w, sill=False, frame=0, lod2=False, **kw)


def rows(f, us, names, op=win, **kw):
    for n in names:
        o = op(n, sill=n not in ("r2", "r5", "g")) if op is win else op(n)
        for u in us:
            f.put(o, float(u), RT[n][0], tint=None if op is thin or not o.sill else 44, **kw)          # tint: the sills are a shade darker than the belts
            if op is win and o.sill:
                with f.on(float(u), RT[n][0]) as p: p.quad((-.664, -.04, -.106), (.664, -.04, -.106), (.664, -.04, 0), (-.664, -.04, 0), TN, lod=(1,), tint=44)


def painted(f, us, names, w=1.196, near=("b",)):
    """Windows low in the light court, where nobody comes near: two lights and their meeting rail on the closed wall. The rows named in `near` are left out at LOD1."""
    for i, n in enumerate(names):
        z, h = RT[n]
        for j, u in enumerate(us):
            with f.on(float(u), z) as o:
                with o.at(room=(i * 31 + j * 7 + f.i * 53) % 251, floor=z - .9, use="lab") as p: p.panes([-w / 2, w / 2], [0, h * .5, h], -.03, "glass_window")
                o.quad((-w / 2, -.05, h * .5 - .03), (w / 2, -.05, h * .5 - .03), (w / 2, -.05, h * .5 + .03), (-w / 2, -.05, h * .5 + .03), FR, lod=FINE)
                if n not in near: o.quad((-w / 2, -.03, 0), (w / 2, -.03, 0), (w / 2, -.03, h), (-w / 2, -.03, h), "glass_window", lod=(1,))


BELT, HEAD, CROWN = Profile(0, 0).to(.035, 0).to(.055, .03).to(.055, .09).to(.03, .10).to(.03, .16).to(.045, .19).to(0, .19), Profile(0, 0).to(.03, 0).to(.05, .05).to(.05, .13).to(.03, .17).to(0, .17), Profile(0, 0).to(.05, .02).to(.10, .10).to(.13, .12).to(.13, .19).to(0, .19)


def ashlar(f, windows, gaps, w=1.33, h=.5025):
    """Blocks of the limestone base: flush upright joints, every course shifted by half a block, one block a shade lighter or darker than the next."""
    r = np.random.default_rng(7 + f.i); hold = [(u - .60, u + .60) for u in windows]
    for k in range(14, 21):
        z0, z1 = k * h + .011, min((k + 1) * h - .011, 10.42); cuts = np.r_[0, np.arange(w * (.35 + .5 * (k % 2)), f.L - .2, w), f.L]
        for a, c in zip(cuts[:-1], cuts[1:]):
            bad = gaps + ([(u0 - .06, u1 + .06) for u0, u1 in hold] if z1 > 9.95 else hold if z1 > 8.1 else []); t = int(r.choice([-42, -20, 0, 0, 22, 45]))
            for u0, u1 in bad:
                if u0 < c and u1 > a: a, c = (u1, c) if c - u1 > u0 - a else (a, u0)
            if c - a < .08: continue
            with f.on(0, 0) as p:
                if t: p.quad((a, -.004, z0), (c, -.004, z0), (c, -.004, z1), (a, -.004, z1), LS, lod=FINE, tint=LT + t)
                if c < f.L - .05 and not any(abs(c - v) < .02 for q in bad for v in q): p.quad((c - .004, -.006, z0), (c + .004, -.006, z0), (c + .004, -.006, z1), (c - .004, -.006, z1), "stucco_taupe", lod=FINE, tint=128)


# ---------------------------------------------------------------- the block of 1952
def old_block(b):
    w = run(b, OLD, 29.2, z0=11.6, mat=ST, closed=False, name="old block", shadow=False); w.thrift = "far"
    se, sb, _, mid, _, nb, n, nw = w
    rows(se, [19.81 - t for t in T_SE[:5]], ("T", "r2", "r3", "r4", "r5")); rows(sb, [3.234], ("T", "r2", "r3", "r4", "r5")); rows(nb, [31.402 - 29.219], ("T", "r2", "r3", "r4", "r5"))
    u = [x - 5.417 for x in COLS]; rows(mid, u, ("T", "r2", "r3", "r4")); rows(mid, [q for i, q in enumerate(u) if i not in (2, 3)], ("r5",))
    rows(n, [4.0 + 3.73 * k for k in range(5)], ("T", "r2", "r3", "r4", "r5")); rows(nw, [nw.L / 2], ("T", "r2", "r3", "r4", "r5"))
    w.band(22.08, BELT, TN, tint=66); w.band(27.93, HEAD, TN, tint=66); w.band(28.86, CROWN, TN, tint=66); w.zone(29.05, 29.3, "paint_umber")
    # limestone base, .12 m in front of the stucco, with a bolster and the band that carries the name
    inner = tuple(np.array(NWB) + (np.array(NE) - NWA) / 21.6 * 3); out = [tuple(p) for p in offset_ring(OLD + [inner, S(19.81, -3)], .12)[:9]]; path = [S(19.93)] + out + [tuple(np.array(NWB) + (np.array(NWB) - NWA) / 4.4 * .12)]
    s = run(b, path, 11.82, mat=LS, closed=False, name="limestone base", shadow=False, tint=LT); s.thrift = "far"
    _, se, sb, _, mid, _, nb, n, nw, _ = s
    at = lambda f, x: f.u_of(x, f.a[1]); g = Window(1.196, 2.01, Sash(1, 1, 1, stile=.032, rail=.036, foot=.045), depth=.24, frame=.04, mat=FR, use="office", sill=dict(h=.10, out=.035, ext=.05, mat=LS), lintel=dict(h=.44, ext=.05, out=.018, mat=LS))
    ug = {}; ug[se] = [se.u_of(*S(t)) for t in T_SE[:5]]; ug[sb], ug[nb], ug[mid] = [at(sb, 3.234)], [at(nb, 31.402)], [at(mid, x) for i, x in enumerate(COLS) if i not in (2, 3)]; se.row(g, 8.03, ug[se]); sb.put(g, at(sb, 3.234), 8.03); nb.put(g, at(nb, 31.402), 8.03); mid.row(g, 8.03, ug[mid])
    n.row(g, 8.03, [n.u_of(*(np.array(NE) + (np.array(NWA) - NE) / np.hypot(*(np.array(NWA) - NE)) * (4.0 + 3.73 * k))) for k in range(5)]); nw.put(g, nw.L / 2, 8.03)
    se.row(win("b", sill=True), RT["b"][0], [se.u_of(*S(t)) for t in T_SE[1:5]])          # the first column stands in the slope of the lawn
    s.band(10.42, Profile(0, 0).to(.03, 0).to(.03, .075).to(.055, .10).to(.095, .20).to(.11, .35).to(.095, .50).to(.055, .60).to(.03, .625).to(0, .625), LS, tint=LT + 2); s.band(11.82, Profile(0, 0).to(.03, .01).to(.05, .05).to(.05, .07).to(0, .07), LS, tint=LT); ledge(b, path[1:-1], OLD, 11.89, LS, tint=LT)
    for k in range(14, 21): s.band(k * .5025 - .011, Profile(0, 0).to(.008, 0).to(.008, .022).to(0, .022), "stucco_taupe", lod=FINE, tint=20)          # raked bed joints
    for f in (se, sb, mid, nb): ashlar(f, ug[f], [(at(mid, AX) - 2.25, at(mid, AX) + 2.25)] if f is mid else [])
    for t, x, us in (("WOODRUFF", AX - 12, (1.63, 2.65, 3.64, 4.65, 5.64, 6.63, 7.61, 8.58)), ("MEMORIAL", AX + 2, (1.40, 2.46, 3.52, 4.585, 5.65, 6.56, 7.51, 8.48))):
        for ch, u in zip(t, us):
            with mid.on(at(mid, x + u), 11.335) as p: p.letters(ch, .33, "roof_shingle_brown")
    X.entrance(b, mid, at(mid, AX)); b.box(AX - 2.35, AX + 2.35, -2.3, -.36, 6.3, 7.035, "walk_concrete", skip="BD", collide=True)          # landing, level with the pavement of the bus stop
    b.paving.append(np.round(b.campus(np.array([(AX - 2.35, -2.3), (AX + 2.35, -2.3), (AX + 2.35, -.3), (AX - 2.35, -.3)])), 2).tolist())
    # walls between the tiled slopes and the flat roofs behind them
    q = run(b, EAVE[4:10], 29.0, z0=28.2, mat=ST, closed=False, name="back of the tiled roof", shadow=False, collide=False); return q


def tiled_roof(b, inn):
    r = b.roof(EAVE, z=29.70, stages=[stage(run=.41, rise=.0, mat="copper_dark"), stage(pitch=21.03, to=32.62, ends=True)], gables=[4, 5, 6, 7, 8], deck="roof_membrane", mat="roof_tile", tiles=dict(seg=2), name="tiled roof"); r.carry(inn, .02)
    # soffit, board, gutter
    from shapely.geometry import Polygon
    W_ = Polygon(OLD + [EAVE[4], EAVE[5], EAVE[6], EAVE[7], EAVE[8], S(19.81, -6.25)]); g = Polygon(EAVE).buffer(-.153, join_style=2).difference(W_.buffer(.001, join_style=2)).simplify(.004)
    for q in getattr(g, "geoms", [g]):
        if q.geom_type == "Polygon" and q.area > .4: level(b, list(q.exterior.coords)[:-1], 29.2, "paint_ivory", down=True, tint=200)
    line = [G_, H_, EAVE[1], EAVE[2], EAVE[3], EAVE[4]]
    b.sweep(line, Profile(-.153, -.50).to(-.153, -.27), "copper_brown", z=29.70, lod=MID, tint=220); b.sweep(line, Profile(-.153, -.27).to(-.105, -.27).to(-.075, -.20).to(-.02, -.13).to(0, -.03).to(.012, .008).to(-.03, .008), "paint_umber", z=29.70, lod=MID); b.sweep(line, Profile(-.10, -.50).to(0, -.10).to(0, 0), "paint_umber", z=29.70, lod=FAR)
    # brackets: a flat board outside, a deeper console with a rounded nose at the wall
    def bracket(x, y, rot, far=1.50):
        with b.at(x, y, 0, rot=rot) as p:
            p.box(-.14, .14, -far, -.72, 29.12, 29.2, "paint_umber", skip="TB", lod=FINE); q = [(-.86, 29.2), (-.86, 29.12), (-.80, 29.03), (-.70, 28.97), (.02, 28.95), (.02, 29.2)]
            for s in (-.11, .11): p.poly([(s, *v) for v in (q if s < 0 else q[::-1])], "paint_umber", lod=FINE)
            for (y0, z0), (y1, z1) in zip(q[:4], q[1:5]): p.quad((.11, y0, z0), (-.11, y0, z0), (-.11, y1, z1), (.11, y1, z1), "paint_umber", lod=FINE)
            p.quad((-.14, -far, 29.13), (-.14, .02, 29.02), (.14, .02, 29.02), (.14, -far, 29.13), "paint_umber", lod=(1,))
    for k in range(51): x = k * 35.33 / 50; bracket(x, -.26 if 5.5 < x < 29.15 else 0, 0, 1.24 if 5.5 < x < 29.15 else 1.50)
    a = -59.39
    for k in range(1, 28): t = .7066 * k; bracket(*S(t), a)
    d = (np.array(NWA) - NE); ln = np.hypot(*d); d /= ln; rot = float(np.degrees(np.arctan2(d[1], d[0])))
    for k in range(1, 31): bracket(*(np.array(NE) + d * ln * k / 30), rot)
    e = (np.array(NWB) - NWA); le = np.hypot(*e); e /= le; rw = float(np.degrees(np.arctan2(e[1], e[0])))
    for k in range(0, 7): bracket(*(np.array(NWA) + e * le * k / 6), rw)
    for p, r0, r1 in (((0, 0), a, 0), (NE, 0, rot), (NWA, rot, rw)): bracket(*p, (r0 + r1) / 2 if abs(r1 - r0) < 180 else (r0 + r1) / 2 + 180, 1.75)
    return r


# ---------------------------------------------------------------- additions of 1964/65: flat south-east wing, south block, north wing
def se_wing(b):
    w = run(b, [S(49.1), S(19.81)], 29.12, mat=SM, closed=False, name="south-east wing", shadow=False, tint=75); f = w[0]; f.u_t = lambda t: 49.1 - t; us = [49.1 - t for t in T_SE[5:]]
    rows(f, us, ("T", "r2", "r3", "r4", "r5", "g", "b"), op=lambda k, **q: win(k, sill=k not in ("r2",), frame=0)); w.band(22.08, BELT, TN, tint=66); w.band(27.93, HEAD, TN, tint=66)
    parapet(b, [S(49.1), S(19.81)], 29.12, 28.5, mat=SM, coping="paint_white")


def s_block(b):
    """South block: eight storeys, one more than the wing beside it; grey stucco, plain steel windows, a slanting duct on the south-west wall."""
    w = run(b, [L1, SW_, SC_, S(49.1)], 33.66, mat="stucco_bright", closed=False, name="south block", shadow=False, tint=90); end, sw, se = w
    o = C(160.94, 211.38); sills = ((29.15, 2.2), (25.7, 2.1), (22.15, 2.15), (18.65, 2.15), (15.2, 2.1), (11.7, 2.1), (7.6, 2.15), (4.1, 2.15)); us = [sw.u_of(*o) + q for q in (3.05, 7.57, 12.27)]
    for z, h in sills[1:]: sw.row(thin(h, 1.2), z, us)
    sw.put(thin(2.2, 1.2), us[1], 29.15); sw.put(Panel(1.2, 2.2, "metal_taupe_light", .06), us[0], 29.15, tint=60); sw.put(Panel(1.2, 3.3, "metal_taupe_light", .06), us[2], 29.2, tint=40)          # brown louvres in the top row (138)
    w.band(21.40, P.belt(.07, .02), "metal_taupe", sides=[sw, se])          # a dark joint, no moulding
    with end.on(0, 0) as p:                                 # end wall of the lattice wing: blind (aerial of 2013), joints at the floors
        for z in (6.45, 10.45, 13.97, 17.52, 21.06, 25.20, 29.45): p.quad((.05, -.006, z - .02), (end.L - .05, -.006, z - .02), (end.L - .05, -.006, z + .02), (.05, -.006, z + .02), "metal_taupe", lod=FINE, tint=200)
        for u in (3.7, 7.4): p.quad((u - .015, -.006, 2.4), (u + .015, -.006, 2.4), (u + .015, -.006, 33.5), (u - .015, -.006, 33.5), "metal_taupe", lod=FINE, tint=200)
    k = run(b, [S(49.1), HI0, V(62.1, 14.52), V(22.35, 14.52), V(22.35, 21.3), C(146.3, 251.0), C(146.3, 253.55), C(132.4, 253.5), C(131.9, 261.2), C(130.5, 262.0), L0], 33.66, z0=28.3, mat="stucco_white", closed=False, name="upper storey", shadow=False, collide=False)
    k[0].put(Door(1.0, 2.1, leaves=1, leaf=Leaf("p", ()), mat="metal_panel_dark", kind="exit", use="stair", mark=False), 4.6, 28.62)
    parapet(b, HIGH, 33.66, 33.05, mat="stucco_white", closed=True, coping="paint_white")
    # wedge that closes the gap to the block of the hospital over the lane (emory-university-hospital): its roof at 23.3 runs up to this wall in the lidar
    q = [S(48.06, 2.15), S(48.06), S(55.35)]; run(b, q[:2], 23.6, z0=6.0, mat="brick_white", closed=False, name="wedge over the lane", shadow=False, collide=False); b.poly([(*k, 23.3) for k in q], GR, lod=ALL); b.poly([(*k, 6.0) for k in (q[0], q[2], q[1])], "concrete_smooth", lod=MID); parapet(b, q[:2], 23.6, 23.3, t=.25, mat="brick_white", coping="paint_white", lod=FINE)
    # duct: a shaft in front of the wall, then slanting down to a hood over the second column
    d = (np.array(SC_) - SW_) / np.hypot(*(np.array(SC_) - SW_)); rot = float(np.degrees(np.arctan2(d[1], d[0]))); u0 = sw.u_of(*o)
    with b.at(*(np.array(SW_) + d * u0), 0, rot=rot) as p:
        p.box(9.7, 11.2, -1.3, .02, 17.5, 33.66, "stucco_bright", skip="BDT", tint=100); p.box(9.66, 11.3, -1.33, 1.6, 33.6, 35.4, "stucco_bright", skip="", tint=100, top="paint_white")          # its head stands across the parapet (lidar)
        with p.at(0, 0, 0, rot=90) as q:                      # outline measured in 138: x along the wall, turned into the side view of a slab
            q.slab([(-x, z) for x, z in ((9.7, 17.9), (6.85, 14.75), (6.85, 12.65), (8.1, 12.65), (8.1, 14.05), (11.2, 17.25), (11.2, 17.9))], -1.3, 0, "stucco_bright", skip="R", tint=100)
        p.quad((6.95, -.08, 12.64), (8.0, -.08, 12.64), (8.0, -1.2, 12.64), (6.95, -1.2, 12.64), "shadow_void", lod=FINE); p.bar([(6.82, -1.31, 14.78), (9.68, -1.31, 17.94)], .06, .06, "paint_white", lod=FINE, caps=False); p.bar([(8.12, -1.31, 14.03), (11.2, -1.31, 17.21)], .05, .05, "paint_white", lod=FINE, caps=False)
    b.note("South block: the end wall of the lattice wing beside it is blind down to 25 in the aerial of 2013; that it goes on like that, and its joints, are guesses. The south-east wall above the wing is plain with one door in the pictures of June 2024. The slanting duct on the south-west wall is measured in the drone picture (studentcenter/138) and in the lidar.")


NCOL = [134.7 + 3.67 * k for k in range(14)]          # window columns of the north wing, campus x


def n_wing(b):
    w = run(b, [NWB, NWC, NWD], 29.12, mat=SM, closed=False, name="north wing", shadow=False, tint=75); f = w[0]; us = [f.u_of(*C(x, 268.6)) for x in NCOL]
    rows(f, us, ("T", "r2", "r3", "r4", "r5"), op=lambda k, **q: win(k, sill=k != "r2", frame=0)); f.row(win("g", frame=0), RT["g"][0], [u for i, u in enumerate(us) if i != 11])
    f.put(Door(1.85, 2.99, leaves=2, leaf=Leaf("g", (), stile=.09), transom=.6, mat=FR, use="lobby", depth=.2), us[11], 7.05)
    w.band(22.08, BELT, TN, tint=66); w.band(27.93, HEAD, TN, tint=66); w.band(10.85, P.belt(.28, .035), LS)
    parapet(b, [NWB, NWC, NWD], 29.12, 28.5, mat=SM, coping="paint_white")
    with b.at(*C(NCOL[11], 268.8), 0, rot=78.89) as p: p.box(-1.5, 1.5, -2.6, .02, 5.7, 7.035, "walk_concrete", skip="BD", collide=True)
    # low walls in front of it (aerials of 2024 and 2025, tops in the lidar): a bed with cut corners round six columns, a box beside the door
    for path, top, k, z0, ring in ((((148.6, 268.75), (148.6, 271.6), (149.6, 273.2), (152.6, 274.5), (165.6, 274.5), (168.2, 272.9), (169.0, 271.5), (169.0, 268.95)), 7.35, .42, 6.0, False), (((176.95, 271.75), (179.9, 271.75), (179.9, 273.3), (176.95, 273.3)), 7.45, .3, 6.3, True)):
        path = [C(*q) for q in path]
        with b.at(lod=FINE) as p: p.garden_wall(path, top, "cast_stone", thick=k, coping=.08, over=.02, base=z0, closed=ring)
        b.sweep(path, Profile(k / 2, z0 - top).to(k / 2, 0).to(-k / 2, 0).to(-k / 2, z0 - top), "cast_stone", z=top, closed=ring, lod=COARSE, caps=False)
    b.poly([(*C(*q), 7.2) for q in ((176.95, 271.75), (179.9, 271.75), (179.9, 273.3), (176.95, 273.3))], "mulch_bark")
    b.note("North side: columns, rows and mouldings are measured in the aerials of 2024 and in studentcenter/072; its ground floor is hidden by trees everywhere. The door in the twelfth column (campus 175.1, 268.8) is a guess: it is the free space between the bicycle stands and the low box; its sill is the floor of the main entrance, level with the walk outside (6.95). The two low walls are seen from above only, their stone is a guess.")
    b.paving.append(np.round([(173.6, 271.4), (173.6, 268.75), (176.6, 268.75), (176.6, 271.4)], 2).tolist())


def court(b):
    """Light court: walls of the wings that nobody can walk up to, seen from the air only."""
    w = run(b, COURT + COURT[:1], 29.12, z0=-1.7, mat=SM, closed=False, name="court", shadow=False, tint=75); a, n1, r0, n2, r1, n3, e, se = w
    a.zone(-20, 40, "concrete_mauve", tint=40); us = (.6, 4.2, 7.9, 11.6, 15.2, 18.9, 22.6, 26.3, 29.9, 33.55, 37.2); names = ("T", "r2", "r3", "r4", "r5", "g", "b")
    # The laser of 2018 came down almost along these walls and caught every sill that stands out: n1 has five columns, opposite those of the street side, n3 three narrow ones, e only
    # the places listed here, n2 none (thirteen hits, all on plain wall). The laser never saw se, which repeats the columns of the outer side.
    old = [(n1, 3.73 + 3.67 * np.arange(5), names[:3], names[3:], 1.196), (n3, (1.5, 2.9, 4.35), names[:3], names[3:], .95), (e, [20.63], names[:3], (), 1.196), (e, [17.1], (), ("r5", "g"), 1.196), (e, [13.38], (), ("r5", "g", "b"), 1.196), (e, [9.62], ("r3",), ("r4", "r5", "g", "b"), 1.196), (e, [5.95], (), ("r4", "g", "b"), 1.196)]
    for f, u, up, low, wd in [(a, us, names[:3], names[3:], 1.196), (se, [se.L - q for q in np.arange(2.0, se.L - 1, 3.68)], names[:3], names[3:6], 1.196)] + old:
        rows(f, u, up, op=lambda k, **q: win(k, wd, sill=False, frame=0, lod2=True)); painted(f, u, low, wd, ("g", "b") if f is a else ("b",))
    for f, u, up, low, wd in old:
        for x in u:
            for n in (*up, *low):
                with f.on(float(x), RT[n][0]) as p: p.box(-wd / 2 - .06, wd / 2 + .06, -.13, 0, -.09, 0, TN, skip="B", bevel=0, lod=FINE, tint=60)
    with n3.on(5.42, 0) as p: p.pipe([(0, -.12, 3.78), (0, -.12, 28.3), (0, .02, 28.42)], .07, "galvanized", n=(6, 0, 0), lod=FINE)          # eight hits one above another
    b.box(22.7, 25.15, 24.96, 26.2, 13.9, 14.0, "galvanized", skip="F", top="grating", bevel=0, lod=FINE)          # a platform the laser went through
    parapet(b, COURT, 29.12, 28.5, mat=SM, closed=True, coping="paint_white", lod=FINE); X.white_edge(b, COURT, 29.13)
    # two terraces over the floor of the court (lidar: 3.78 and 1.55, floor -1.2)
    for ring, z in (([(177.2, 252.2), (184.0, 252.2), (184.9, 242.0), (187.15, 242.0), (183.6, 258.55), (177.05, 258.45)], 3.78), ([(179.88, 228.95), (186.20, 234.78), (183.29, 237.94), (176.96, 232.11)], 1.55)):
        q = [C(*p) for p in ring]; b.poly([(*p, z) for p in q], "concrete_smooth", lod=ALL)
        for p, r in zip(q, q[1:] + q[:1]): b.quad((*p, -1.7), (*r, -1.7), (*r, z), (*p, z), "concrete_smooth", lod=MID)
    # annex in the south corner: flat roof at 8.1, on it a skylight (the laser saw a second surface 1.25 m under its top); on the high terrace a kerb along the wall
    b.box(2.95, 8.6, 24.96, 27.75, -1.7, 8.1, SM, skip="DF", top="roof_membrane_grey", bevel=0, lod=ALL, tint=60); b.box(3.9, 7.3, 24.96, 26.2, 8.1, 8.5, "metal_panel_light", skip="DF", top="glass_dark", bevel=0, lod=FINE); b.box(8.7, 18.7, 24.96, 25.65, 3.78, 4.3, "concrete_smooth", skip="DF", bevel=0, lod=FINE)
    b.note("Light court: outline and heights from the lidar, eleven window columns of its west wall from the aerials, the windows of the walls of the old wings from their sills in the lidar; the south-east side is a guess. The annex in its south corner, the kerb on the terrace and the platform in the north-east corner are lidar only. Trees up to 14.5 stand in its western half (lidar of 2018, near infrared of 2025); its eastern half is paved.")


# ---------------------------------------------------------------- roofs
def flat(b, area, z, mat, tint, rot=0.0):
    """Level roof over a shapely area; rot: direction of the seams of the membrane."""
    from shapely import affinity
    area = affinity.rotate(area, -rot, origin=(0, 0))
    for g in getattr(area, "geoms", [area]):
        if g.geom_type != "Polygon" or g.area < .3: continue
        o = np.array(g.exterior.coords)[:-1]
        with b.at(rot=rot) as p: p.poly(np.c_[o if g.exterior.is_ccw else o[::-1], np.full(len(o), z)], mat, holes=[np.c_[q[::-1] if i.is_ccw else q, np.full(len(q), z)] for i in g.interiors for q in (np.array(i.coords)[:-1],)], tint=tint)


def flat_roofs(b):
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    foot = Polygon([*OLD, NWC, NWD, C(131.9, 261.2), C(130.5, 262.0), L0, L1, SW_, SC_]).buffer(-.02); hi = Polygon(HIGH); tile = Polygon([H_, *EAVE[4:10], G_]).buffer(0)
    old = Polygon([S(19.81), (0, 0), NE, NWA, NWB, EAVE[4], EAVE[5], EAVE[6], EAVE[7], EAVE[8], S(19.81, -6.25)])
    low = foot.difference(unary_union([hi, old, Polygon(COURT)])).buffer(-.01, join_style=2).simplify(.012)
    se = Polygon([S(49.4, .5), S(19.6, .5), S(19.6, -14.9), S(49.4, -14.9)]); nw = Polygon([C(130, 253.2), C(170, 253.9), C(170, 253.0), C(177.2, 253.1), C(177.1, 258.7), C(183.6, 258.7), C(185, 270), C(130, 270)])
    gap = Polygon([(-20, -20), (40, -20), (40, 40), (-20, 40)])          # roof between the tiled slope and the plant room
    for part, m, t, r in ((low.intersection(se), "roof_membrane", 104, -71), (low.intersection(nw), "roof_gravel_dark", 170, 78.89), (low.difference(se.union(nw)).difference(gap), "roof_epdm", 60, X.RV), (low.difference(se.union(nw)).intersection(gap), "roof_membrane_grey", 30, 0)): flat(b, part, 28.45, m, t, r)          # materials and tones as seen from the air: tools/buildings/roofs/woodruff-memorial.json
    top = hi.buffer(-.25, join_style=2).difference(Polygon([V(*q) for q in X.PIT])); south = Polygon([V(57.85, -9), V(80, -9), V(80, 40), V(57.85, 40)])
    for part, m, z in ((top.difference(south), "roof_gravel_dark", 33.05), (top.intersection(south), "roof_capsheet", 33.15)): flat(b, part, z, m, 30, X.RV)          # the south block has a roofing of its own


def shadows(b):
    for ring, z in ((HIGH, 33.6), ([S(49.1), S(19.81), S(19.81, -15.1), S(49.1, -15.1)], 29.0), ([S(19.81), (0, 0), NE, NWA, NWB, C(184.2, 258.6), C(183.66, 258.61), C(188.35, 236.76), S(19.81, -15.1)], 29.3), ([NWB, NWC, C(132.4, 253.5), C(146.3, 253.55), C(169.5, 253.95), C(183.3, 255.3)], 29.0), ([V(22.35, 14.52), V(62.1, 14.52), V(62.1, 26.3), V(22.35, 26.3)], 29.0)):
        q = np.array(ring, float); A = (q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]).sum(); b.shadow(*prism_mesh(q if A > 0 else q[::-1], -4.0, z))


def build():
    b = Building("woodruff-memorial", "Woodruff Memorial Research Building", osm=["relation/1629346"], origin=tuple(O), angle=102.06, floors=(-.3, 3.3, 7.05, 10.95, 14.42, 17.89, 21.36, 24.83, 28.3)); b.thrift = "far"
    inn = old_block(b); tiled_roof(b, inn); se_wing(b); s_block(b); n_wing(b); court(b); flat_roofs(b); X.lattice(b, L0, L1); X.drum(b, L0, NWD, HIGH); X.plant(b); shadows(b)
    b.entrance = (AX, -3.0); b.mark("view", AX - 6.0, -26.0, 8.7, d=(.2, 1, .12), name="Woodruff Memorial Research Building")
    return b


if __name__ == "__main__": build().save(budget=(60000, 9000, 2200), check="--check" in sys.argv)
