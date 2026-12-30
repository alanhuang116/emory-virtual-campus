"""Emory University Hospital, 1364 Clifton Road: wings of 1922, centre block of 1945, concrete block and west side of the 1970s to 2000s. Way 61494982, without the
glass gallery in front of the south wing and the bridge (hospital-gallery, clifton-skyway).

Frame: x along Clifton Road to the south-south-east, y toward the street, z height minus 280 m. The side toward the Quad looks to -y, the old front to +y.
MEASURED: roofs and outlines from the lidar of 2018; west side from euh/002, 018 and 022, Clifton Road from euh/023, 016 and the panorama 020 (cameras in
poses/emory-university-hospital.json, 0.7 to 1.7 px; points .02 to .15 m); ribbons, courts and roofs from the aerials of June 2024 (+-.5 m); south end and
the street side of the south wing from euhtower/027 (2.7 px of 3000; .05 m); the back of both wings from the aerial of October 2025, whose lean shows walls that look
to -y (+-.4 m). What stands on the roofs is in tools/buildings/roofs/emory-university-hospital.json."""
import os, sys
sys.path.insert(0, os.environ.get("EMORY_KIT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from kit import *
from _hsrb_parts import bed as planting
import numpy as np

W, COL, STONE, LIME, WHITE, RAW, GRAV, MEMB = "stucco_white", "concrete_white", "limestone", "limestone", "brick_white", "concrete_smooth", "roof_gravel", "roof_membrane"
METAL, FRAME, STUCCO = "metal_panel_light", "paint_white", "stucco_white"
DARK, TAN, TPO, UMBER = "roof_gravel_dark", "roof_gravel_tan", "roof_tpo", "paint_umber"
S11 = Sash(1, 1, 1, stile=.055, rail=.05)


# ---------------------------------------------------------------- helpers
def level(b, pts, z, mat, down=False, **kw):
    """Flat polygon at height z that looks up, or down."""
    q = np.array(pts, float); x, y = q.T; up = (x * np.roll(y, -1) - np.roll(x, -1) * y).sum() > 0; b.poly([(*p, z) for p in (q if up != down else q[::-1])], mat, **kw)


rect = lambda x0, x1, y0, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
run = lambda b, *a, **k: b.walls(*a, thrift=True, **k)        # middle and far stage: closed walls with pictures of the windows


def mass(b, ring, top, mat=WHITE, roof=GRAV, z0=None, rim=.3, name=None, tint=None, rtint=None, inner=False, edge="aluminium"):
    """Plain block with a flat roof at `top` and a low rim. inner: nobody walks there and it throws no shadow of its own. edge: metal on the rim. (centre_hospital_west.py and
    centre_hospital_annex.py use this too.)"""
    q = np.array(ring, float); big = abs((q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]).sum()) / 2 > 110
    w = run(b, ring, top + rim, z0=z0, mat=mat, name=name or f"block {top}", tint=tint, shadow=big and not inner, collide=not inner); i = offset_ring(q, -.25); n = len(q); z = top + rim
    for a in range(n):
        c = (a + 1) % n; b.quad((*q[a], z), (*q[c], z), (*i[c], z), (*i[a], z), edge, lod=FINE); b.quad((*i[c], top), (*i[a], top), (*i[a], z), (*i[c], z), mat, lod=FINE)
    level(b, i, top, roof, tint=rtint, lod=FINE); level(b, q, z, roof, tint=rtint, lod=COARSE); return w


def flat(b, ring, top, mat=WHITE, roof=DARK, edge=FRAME, **kw):
    """The same with the old dark gravel and the white metal edge that most roofs of this house have; the edge of three heads on top is dark brown."""
    return mass(b, ring, top, mat, roof, edge=edge, **kw)


def pad(b, ring, mat="step_concrete", down=.6):
    """A sloping piece of pavement with faces that reach into the ground; ring counter-clockwise, every corner with its height."""
    b.poly(ring, mat); b.collide_quad(*ring)
    for p, q in zip(ring, ring[1:] + ring[:1]): b.quad((*p[:2], p[2] - down), (*q[:2], q[2] - down), q, p, mat, lod=MID)


# ---------------------------------------------------------------- Clifton Road
WING = Window(1.13, 2.45, S11, depth=.10, frame=.085, mat=FRAME, sill=dict(h=.10, out=.05, ext=.06, mat=STONE), use="office")      # centre_hospital_west.py uses it too
PLAIN = Window(1.13, 2.45, S11, depth=.10, frame=.085, mat=FRAME, use="office")     # its sill comes from sills(): the same stone without eased edges
N_US, S_US = (51.5, 47.6, 43.7, 39.75, 35.85, 31.95, 27.95, 24.0, 20.1, 16.2, 11.3), (73.66, 76.6, 79.64, 82.6, 85.56, 88.51, 91.46, 94.5, 99.26, 103.74, 105.91, 108.15, 112.72)
REAR = Window(1.13, 2.45, Fixed(1, 2, stile=.055, muntin=.06), depth=.10, frame=.085, mat=FRAME, use="office")     # the same in fewer pieces, for walls that nobody but the drone sees
WIDE = Window(2.03, 2.12, S11, div_x=(0,), depth=.10, frame=.085, mullion=.13, mat=FRAME, sill=dict(h=.12, out=.05, ext=.10, mat=WHITE), use="office")
SHUT = Panel(1.13, 2.45, WHITE, .09)      # windows that have been walled up and painted over
ROWS = (12.0, 16.05, 20.05, 24.1, 27.97)
TILES, TF, TB = "roof_tile_pale", 115, 85     # clay tiles and their tint on the front and on the back wing, as measured in the aerial of 2025


def sills(f, us, zs, w=1.13):
    """Stone sills under windows of the width w."""
    for u in us:
        for z in zs:
            with f.on(u, z) as p: a = w / 2 + .06; p.box(-a, a, -.05, 0, -.10, 0, STONE, skip="B", lod=FINE, bevel=0, fall=.01); p.quad((-a, -.05, -.10), (a, -.05, -.10), (a, -.05, 0), (-a, -.05, 0), STONE, lod=(1,))


def tiled(b, ring, z, pitch, walls, tint, out=.34, x0=None, gables=()):
    """Hipped tile roof whose tiles end at `ring`, z; round it a flat metal gutter, `out` wide, that the aerials show as a pale line. x0: the end of a roof that runs into another
    one: soffit and gutter only beyond it."""
    r = b.roof(ring, z=z, pitch=pitch, gables=gables, mat=TILES, tint=tint, tiles=False, caps=False); box_ = Profile(0, -.13).to(out - .05, -.13).to(out, -.002)
    if x0 is None: r.eaves(walls, mat="paint_cream", fascia=box_, fascia_mat=UMBER); path = r.rim()
    else: path = eaves_part(b, r, walls, x0, box_)
    b.sweep(path, Profile(out, -.002).to(0, -.02), "aluminium", closed=x0 is None, min_out=(0, 0, 0), lod=MID); L = r.lines()
    for k, dt in (("ridge", -40), ("hip", 70)):                # ridge tiles as one strip; those on the hips are paler than the field
        for a, c in L[k]:
            a, c = np.array(a), np.array(c); d = (c - a) / np.linalg.norm(c - a); e = np.cross(d, [0, 0, 1.0]); e /= np.linalg.norm(e); up = np.cross(e, d); q = lambda p, s_, h: p + e * s_ + up * h
            for s0, h0, s1, h1 in ((.20, -.06, .07, .075), (.07, .075, -.07, .075), (-.07, .075, -.20, -.06)): b.quad(q(a, s0, h0), q(c, s0, h0), q(c, s1, h1), q(a, s1, h1), TILES, tint=tint + dt, lod=MID)
    return r


def front_wing(b):
    w = run(b, [(53.22, -16.6), (9.0, -16.6), (9.0, -28.9), (115.0, -28.9), (115.0, -16.6), (71.5, -16.6)], 32.0, mat=WHITE, closed=False, name="front wing")
    r = tiled(b, [(7.3, -30.35), (116.25, -30.35), (116.25, -15.1), (7.3, -15.1)], 32.2, 20.75, w, TF)
    for l, t in ((0, 1.1), (1, 2.2)): r.rafters(w, step=t, w=.24, h=.24, mat="paint_umber", inset=.12, tail="square", edges=[1, 2, 3], lod=(l,))
    # vent of the attic across the south hip: a green copper face under a dark ledge (euhtower/005; from above a dark slot, .7 by 5.2 m)
    zs = lambda x: 32.2 + (116.25 - x) * np.tan(np.radians(20.75)); x0, x1, y0, y1, t = 113.25, 113.95, -25.25, -20.05, zs(113.25) + .012; b.quad((x0, y0, t), (x1, y0, t), (x1, y1, t), (x0, y1, t), "copper_dark", tint=20); b.quad((x1, y0, zs(x1) - .02), (x1, y1, zs(x1) - .02), (x1, y1, t), (x1, y0, t), "roof_copper", lod=MID)
    for y in (y0, y1): e = [(x1, y, zs(x1) - .02), (x1, y, t), (x0, y, t)]; b.poly(e if y == y0 else e[::-1], "roof_copper", lod=MID)
    n, s = w[0], w[4]; w.band(23.28, P.belt(.56, .09), STONE, sides=[w[0], w[1], w[4], w[3]])
    [g.grid(k, z, us, rooms=1) for g, us, zs in ((n, [53.22 - x for x in N_US], ROWS), (s, [115.0 - x for x in S_US], ROWS[1:])) for k, z in ((PLAIN, [v for v in zs if v < 20]), (REAR, [v for v in zs if v > 20]))]; sills(n, [53.22 - x for x in N_US], ROWS); sills(s, [115.0 - x for x in S_US], ROWS[1:]); s.grid(Panel(.55, 2.1, WHITE, .09), [z + .44 for z in ROWS[1:]], [115.0 - x for x in (96.57, 101.84)])
    for x in (9.0, 13.65):                                    # corner stones on both sides of the last windows
        with n.on(53.22 - x, 11.2) as p:
            t = [(.40 if i % 2 else .26, z) for i in range(52) for z in (i * .4, i * .4 + .4)]; p.poly([((.03 if x < 10 else a / 2), -.025, z) for a, z in t] + [((-a if x < 10 else -a / 2), -.025, z) for a, z in t[::-1]], STONE, lod=FINE)
    # south end and its corner: smooth white piers from the belt to the frieze, wide windows between them on the fifth floor, walled-up fields below
    d = w[3]; us = (3.03, 6.66, 10.29); d.row(WIDE, 28.0, us, rooms=1); [d.row(Panel(2.45, 2.62, WHITE, .07), z, us) for z in (23.9, 19.85)]; d.row(Panel(2.45, 2.62, WHITE, .07), 15.8, us)
    for g, u0, u1 in ((d, 0, 1.2), (d, 4.2, 5.12), (d, 7.84, 8.8), (d, 11.45, 12.3), (s, 0, .83), (s, 4.06, 4.79)):
        with g.on((u0 + u1) / 2, 23.84) as p: a = (u1 - u0) / 2; p.box(-a, a, -.09, .02, 0, 7.42, WHITE, skip="BD", lod=MID, tint=140); p.box(-a - .05, a + .05, -.14, .02, 0, .22, WHITE, skip="BD", lod=FINE, tint=140); p.box(-a - .05, a + .05, -.14, .02, 6.95, 7.42, WHITE, skip="B", lod=FINE, tint=140)
    w.band(31.26, P.band(.10, .42), WHITE, sides=[w[4], w[3]], tint=140)
    with s.on(115.0 - 99.26, 28.0) as p: a = np.radians(np.linspace(0, 180, 11)); q = [(1.28, 0)] + [(1.28 * np.cos(t), 2.1 + 1.28 * np.sin(t)) for t in a] + [(-1.28, 0)]; p.surround(q, P.flat(.07, .035), WHITE, lod=FINE)     # the outline of the arched window that was here
    # the back over the flat roofs: columns and storeys as the aerial of 2025 shows them; the top row stands in the shade of the eave
    k = w[2]; k.grid(REAR, ROWS[2:], [x - 9 for x in (11.2, 15.9, 19.4, 23.0, 27.0, 31.0, 35.0, 39.0, 42.3, 45.7)], rooms=1); k.grid(REAR, ROWS, [x - 9 for x in (88.3, 91.3, 94.3, 100.3, 103.5)], rooms=1); k.grid(REAR, ROWS[3:], [x - 9 for x in (79.3, 85.2, 113.6)], rooms=1); w.band(23.28, P.belt(.56, .09), STONE, sides=[k], lod=MID)
    # stair tower at the north end: an L in plan, its short arm goes through the hip; blank white walls
    st = flat(b, [(5.35, -28.8), (9.02, -28.8), (9.02, -24.5), (10.7, -24.5), (10.7, -21.65), (5.35, -21.65)], 34.6, WHITE, TPO, name="north stair", rim=.38, rtint=90); st[5].put(Door(1.0, 2.2, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", kind="exit", use="stair"), 3.55, 6.87); st[0].put(Window(.9, 1.2, Fixed(1, 1), depth=.12, frame=.06, use="stair"), 2.5, 16.5)
    # in the slope toward the back: two white tank rooms and the head of the lifts under its own small tile roof, lit from behind; south of the ridge the brown-edged heads of the other lifts
    flat(b, rect(28.3, 46.74, -29.4, -23.4), 34.93, WHITE, TPO, z0=32.3, rim=.28, name="tank room", rtint=67); flat(b, rect(61.6, 72.0, -29.15, -23.2), 35.03, WHITE, TAN, z0=32.3, rim=.33, name="tank room south", rtint=0, edge=UMBER)
    lh = run(b, rect(46.74, 53.72, -29.33, -23.68), 40.4, z0=32.0, mat=WHITE, name="lift head north", shadow=False); r = b.roof(rect(46.59, 53.87, -29.48, -23.53), z=40.45, pitch=18.7, mat=TILES, tint=TF, tiles=False, caps=False); r.eaves(lh, slope=False, mat="paint_cream", drop=.16, fascia_mat="paint_cream")
    for z in (34.5, 37.6): lh[0].put(Window(.95, 2.0, S11, depth=.10, frame=.07, mat=FRAME, use="stair"), 50.1 - 46.74, z)
    c = flat(b, rect(69.6, 77.0, -34.5, -28.0), 35.46, WHITE, TAN, z0=20, rim=.22, name="lift head south", edge=UMBER, rtint=0); c[0].put(Panel(1.1, 2.4, "louver", .06), 1.8, 30.9)
    flat(b, [(115.3, -32.2), (128.3, -32.2), (128.3, -29.5), (121.7, -29.5), (121.7, -24.5), (115.3, -24.5)], 10.97, WHITE, MEMB, z0=1.1, rim=.25, name="low piece")


HOOD = Profile(0, 0).to(.10, .08).to(.20, .10).to(.24, .20).to(0, .22)


def hood_strips(f, u, kind):
    """Pilaster strips with small consoles that carry the hood of a fifth-floor window. 24 m up: no eased edges."""
    with f.on(u, 24.1) as p:
        for s in (-1, 1): a, c = sorted((s * .59, s * .865)); x = s * .72; p.box(a, c, -.06, .02, 0, 2.62, STONE, skip="BD", lod=FINE, bevel=0); p.quad((a, -.06, 0), (c, -.06, 0), (c, -.06, 2.62), (a, -.06, 2.62), STONE, lod=(1,)); p.box(x - .10, x + .10, -.24, .02, 2.62, 3.0, STONE, skip="BD", lod=FINE, bevel=0)
        p.box(-.72, .72, -.045, .02, 2.45, 3.03, STONE, skip="BD", lod=FINE, bevel=0); q = [(-1.2, 3.17), (1.2, 3.17), (1.2, 3.30), (0, 3.95), (-1.2, 3.30)] if kind == "tri" else [(-1.2, 3.17), (1.2, 3.17), (1.2, 3.34), (.62, 3.80), (0, 3.95), (-.62, 3.80), (-1.2, 3.34)]
        p.plate(q, .36, STONE, lod=(1,))
        with p.at(0, -.012, 3.03) as o: o.pediment(1.96, .50, STONE, profile=HOOD, kind="tri" if kind == "tri" else "segment", lod=FINE)


def blocks(f, u, balusters=True):
    """Blocked surround of a ground-floor window: wide and narrow stones, key block with a cap. balusters: not on the north side, over the roof of the low building."""
    with f.on(u, 0) as p:
        for s in (-1, 1):
            for z0, z1, w in ((11.97, 12.49, .70), (12.49, 13.0, .36), (13.0, 13.49, .70), (13.49, 14.0, .36), (14.0, 14.49, .70)): a, c = sorted((s * .53, s * (.525 + w))); p.box(a, c, -.07, .02, z0 + .008, z1 - .008, STONE, skip="B", lod=FINE); p.quad((a, -.07, z0 + .02), (c, -.07, z0 + .02), (c, -.07, z1 - .02), (a, -.07, z1 - .02), STONE, lod=(1,))
        p.plate([(-.40, 14.44), (.40, 14.44), (.60, 15.36), (-.60, 15.36)], .13, STONE, lod=MID); p.box(-.66, .66, -.24, .02, 15.36, 15.46, STONE, skip="B", lod=MID); p.box(-.72, .72, -.32, .02, 15.46, 15.56, STONE, skip="B", lod=FINE)
        for x in np.linspace(-.42, .42, 4) if balusters else ():                   # balusters in the panel below
            with p.at(x, .02, 11.03) as q: q.revolve(Profile(.075, 0).to(.04, .14).to(.085, .34).to(.04, .60).to(.075, .74), STONE, n=(5, 0, 0), arc=(170, 370), caps=False)


def centre(b):
    """Centre block of 1945: grey stucco between strips of limestone, five window columns, balustrade with a crest."""
    w = run(b, [(71.5, -16.6), (71.5, -1.1), (53.22, -1.1), (53.22, -16.6)], 31.75, mat=STUCCO, closed=False, name="centre block"); so, f, no = w; M = 9.14; level(b, rect(53.22, 71.5, -16.6, -1.1), 31.11, DARK, tint=90); b.poly([(53.22, -16.6, 31.75), (54.0, -16.6, 31.75), (54.0, -1.88, 31.75), (70.72, -1.88, 31.75), (70.72, -16.6, 31.75), (71.5, -16.6, 31.75), (71.5, -1.1, 31.75), (53.22, -1.1, 31.75)], "cast_stone")
    for q, r in (((54.0, -16.6), (54.0, -1.88)), ((54.0, -1.88), (70.72, -1.88)), ((70.72, -1.88), (70.72, -16.6))): b.quad((*q, 31.11), (*r, 31.11), (*r, 31.75), (*q, 31.75), "cast_stone", lod=MID)
    w.zone(-9, 11.97, LIME); w.zone(30.6, 31.75, STONE)
    sa = Sash(4, 4, 4, stile=.055, rail=.05, muntin=.034); surr = lambda x: (P.flat(x, .055), STONE)
    G = Window(1.05, 2.47, sa, depth=.09, frame=.085, mat=FRAME); T3 = Window(1.1, 2.46, sa, depth=.09, frame=.085, mat=FRAME, surround=surr(.26)); T4 = Window(1.15, 2.48, sa, depth=.09, frame=.085, mat=FRAME); T4M = Window(1.15, 2.48, sa, depth=.09, frame=.085, mat=FRAME, surround=surr(.27))
    T5 = Window(1.15, 2.37, sa, depth=.09, frame=.085, mat=FRAME); T6 = Window(1.08, 1.86, Sash(4, 3, 3, stile=.055, rail=.05, muntin=.034), depth=.09, frame=.085, mat=FRAME)
    for g, us, mid in ((f, [M - 6.5, M - 3.56, M, M + 3.56, M + 6.5], True), (so, [12.99, 10.19, 7.4, 4.6, 1.8], False), (no, [2.51, 5.31, 8.1, 10.9, 13.7], False)):
        for i, u in enumerate(us):
            if mid and i == 2: pass
            elif g is not so:
                g.put(Panel(1.12, .80, STONE, .16), u, 11.0); g.put(G, u, 11.97, use="library"); blocks(g, u, mid)
            g.put(T3, u, 16.13, use="library"); g.put(T4M if mid and i == 2 else T4, u, 20.09, use="library"); g.put(T5, u, 24.1, use="library"); g.put(T6, u, 28.04, use="library"); sills(g, [u], (16.13, 20.09, 28.04), 1.15); hood_strips(g, u, ("seg", "tri")[i % 2 if mid else (i + 1) % 2])
    # strips of limestone at the corners, belts, cornice
    for g, a, c, wr in ((f, 0, 1.1, (1.1, 0)), (f, 2 * M - 1.1, 2 * M, (0, 1.1))): g.pier(a, c, 11.97, 30.6, .06, wrap=wr, mat=LIME, name="corner strip")
    w.band(10.70, Profile(0, 0).to(.20, .02).to(.29, .09).to(.31, .16).to(.28, .25).to(.20, .30).to(0, .31), STONE); w.band(11.87, P.band(.05, .10), STONE); w.band(23.33, P.belt(.50, .17), STONE); w.band(23.83, P.band(.05, .27), STONE)
    w.band(30.96, Profile().by(.05).by(0, .08).cyma(.09, .12, True).by(.30).by(0, .22).cyma(.08, .20).by(0, .05).to(0, .79), STONE)
    path = [(71.5, -15.5), (71.5, -1.1), (53.22, -1.1), (53.22, -15.5)]; b.dentils(path, STONE, w=.17, h=.17, d=.26, step=.44, z=31.02, out=.12)
    with f.on(M, 30.66) as p: p.letters("EMORY UNIVERSITY HOSPITAL", .26, "sign_dark", raised=0, y=-.006, width=9.6)
    # balustrade and crest
    c = [(71.0, -15.4), (71.0, -1.6), (53.72, -1.6), (53.72, -15.4)]; zb = 31.75
    for (x0, y0), (x1, y1) in zip(c[:-1], c[1:]):
        L = np.hypot(x1 - x0, y1 - y0); rot = float(np.degrees(np.arctan2(y1 - y0, x1 - x0)))
        with b.at(x0, y0, zb, rot=rot) as p:
            p.box(0, L, -.17, .17, 0, .42, "cast_stone", skip="D", lod=MID); p.box(0, L, -.16, .16, 1.50, 1.70, "cast_stone", lod=MID); p.box(0, L, -.05, .05, .42, 1.50, "cast_stone", skip="DTLR", tint=96, lod=(1,)); p.box(0, L, -.16, .16, 0, 1.70, "cast_stone", skip="D", tint=112, lod=FAR)
            front = L > 16; piers = [.02, 4.05, L / 2 - 1.98, L / 2 + 1.98, L - 4.05, L - .02] if front else [L / 3, 2 * L / 3]
            for x in piers: p.box(x - (.5 if x < 1 or x > L - 1 else .28), x + (.5 if x < 1 or x > L - 1 else .28), -.24, .24, 0, 1.78, "cast_stone", skip="D", lod=MID)
            for x in np.arange(.75, L - .7, .36):
                if min(abs(x - q) for q in piers) < .42 or (front and abs(x - L / 2) < 2): continue
                with p.at(x, 0, .42) as q: q.revolve(Profile(.10, 0).to(.115, .36).to(.055, 1.08), "cast_stone", n=(5, 0, 0), caps=False)
    with b.at(62.36, -1.6, zb, rot=180) as p:
        p.box(-1.9, 1.9, -.28, .28, .3, 2.05, "cast_stone", skip="D"); p.box(-2.05, 2.05, -.36, .34, 2.05, 2.17, "cast_stone")
        t = np.radians(np.linspace(0, 180, 11)); top = [(-1.45, 2.17), (1.45, 2.17), (1.2, 2.42)] + [(.85 * np.cos(a), 2.42 + .42 * np.sin(a)) for a in t] + [(-1.2, 2.42)]
        with p.at(y=.14) as q: q.plate(top, .30, "cast_stone")
        with p.at(y=-.14, rot=180) as q: q.plate(top, .02, "cast_stone")
        for x, z in ((-1.68, 2.17), (1.68, 2.17), (0, 2.84)):
            with p.at(x, 0, z, lod=FINE) as q: q.urn(.46, "cast_stone", kind="ball")
            p.box(x - .13, x + .13, -.13, .13, z, z + .42, "cast_stone", skip="D", lod=(1,))
    entrance_street(b, f, M)


def entrance_street(b, f, M):
    """Round arch between two free columns under a broken pediment, eleven steps up from the terrace. Sizes from euh/023, 4 cm to a pixel."""
    field = f.pier(M - 1.95, M + 1.95, 11.0, 15.0, .05, mat=STONE, name="field of the entrance").front_side; field.put(Void(2.3, 3.55, shape="round", depth=.05, passage=False), field.L / 2, 11.0)
    n = f.recess(Void(2.3, 3.55, shape="round", depth=1.75), M, 11.0, mat=STONE)
    n.put(Door(1.86, 2.22, leaves=2, leaf=Leaf("gp", (.50,), stile=.12, muntins=(3, 3), handle="pull"), mat="paint_cream", depth=.10, use="lobby"), n.L / 2, 11.0); n.put(Window(1.86, .95, shape="round", fan=Fan(rings=((.36, .03), (.68, .03)), spokes=((.36, 1, 6, None),)), frame=.07, mat="paint_cream", depth=.10), n.L / 2, 13.32, use="lobby")
    arc = lambda r, a0, a1, k, zc=13.4: [(r * np.cos(a), zc + r * np.sin(a)) for a in np.radians(np.linspace(a0, a1, k))]; CORN = Profile(0, 0).to(.05, .02).to(.09, .12).to(.11, .20).to(.27, .22).to(.29, .33).to(.36, .42).to(.36, .47).to(0, .47)
    with b.at(62.36, -1.15, 0, rot=180) as p:
        with p.at(y=-.10) as q: q.surround(arc(1.15, 0, 180, 17), P.architrave(.30, .06), STONE); [q.box(s * 1.31 - .155, s * 1.31 + .155, -.04, .02, 11.0, 13.22, STONE, skip="BD", lod=FINE) for s in (-1, 1)]
        for s in (-1, 1): p.box(s * 1.31 - .22, s * 1.31 + .22, -.19, .02, 13.22, 13.44, STONE, skip="B", lod=MID)
        p.plate([(-.20, 14.52), (.20, 14.52), (.27, 15.0), (-.27, 15.0)], .24, STONE, lod=MID)
        for x in (-.13, 0, .13): p.box(x - .035, x + .035, -.275, -.2, 14.58, 14.96, STONE, skip="B", lod=FINE, bevel=0)
        for s in (-1, 1): q = [(s * .29, 14.53), (s * .62, 14.42), (s * .80, 15.0), (s * .36, 15.0)]; p.plate(q if s > 0 else q[::-1], .06, STONE, lod=FINE)
        for s in (-1, 1):                                     # drum pedestals, columns, white railings on the drums
            with p.at(s * 1.77, -.80) as q:
                q.revolve(Profile(.74, 8.7).to(.74, 9.72).to(.82, 9.76).to(.82, 9.92).to(.76, 9.98).to(0, 9.98), STONE, n=(24, 12, 6), arc=(180, 360), caps=False); q.collide_box(-.74, .74, -.74, .8, 8.8, 10.9)
                for x in (-1, 1): e = [(x * .74, 0, 8.7), (x * .74, .8, 8.7), (x * .74, .8, 9.98), (x * .74, 0, 9.98)]; q.poly(e if x > 0 else e[::-1], STONE)
                q.quad((-.8, 0, 9.98), (.8, 0, 9.98), (.8, .8, 9.98), (-.8, .8, 9.98), STONE)
                with q.at(z=9.98, lod=MID) as c: c.column(.29, 4.92, "tuscan", STONE, n=(16, 8, 0))
                with q.at(z=9.98) as c: c.box(-.29, .29, -.29, .29, 0, 4.92, STONE, skip="DTB", lod=FAR)
                t = np.radians(np.linspace(180, 360, 9)); rail = [(-.68, .7, 9.98)] + [(.68 * np.cos(a), .68 * np.sin(a), 9.98) for a in t] + [(.68, .7, 9.98)]
                with q.at(lod=FINE) as c: c.handrail(rail, h=.95, mat=FRAME, kind="pickets", post=9, spacing=.11)
                for u, v in zip(rail[:-1:2], rail[2::2]):
                    for g, h in ((u, v), (v, u)): [q.quad((*g[:2], z0), (*h[:2], z0), (*h[:2], z1), (*g[:2], z1), FRAME, lod=(1,)) for z0, z1 in ((10.05, 10.09), (10.88, 10.93))]
                q.box(-.37, .37, -.37, .80, 14.9, 15.2, STONE, skip="B", lod=MID); q.sweep([(-.37, .80), (-.37, -.37), (.37, -.37), (.37, .80)], CORN, STONE, z=15.2, tol=(0, .06, .3), lod=MID); q.quad((-.7, -.7, 15.668), (.7, -.7, 15.668), (.7, .80, 15.668), (-.7, .80, 15.668), STONE)
        p.box(-1.4, 1.4, -.22, .02, 14.98, 15.2, STONE, skip="B"); p.sweep([(-1.3, -.12), (1.3, -.12)], CORN, STONE, z=15.2, caps=False, tol=(0, .06, .3)); p.dentils([(-1.35, -.22), (1.35, -.22)], STONE, w=.06, h=.08, d=.05, step=.11, z=15.10)
        crown = Profile(0, 0).to(0, .72).to(.08, .74).to(.10, .92).to(.22, .96).to(.26, 1.12).to(.34, 1.16).to(.34, 0)
        for s in (-1, 1):                                     # halves of the segmental pediment: circle of 2.92 m, cut off 1.09 m from the axis
            t = arc(2.58, 31, 67, 9, 14.16) if s > 0 else arc(2.58, 113, 149, 9, 14.16); p.sweep([(x, 0, z) for x, z in t], crown, STONE, up=(0, -1, 0), cut=((1, 0, 0), (1, 0, 0)), lod=ALL, path_tol=(0, .03, .2))
            i = [(x, z) for x, z in (t if s > 0 else t[::-1]) if z > 15.7]; q = [(1.05, 15.66), (2.13, 15.66)] + [(abs(x), z + .02) for x, z in i]; p.plate(q if s > 0 else [(-x, z) for x, z in q][::-1], .62, STONE, lod=MID)
        p.box(-1.13, 1.13, -.42, .02, 15.66, 16.12, STONE, skip="B"); p.box(-.86, .86, -.45, -.40, 15.73, 16.03, STONE, skip="B", lod=FINE, tint=112)
        with p.at(y=-.452) as q: q.letters("MCMXLV", .19, "sign_dark", z=15.79, width=1.25)
        # window over the door: pilasters with consoles, frieze with letters, pediment
        for s in (-1, 1): p.box(s * .97 - .11, s * .97 + .11, -.13, .02, 16.12, 18.70, STONE, skip="BD", lod=MID); p.box(s * .97 - .09, s * .97 + .09, -.26, .02, 18.70, 19.15, STONE, skip="BD", lod=FINE)
        p.box(-.86, .86, -.08, .02, 18.86, 19.18, STONE, skip="B", lod=MID); p.plate([(-1.40, 19.15), (1.40, 19.15), (1.40, 19.42), (0, 20.05), (-1.40, 19.42)], .36, STONE, lod=COARSE)
        with p.at(0, 0, 19.15) as q: q.pediment(2.3, .62, STONE, profile=HOOD, lod=FINE)
        with p.at(y=-.082) as q: q.letters("WHITEHEAD", .12, "sign_dark", z=19.03); q.letters("MEMORIAL", .12, "sign_dark", z=18.88)
        with p.at(0, .85, 13.05, lod=MID) as q: q.revolve(Profile(.02, 0).to(.15, .02).to(.15, .06).to(.13, .06).to(.13, .50), "lamp_amber", n=(8, 6, 4), caps=False); q.revolve(Profile(.17, .50).to(.17, .54).to(.09, .62).to(.012, .66).to(.012, 1.4), "bronze_dark", n=(8, 6, 0)); [q.bar([(.137 * np.cos(a), .137 * np.sin(a), .02), (.137 * np.cos(a), .137 * np.sin(a), .52)], .014, .014, "bronze_dark", caps=False, lod=FINE) for a in np.radians(np.arange(22.5, 360, 45))]; q.mark("light", 0, 0, .3, light="lantern")
        # steps: seven between the drums, four wide ones in front; one white rail in the middle
        rise = (11.0 - 9.325) / 11
        with p.at(0, 1.70, 11.006) as q: q.steps(2.06, 7, rise, .28, "step_granite", landing=1.82, below=.2)
        with p.at(0, -1.80, 11.0 - 7 * rise) as q: q.steps(4.0, 4, rise, .32, "step_granite", landing=.30, below=.35)
        for s in (-1, 1): p.box(s * 1.03, s * 2.0, -1.80, -.85, 9.1, 11.0 - 7 * rise, "step_granite", skip="DB", lod=MID, collide=True)   # the landing goes on to the drums
        q0 = [(0, -.16, 11.0), (0, -1.84, 11 - 6 * rise), (0, -3.10, 9.33)]; p.handrail(q0, h=.92, mat=FRAME, kind="pickets", post=9, spacing=.12)
        p.collide_quad((-1.02, -3.2, 9.32), (1.02, -3.2, 9.32), (1.02, -.12, 11.0), (-1.02, -.12, 11.0)); p.collide_quad((-1.02, -.12, 11.0), (1.02, -.12, 11.0), (1.02, 1.70, 11.0), (-1.02, 1.70, 11.0))


def terrace_street(b):
    """Low building in front of the north wing: grey wall behind the hedge, dark roof with three glass boxes (in the roof file)."""
    r = [(5.6, -16.6), (52.4, -16.6), (52.4, 0), (50.3, 0), (50.3, 4.6), (36, 4.6), (36, 2.9), (1.85, 2.9), (1.85, -13.6), (5.6, -13.6)]; w = flat(b, r, 10.5, "concrete_smooth", TAN, rim=.14, name="street terrace", rtint=10)
    for f in (w[6], w[4]): f.row(Window(1.5, .8, Louver(.1), depth=.12, mat="aluminium"), 9.2 if f is w[4] else 8.7, f.sym(3.2, 9.6) if f.L > 25 else f.sym(4.2))
    f = w[7]; f.put(Door(1.9, 2.3, leaves=2, leaf=Leaf("p", ()), mat="paint_grey", kind="service", use="stair"), 4.6, 7.2)


# ---------------------------------------------------------------- behind the front: courts and flat roofs
def eaves_part(b, r, walls, x0, box_, drop=.10):
    """Soffit and gutter of a roof whose end is buried in another one: only what lies beyond x0. Carries the walls like Roof.eaves(); returns the line of the gutter."""
    from shapely.geometry import Polygon, box
    gap = r.wall_gap(walls).intersection(box(x0, -500, 500, 500))
    for f in r.facets:
        g = Polygon(f["ring"]).intersection(gap)
        for q in getattr(g, "geoms", [g]):
            if q.geom_type != "Polygon" or q.area < 1e-3: continue
            c = np.array(q.exterior.coords)[:-1]; c = c if q.exterior.is_ccw else c[::-1]; b.poly(np.c_[c, r._under(f, c, drop)][::-1], "paint_cream")
    (ax, ay), (bx, by) = r.ring[0], r.ring[2]; path = [(x0, ay, r.z), (bx, ay, r.z), (bx, by, r.z), (x0, by, r.z)]; b.sweep(path, box_, UMBER, min_out=(0, 0, 0), tol=(0, .02, .1)); r._drop, r._slope = drop, True; r.carry(walls, drop); return path


CONC, CT = "concrete_beige", 45                               # raw board-marked concrete of the 1970s, half as bright as the painted brick beside it
SEAMS = (4.75, 6.3, 8.75, 10.4, 12.85, 14.55, 17.0, 18.6, 21.05, 22.7, 25.1)     # its open joints, two to a storey of 4.08 m


def seams(f, u0=0, u1=None, lo=0.0, hi=99.0):
    """Joints between the concrete panels: dark lines that show from 200 m away."""
    for z in SEAMS:
        if lo < z < hi:
            with f.on(0, z - .035) as p: p.quad((u0, -.02, 0), (u1 or f.L, -.02, 0), (u1 or f.L, -.02, .07), (u0, -.02, .07), "concrete_mossy", lod=MID)


def rear(b):
    # the wing has two blocks, the roof of the narrower one runs into the hip of the other. Eaves and slopes from the laser (+-.05 m); the walls stand 1.85 m inside the outer edge of the
    # gutter, as on the front wing: the last laser hits under the eave, the storeys in the aerial of 2025 and in three oblique photographs of 2024 agree within .2 m
    w = run(b, [(52.7, -71.9), (93.8, -71.9), (93.8, -70.4), (117.2, -70.4), (117.2, -61.1), (93.8, -61.1), (93.8, -59.8), (52.7, -59.8)], 32.0, mat=WHITE, name="rear wing"); s1, _, s2, end, n2, _, n1, _ = w
    tiled(b, [(51.2, -73.4), (94.4, -73.4), (94.4, -58.05), (51.2, -58.05)], 32.2, 20.85, w, TB); tiled(b, [(88, -71.95), (118.75, -71.95), (118.75, -59.5), (88, -59.5)], 32.2, 20.45, w, TB, .30, 94.4, [3])
    s1.grid(REAR, ROWS[2:], [x - 52.7 for x in (74.3, 77.1, 81.0, 84.4, 91.2)], rooms=1); s1.row(REAR, ROWS[1], [x - 52.7 for x in (77.1, 81.0, 84.4, 87.8)], rooms=1); s1.row(REAR, ROWS[0], [x - 52.7 for x in (81.0, 84.4, 87.8)], rooms=1); [s1.put(REAR, 87.8 - 52.7, z) for z in (ROWS[2], ROWS[4])]
    s2.grid(REAR, ROWS[2:], [x - 93.8 for x in (97.0, 101.4, 103.5, 108.0)], rooms=1)
    n1.row(REAR, ROWS[4], [93.8 - x for x in (91.75, 88.63, 85.45, 82.35, 79.2)], rooms=1); n1.row(SHUT, ROWS[3], [93.8 - x for x in (88.63, 85.45, 82.35, 79.5)]); n1.put(Panel(1.3, 1.4, "louver", .06), 93.8 - 91.75, 20.8); n1.put(Door(1.0, 2.1, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", kind="exit", use="stair"), 93.8 - 88.7, 19.42)
    n2.row(REAR, ROWS[4], [117.2 - x for x in (108.1, 103.65, 99.25, 97.15)], rooms=1); n2.put(Window(.6, 2.3, S11, depth=.10, frame=.07, mat=FRAME, use="office"), 117.2 - 105.85, ROWS[4] + .1); n2.put(REAR, 117.2 - 99.25, ROWS[3]); n2.row(SHUT, ROWS[3], [117.2 - 108.1, 117.2 - 97.15])
    w.band(23.28, P.belt(.5, .08), STONE, sides=[s1, s2, end, n1, n2]); [end.put(REAR, u, z) for u in (2.2, 4.65, 7.1) for z in ROWS[1:]]
    end.put(Door(1.0, 2.2, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", kind="exit", use="stair"), 3.0, 7.24)
    # the north-west corner: raw concrete with ribbons of dark glass in the joints between its parts (studentcenter/138), white brick only from x 50 on
    old = dict(mat=CONC, tint=CT, edge="concrete_cast"); glass = lambda w: Window(w, 1.6, Fixed(2, 1, stile=.06), depth=.22, frame=.05, mat="bronze_dark", glass="glass_dark", use="office")
    m1 = flat(b, [(8.95, -61.6), (34.0, -61.6), (34.0, -33.5), (8.95, -33.5), (8.95, -48.4), (6.85, -48.4), (6.85, -57.0), (8.95, -57.0)], 26.25, rtint=20, **old); flat(b, rect(9.0, 50.0, -33.5, -28.9), 19.35); flat(b, rect(34.0, 50.0, -61.6, -33.5), 23.3, rtint=40, **old)
    lane = flat(b, [(8.2, -67.4), (12.2, -67.4), (12.2, -72.3), (41.8, -72.3), (41.8, -61.6), (8.2, -61.6)], 23.3, rtint=60, **old); br = [(1.0, -69.7), (5.7, -69.7), (5.7, -67.4), (8.2, -67.4), (8.2, -61.6), (1.0, -61.6)]; k = flat(b, br, 23.3, rtint=60, z0=6.0, name="block over the lane", **old); level(b, br, 6.0, CONC, down=True, tint=CT, lod=MID); [flat(b, r, z, METAL, z0=z0, rtint=198, tint=140) for r, z, z0 in ((rect(41.8, 50.8, -68.1, -60.1), 31.15, 23), (rect(41.8, 50.8, -72.3, -68.1), 27.15, 20))]     # the last two wear the grey panels of the tower
    [k[2].put(glass(2.36), 1.25, z) for z in (7.5, 11.5, 15.7, 19.75)]; [k[4].put(glass(1.9), .97, z) for z in (7.7, 11.65, 15.7, 19.85)]; [lane[2].put(glass(2.9), 3.2, z) for z in (11.75, 15.85, 19.85)]; b.box(12.6, 17.3, -73.0, -72.3, 14.2, 14.36, FRAME, skip="B", bevel=0, lod=MID)
    seams(k[0], lo=6.1, hi=23); seams(k[4], 2.1, lo=6.1, hi=23); seams(k[5], lo=6.1, hi=23); seams(lane[2], 0, 1.7, 11.5, 23); seams(m1[3], lo=7, hi=16.1); [seams(m1[i], lo=7) for i in (4, 5, 6)]; seams(m1[7], lo=23.7)
    m1[3].put(Curtain(10.4, 7.5, cols=8, rows=[.30, .54, .84], cap=(.07, .06), mat="bronze_dark", glass="glass_dark", spandrel=(1, 3), spandrel_mat="paint_charcoal", depth=.3, use="office"), 7.7, 16.35); m1[3].put(Door(1.0, 2.2, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", kind="exit", use="stair"), 11.5, 6.87); m1[3].row(Window(1.13, 1.6, S11, depth=.14, frame=.07, sill=dict(h=.1, out=.05, mat=STONE)), 8.2, [2.2, 6.0, 13.6], use="office")
    b.foot_ok(12, "emergency exit onto the flat roof of the low building", 8.9, -44.9, 2.5); b.foot_ok(12, "emergency exit onto the flat roof of the low building", 5.35, -25.2, 2.5)
    flat(b, [(60.15, -59.8), (69.9, -59.8), (69.9, -28.9), (50.0, -28.9), (50.0, -40.85), (58.1, -40.85), (58.1, -48.1), (60.15, -48.1)], 31.15, roof=TAN, rtint=145, z0=10); flat(b, rect(50.0, 58.1, -48.05, -40.65), 35.53, roof=TAN, z0=20, rim=.27, rtint=10); flat(b, rect(47.7, 56.5, -52.1, -48.1), 25.8, roof=TPO, rtint=150, z0=20); flat(b, [(50.0, -60.1), (52.7, -60.1), (52.7, -59.8), (60.15, -59.8), (60.15, -48.1), (56.5, -48.1), (56.5, -52.1), (50.0, -52.1)], 23.3, z0=10)
    flat(b, [(69.9, -59.8), (82.7, -59.8), (82.7, -37.0), (76.0, -37.0), (76.0, -34.5), (69.9, -34.5)], 27.15, roof=TPO, rtint=171, z0=10); flat(b, [(82.7, -59.8), (87.9, -59.8), (87.9, -37.15), (86.6, -37.15), (86.6, -28.9), (76.0, -28.9), (76.0, -37.0), (82.7, -37.0)], 20.3, roof=MEMB, rtint=225, z0=10)
    so = flat(b, [(87.9, -59.8), (93.8, -59.8), (93.8, -61.1), (107.6, -61.1), (107.6, -37.15), (87.9, -37.15)], 19.4, WHITE, TAN, z0=1.0, rtint=60); flat(b, rect(86.6, 107.6, -37.15, -28.9), 11.4, WHITE, TAN, rtint=40, z0=2.4); lo = flat(b, rect(107.6, 113.85, -50.7, -29.6), 10.7, WHITE, MEMB, rtint=224)
    so[3].grid(REAR, (12.2, 15.8), [3.7, 8.3, 12.9, 17.5, 21.3], rooms=1); lo[1].row(Window(1.13, 1.7, S11, depth=.14, frame=.07, sill=dict(h=.1, out=.05, mat=STONE)), 8.0, [3.6, 7.6, 17.6], use="office"); lo[1].put(Door(1.9, 2.9, leaves=2, leaf=Leaf("gp", (.6,)), transom=.6, mat=FRAME, depth=.15, use="lobby"), 12.7, 6.97)
    v = [(-50.6, 6.88), (-44.0, 6.88), (-40.2, 6.95), (-35.8, 7.0), (-31.0, 7.06)]     # service court at the south end: the drawn ground reaches it only at x 116
    for (y0, z0), (y1, z1) in zip(v[:-1], v[1:]): pad(b, [(113.8, y0, z0), (116.4, y0, z0), (116.4, y1, z1), (113.8, y1, z1)], "walk_concrete", down=1.2)
    flat(b, rect(107.6, 116.1, -57.6, -50.7), 8.35, WHITE, TAN, z0=-.4, rim=.2, rtint=0)
    lg = run(b, rect(107.0, 119.3, -76.2, -57.6), 6.86, z0=-.4, mat="concrete_smooth", name="low building south"); q = rect(107.0, 120.75, -76.6, -56.5); level(b, q, 7.22, TPO, tint=120)     # white roof that reaches beyond its walls
    for c, e in zip(q, q[1:] + q[:1]): b.quad((*c, 6.86), (*e, 6.86), (*e, 7.22), (*c, 7.22), FRAME)
    level(b, q, 6.86, "stucco_white", down=True)
    lg[1].put(Door(1.9, 2.3, leaves=2, leaf=Leaf("p", ()), mat="paint_grey", kind="service", use="stair"), 5.0, 1.52); lg[1].row(Window(1.5, .8, Louver(.1), depth=.12, mat="aluminium"), 5.2, [2.2, 8.4, 11.8, 15.2])
    flat(b, rect(69.5, 76.9, -59.75, -53.95), 35.46, roof=TAN, z0=27, rim=.22, name="lift head rear", edge=UMBER, rtint=0); flat(b, rect(62.2, 69.9, -65.5, -59.0), 35.06, roof=TAN, z0=31, rim=.25, name="tank room rear", rtint=0); flat(b, rect(-.3, 6.85, -54.7, -48.2), 11.3, WHITE, MEMB, rim=.28)
    b.box(61.9, 63.6, -62.7, -60.5, 34.0, 36.57, "concrete_mauve", skip="D", lod=MID, tint=60); flat(b, rect(60.45, 62.2, -61.3, -58.95), 34.05, WHITE, MEMB, z0=31, rim=.2, name="shed beside the tank room", inner=True)


def north_court(b):
    """Between the two hospitals: pavement level with the street, its edge with a stair down to a sunken court, behind the court a low building with a hipped tile roof and
    a flat one beside it. All heights and edges from the lidar; walls, stair rail, doors and windows are not on any photograph."""
    zp, zc = 6.98, 3.3; y0 = -15.15
    e = [(1.85, -5.6), (-3.0, -8.6), (-9.0, -10.2), (-14.6, -11.0)]; i = [(1.85, -10.0), (-3.0, -12.0), (-9.0, -13.0), (-14.4, -13.6)]; up = lambda x, y: (x, y, float(b.ground(x, y)) + .03); G = [up(*p) for p in e]
    for (p, q), (r, t) in zip(zip(G[:-1], G[1:]), zip(i[:-1], i[1:])): f = [p, q, (*t, zp), (*r, zp)]; b.poly(f, "walk_concrete", lod=COARSE); b.collide_quad(*f); s = np.linspace(0, 1, 5); v = [up(*(np.array(p[:2]) * (1 - k) + np.array(q[:2]) * k)) for k in s]; w = [(*(np.array(r) * (1 - k) + np.array(t) * k), zp) for k in s]; [b.poly([v[j], v[j + 1], w[j + 1], w[j]], "walk_concrete", lod=FINE) for j in range(4)]
    q = i + [(-14.1, y0 - .09), (.86, y0 - .09), (.86, -14.96), (5.6, -14.96), (5.6, -13.6), (1.85, -13.6)]; level(b, q, zp, "walk_concrete"); b.collide([(*c, zp) for c in q], [[0, 1, 9], [1, 5, 9], [1, 2, 5], [2, 4, 5], [2, 3, 4], [5, 6, 9], [6, 7, 9], [7, 8, 9]])
    b.paving.append(np.round(b.campus(np.array([(-8.6, -10.3), (-4.0, -9.1), (-4.0, -1.9), (-8.6, -3.4)])), 2).tolist())
    # bed with a kerb round the three trees between the pavement and the railing: the aerial of October 2025 shows leaves and soil there; the kerb is a guess
    x0, x1, v0, v1, zk = -13.4, -2.9, -14.75, -11.75, 7.42
    for r in ((x0, x1, v0, v0 + .2), (x0, x1, v1 - .2, v1), (x0, x0 + .2, v0 + .2, v1 - .2), (x1 - .2, x1, v0 + .2, v1 - .2)): b.box(*r, zp - .25, zk, "cast_stone", skip="D", collide=True)
    planting(b, rect(x0 + .2, x1 - .2, v0 + .2, v1 - .2), zk - .1, .14, tufts=22, seed=5)
    # sunken court, its walls and the stair along the wall
    c = [(-14.1, y0), (-12.6, -21.1), (-10.1, -21.1), (-1.9, -18.66), (-1.9, -20.2), (5.8, -20.2), (5.8, -14.9), (.8, -14.9), (.8, y0)]; b.pit(c, zc - .06); level(b, c, zc, "step_concrete", tint=112); b.collide([(*k, zc) for k in c], [[0, 1, 2], [0, 2, 3], [0, 3, 8], [3, 4, 5], [3, 5, 8], [5, 7, 8], [5, 6, 7]])
    w = run(b, [(-14.1, y0 - .09), (.86, y0 - .09), (.86, -14.96), (5.6, -14.96)], zp, zc - .4, mat="concrete_formed", closed=False, name="wall of the court", shadow=False, collide=False);    # 6 to 9 cm before the edge of the pit: the drawn ground has faces of its own there
    w.band(zp - .02, P.coping(.04, .12), "cast_stone", lod=MID)
    n, rise = 23, (zp - zc) / 23; run_ = .30; x = -.2; z = zp; y1 = y0 - 1.3; b.quad((x, y1, zc), (x, y0, zc), (x, y0, zp), (x, y1, zp), "concrete_formed", lod=MID)
    for m in (8, 8, 7):                                       # flights, the first step at the top
        z2 = z - rise * m
        with b.at(x, (y0 + y1) / 2 - .004, z, rot=-90, lod=MID) as p: p.steps(1.29, m, rise, run_, "step_concrete", landing=0, below=z2 - zc + .04, side_mat="concrete_formed")
        x -= run_ * m
        if m != 7: g, x1 = 1.35, x + run_; level(b, rect(x - g, x1, y1, y0), z2, "step_concrete", lod=MID); b.collide_quad((x - g, y1, z2), (x1, y1, z2), (x1, y0, z2), (x - g, y0, z2)); b.quad((x - g, y1, zc), (x1, y1, zc), (x1, y1, z2), (x - g, y1, z2), "concrete_formed", lod=MID); x -= g
        z = z2
    r1 = [(-.2, y1 + .06, zp)]; x, z = -.2, zp
    for m in (8, 8, 7): x -= run_ * m; z -= rise * m; r1 += [(x, y1 + .06, z)]; x -= 1.35 if m != 7 else 0; r1 += [(x, y1 + .06, z)] if m != 7 else []
    b.handrail(r1, h=.95, mat="paint_black", kind="pipe", rails=3, post=1.8, collide=True)
    b.handrail([(5.5, -14.82, zp + .1), (.88, -14.82, zp + .1)], h=1.05, mat="paint_black", kind="pipe", rails=3, post=1.9, collide=True); b.handrail([(-1.6, y0 + .1, zp + .1), (-14.0, y0 + .1, zp + .1)], h=1.05, mat="paint_black", kind="pipe", rails=3, post=1.9, collide=True)
    # the end toward Woodruff Memorial, under its eaves: the ground outside lies .5 to 2.8 m higher than the court. A retaining wall with a rail holds it (a guess, the laser sees only the two levels);
    # in the corner it runs aslant, for there the edge of the drawn ground does so too
    e = [(-10.1, -21.04, 3.95), (-12.53, -21.04, 4.2), (-13.876, -15.793, 6.2), (-12.94, -15.18, 6.6)]; o = [(-10.1, -21.35, 3.95), (-12.8, -21.35, 4.2), (-14.276, -15.637, 6.2), (-13.48, -15.12, 6.6)]
    for p, q, r, t in zip(e[:-1], e[1:], o[1:], o[:-1]): b.quad((*p[:2], zc - .4), (*q[:2], zc - .4), q, p, "concrete_formed"); b.quad(p, q, r, t, "cast_stone", lod=MID); b.quad((*r[:2], r[2] - .5), (*t[:2], t[2] - .5), t, r, "concrete_formed", lod=MID)
    b.handrail([(-13.25, -15.17, 6.55), (-14.08, -15.71, 6.2), (-12.7, -21.22, 4.2), (-10.3, -21.22, 3.95)], h=1.05, mat="paint_black", kind="pipe", rails=3, post=2.0, collide=True)
    # low building: turned by 16.6 degrees, ridge 9.95, eaves 8.06
    t, n = np.array([-.286, .958]), np.array([.958, .286]); o = np.array([-6.17, -19.3]); at = lambda s_, a_: tuple(o + n * a_ - t * s_)
    # its end wall stands .15 m before the edge of the pit, where the drawn ground has an upright face half a metre high: the panels of the door, 5 cm behind its leaf, must not reach that
    W4 = [at(30.0, -4.25), at(30.0, 4.25), at(.45, 4.25), at(.45, -4.25)]; w = run(b, W4, 7.93, z0=-.4, mat=WHITE, name="low building")
    r = b.roof([at(30.3, -4.73), at(30.3, 4.73), at(0, 4.73), at(0, -4.73)], z=8.06, pitch=22.35, gables=[0], mat=TILES, tint=TF, tiles=False, caps=False); r.eaves(w, slope=False, mat="paint_umber", drop=.14, fascia_mat="paint_umber"); f = w[2]
    f.put(Door(1.9, 2.9, leaves=2, leaf=Leaf("gp", (.6,)), transom=.6, mat=FRAME, depth=.05, use="lobby"), f.L / 2, zc + .02); f.row(Window(1.13, 2.0, S11, depth=.12, frame=.07, sill=dict(h=.1, out=.05, mat=STONE)), zc + 1.1, [1.2, 7.3], use="office")
    w[1].row(Window(1.13, .8, Fixed(1, 1), depth=.12, frame=.06), 7.02, [3 + 4 * k for k in range(7)], use="office")
    # flat part, L-shaped: its corner fills the space under the eave of the front wing. The walls stand .3 and .08 m before the edge of the drawn ground (the pit ends at y -20.2 and x 5.8)
    z, xw, yw, zt = 6.85, 5.72, -19.9, 7.1; cor, v = run(b, [(xw, -16.6), (xw, yw), (-1.6, yw)], zt, zc - .4, mat=WHITE, closed=False, name="flat part")
    level(b, [(-2.6, yw), at(29.6, 4.25), (8.95, -48.3), (8.95, -16.6), (xw, -16.6), (xw, yw)], z, MEMB); level(b, [(-1.6, yw - .25), (xw + .25, yw - .25), (xw + .25, -16.6), (xw, -16.6), (xw, yw), (-1.6, yw)], zt, "aluminium", lod=MID)
    b.quad((-1.6, yw - .25, z), (xw + .25, yw - .25, z), (xw + .25, yw - .25, zt), (-1.6, yw - .25, zt), WHITE, lod=FINE); b.quad((xw + .25, yw - .25, z), (xw + .25, -16.6, z), (xw + .25, -16.6, zt), (xw + .25, yw - .25, zt), WHITE, lod=FINE)
    b.collide([(-2.6, -20.2, z), (*at(29.6, 4.25), z), (8.95, -48.3, z), (8.95, -20.2, z)], [[0, 1, 2], [0, 2, 3]]); b.collide_quad((-1.6, -20.2, z), (xw, -20.2, z), (xw, yw, z), (-1.6, yw, z)); b.collide_quad((xw, -20.2, z), (8.95, -20.2, z), (8.95, -16.6, z), (xw, -16.6, z))
    v.put(Door(1.9, 2.3, leaves=2, leaf=Leaf("p", ()), mat="paint_grey", kind="service", depth=.12, use="stair"), 2.28, zc + .02); v.put(Window(1.13, 2.0, S11, depth=.12, frame=.07, sill=dict(h=.1, out=.05, mat=STONE)), 5.28, zc + 1.1, use="office")
    b.foot_ok(12, "the doors open into the sunken court, a stair leads up to the pavement of Clifton Road", -2, -19.5, 9.0)
    b.note("emory-university-hospital: the sunken court, the stair and the low building with the tile roof between the two hospitals are measured in the lidar; their walls, doors and windows are guesses.")


def build():
    b = Building("emory-university-hospital", "Emory University Hospital", osm=["way/61494982"], origin=(234.3, 233.1), angle=-63.83, floors=(2.6, 6.9, 11.0, 15.1, 19.1, 23.15, 27.0, 31.2, 35.2, 39.15, 43.1, 47.05)); b.paving = getattr(b, "paving", [])
    b.thrift = "far"; front_wing(b); centre(b); terrace_street(b); rear(b); north_court(b)
    b.note("emory-university-hospital: the backs of both wings are read from leaning aerials, window columns within .4 m. Guesses: their top row, which stands in the shade of the eaves, the south end of the rear wing, every storey below the flat roofs in the courts with its doors, and the low building in front of the north wing.")
    return b


if __name__ == "__main__": build().save(budget=(60300, 9000, 1800), check="--check" in sys.argv)
