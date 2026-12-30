"""Emory University Hospital, 1364 Clifton Road: wings of 1922, centre block of 1945, concrete block and west side of the 1970s to 2000s. Way 61494982, without the
glass gallery in front of the south wing and the bridge (hospital-gallery, clifton-skyway).

Frame: x along Clifton Road to the south-south-east, y toward the street, z height minus 280 m. The side toward the Quad looks to -y, the old front to +y.
MEASURED: roofs and outlines from the lidar of 2018; west side from euh/002, 018 and 022, Clifton Road from euh/023, 016 and the panorama 020 (cameras in
poses/emory-university-hospital.json, 0.7 to 1.7 px; points .02 to .15 m); ribbons, courts and roofs from the aerials of June 2024 (+-.5 m)."""
import os, sys
sys.path.insert(0, os.environ.get("EMORY_KIT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from kit import *
from _hsrb_parts import bed as planting
import numpy as np

W, COL, STONE, LIME, WHITE, RAW, GRAV, MEMB = "stucco_white", "concrete_white", "limestone", "limestone", "brick_white", "concrete_smooth", "roof_gravel", "roof_membrane"
METAL, FRAME, STUCCO = "metal_panel_light", "paint_white", "stucco_white"
S11 = Sash(1, 1, 1, stile=.055, rail=.05)


# ---------------------------------------------------------------- helpers
def level(b, pts, z, mat, down=False, **kw):
    """Flat polygon at height z that looks up, or down."""
    q = np.array(pts, float); x, y = q.T; up = (x * np.roll(y, -1) - np.roll(x, -1) * y).sum() > 0; b.poly([(*p, z) for p in (q if up != down else q[::-1])], mat, **kw)


rect = lambda x0, x1, y0, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
run = lambda b, *a, **k: b.walls(*a, thrift=True, **k)        # middle and far stage: closed walls with pictures of the windows


def mass(b, ring, top, mat=WHITE, roof=GRAV, z0=None, rim=.3, name=None, tint=None, rtint=None, inner=False):
    """Plain block with a flat roof at `top` and a low rim. inner: nobody walks there and it throws no shadow of its own."""
    q = np.array(ring, float); big = abs((q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]).sum()) / 2 > 110
    w = run(b, ring, top + rim, z0=z0, mat=mat, name=name or f"block {top}", tint=tint, shadow=big and not inner, collide=not inner); i = offset_ring(q, -.25); n = len(q); z = top + rim
    for a in range(n):
        c = (a + 1) % n; b.quad((*q[a], z), (*q[c], z), (*i[c], z), (*i[a], z), "aluminium", lod=FINE); b.quad((*i[c], top), (*i[a], top), (*i[a], z), (*i[c], z), mat, lod=FINE)
    level(b, i, top, roof, tint=rtint, lod=FINE); level(b, q, z, roof, tint=rtint, lod=COARSE); return w


def pad(b, ring, mat="step_concrete", down=.6):
    """A sloping piece of pavement with faces that reach into the ground; ring counter-clockwise, every corner with its height."""
    b.poly(ring, mat); b.collide_quad(*ring)
    for p, q in zip(ring, ring[1:] + ring[:1]): b.quad((*p[:2], p[2] - down), (*q[:2], q[2] - down), q, p, mat, lod=MID)


# ---------------------------------------------------------------- Clifton Road
WING = Window(1.13, 2.45, S11, depth=.10, frame=.085, mat=FRAME, sill=dict(h=.10, out=.05, ext=.06, mat=STONE), use="office")
N_US, S_US = (47.6, 43.7, 39.75, 35.85, 31.95, 27.95, 24.0, 20.1, 16.2, 11.3), (76.7, 79.7, 82.8, 85.8, 88.9, 91.9, 94.9, 99.7, 104.2, 106.4, 108.6, 112.7)
ROWS = (12.0, 16.05, 20.05, 24.1, 27.97)


def front_wing(b):
    w = run(b, [(53.22, -16.6), (9.0, -16.6), (9.0, -28.9), (115.0, -28.9), (115.0, -16.6), (71.5, -16.6)], 32.0, mat=WHITE, closed=False, name="front wing")
    r = b.roof([(7.3, -30.6), (116.7, -30.6), (116.7, -14.9), (7.3, -14.9)], z=32.2, pitch=20, mat="roof_tile", tint=100, tiles=False, caps=False)
    r.eaves(w, mat="paint_cream", fascia=P.gutter(.16, .12), fascia_mat="paint_umber", far_mat="paint_umber"); r.rafters(w, step=.9, w=.24, h=.24, mat="paint_umber", inset=.12, tail="square", edges=[1, 2, 3])
    n, s = w[0], w[4]; w.band(23.28, P.belt(.56, .09), STONE, sides=[w[0], w[1], w[4], w[3]])
    n.grid(WING, ROWS, [53.22 - x for x in N_US], rooms=1); s.grid(WING, ROWS[1:], [115.0 - x for x in S_US], rooms=1); s.put(WING, 115.0 - 73.8, ROWS[4])
    n.put(WING, 53.22 - 51.5, ROWS[4]); n.put(WING, 53.22 - 51.5, ROWS[3])
    for x in (9.0, 13.65):                                    # corner stones on both sides of the last windows
        with n.on(53.22 - x, 11.2) as p:
            for i in range(52):
                a = .40 if i % 2 else .26; p.box(-a if x < 10 else -a / 2, .03 if x < 10 else a / 2, -.03, .02, i * .4, i * .4 + .385, STONE, skip="BDT", bevel=0, lod=FINE)
    e = w[1]; e.grid(WING, ROWS[1:3], [8.6], rooms=1)
    d = w[3]; d.grid(WING, ROWS[3:], [3.2, 6.15, 9.1], rooms=1)
    k = w[2]; k.grid(WING, ROWS[1:], [81.5 + 3.9 * j - 9 for j in range(7)], rooms=1); k.grid(WING, ROWS[3:], [30.4 - 9 + 3.9 * j for j in range(4)], rooms=1)
    # stair block at the north end, white tanks and lift heads in the roof
    st = mass(b, rect(5.84, 9.02, -32.2, -25.4), 34.95, WHITE, MEMB, name="north stair", rim=.25); st[3].put(Door(1.0, 2.2, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", kind="exit", use="stair"), 3.4, 6.87)
    for z in (16.4, 20.4, 24.4): st[3].put(Window(.9, 1.6, S11, depth=.12, use="stair"), 3.4, z)
    b.box(5.84, 14.0, -25.4, -24.0, 32.0, 34.95, WHITE, skip=""); mass(b, rect(28.3, 46.74, -29.4, -23.4), 34.65, WHITE, MEMB, z0=32.3, rim=.25, name="tank room"); mass(b, rect(61.5, 70.0, -29.15, -23.2), 34.75, WHITE, MEMB, z0=32.3, rim=.25, name="tank room south"); lh = mass(b, rect(46.74, 53.72, -29.33, -23.68), 40.6, WHITE, GRAV, z0=32.0, name="lift head north"); [f.put(Panel(1.6, 1.3, "louver", .06), f.L / 2, 38.0) for f in (lh[0], lh[2])]; lh.band(40.3, P.band(.05, .6), "aluminium"); mass(b, rect(69.6, 77.0, -34.5, -28.0), 35.2, WHITE, GRAV, z0=20, rim=.25, name="lift head south")
    mass(b, [(115.3, -32.2), (128.3, -32.2), (128.3, -29.5), (121.7, -29.5), (121.7, -24.5), (115.3, -24.5)], 10.75, WHITE, MEMB, z0=1.1, rim=.25, name="low piece")


HOOD = Profile(0, 0).to(.06, .03).to(.10, .09).to(.20, .10).to(.24, .17).to(.24, .20).to(0, .22)


def hood_strips(f, u, kind):
    """Pilaster strips with small consoles that carry the hood of a fifth-floor window."""
    with f.on(u, 24.1) as p:
        for s in (-1, 1): x = s * .72; p.box(x - .145, x + .145, -.06, .02, 0, 2.62, STONE, skip="BD", lod=MID); p.box(x - .10, x + .10, -.24, .02, 2.62, 3.0, STONE, skip="BD", lod=FINE)
        p.box(-.72, .72, -.045, .02, 2.45, 3.03, STONE, skip="BD", lod=FINE); q = [(-1.2, 3.17), (1.2, 3.17), (1.2, 3.30), (0, 3.95), (-1.2, 3.30)] if kind == "tri" else [(-1.2, 3.17), (1.2, 3.17), (1.2, 3.34), (.62, 3.80), (0, 3.95), (-.62, 3.80), (-1.2, 3.34)]
        p.plate(q, .36, STONE, lod=(1,))
        with p.at(0, -.012, 3.03) as o: o.pediment(1.96, .50, STONE, profile=HOOD, kind="tri" if kind == "tri" else "segment", lod=FINE)


def blocks(f, u):
    """Blocked surround of a ground-floor window: wide and narrow stones, key block with a cap."""
    with f.on(u, 0) as p:
        for s in (-1, 1):
            for z0, z1, w in ((11.97, 12.49, .70), (12.49, 13.0, .36), (13.0, 13.49, .70), (13.49, 14.0, .36), (14.0, 14.49, .70)): a, c = sorted((s * .525, s * (.525 + w))); p.box(a, c, -.07, .02, z0 + .008, z1 - .008, STONE, skip="B", lod=MID)
        p.plate([(-.40, 14.44), (.40, 14.44), (.60, 15.36), (-.60, 15.36)], .13, STONE, lod=MID); p.box(-.66, .66, -.24, .02, 15.36, 15.46, STONE, skip="B", lod=MID); p.box(-.72, .72, -.32, .02, 15.46, 15.56, STONE, skip="B", lod=FINE)
        for x in np.linspace(-.42, .42, 4):                   # balusters in the panel below
            with p.at(x, .02, 11.03) as q: q.revolve(Profile(.075, 0).to(.04, .14).to(.085, .34).to(.04, .60).to(.075, .74), STONE, n=(5, 0, 0), arc=(170, 370), caps=False)


def centre(b):
    """Centre block of 1945: grey stucco between strips of limestone, five window columns, balustrade with a crest."""
    w = run(b, [(71.5, -16.6), (71.5, -1.1), (53.22, -1.1), (53.22, -16.6)], 31.75, mat=STUCCO, closed=False, name="centre block"); so, f, no = w; M = 9.14; level(b, rect(53.22, 71.5, -16.6, -1.1), 31.11, GRAV, tint=100); b.poly([(53.22, -16.6, 31.75), (54.0, -16.6, 31.75), (54.0, -1.88, 31.75), (70.72, -1.88, 31.75), (70.72, -16.6, 31.75), (71.5, -16.6, 31.75), (71.5, -1.1, 31.75), (53.22, -1.1, 31.75)], "cast_stone")
    for q, r in (((54.0, -16.6), (54.0, -1.88)), ((54.0, -1.88), (70.72, -1.88)), ((70.72, -1.88), (70.72, -16.6))): b.quad((*q, 31.11), (*r, 31.11), (*r, 31.75), (*q, 31.75), "cast_stone", lod=MID)
    w.zone(-9, 11.97, LIME); w.zone(30.6, 31.75, STONE)
    sa = Sash(4, 4, 4, stile=.055, rail=.05, muntin=.034); sill = dict(h=.13, out=.06, ext=.09, mat=STONE); surr = lambda x: (P.flat(x, .055), STONE)
    G = Window(1.05, 2.47, sa, depth=.09, frame=.085, mat=FRAME); T3 = Window(1.1, 2.46, sa, depth=.09, frame=.085, mat=FRAME, sill=sill, surround=surr(.26)); T4 = Window(1.15, 2.48, sa, depth=.09, frame=.085, mat=FRAME, sill=sill); T4M = Window(1.15, 2.48, sa, depth=.09, frame=.085, mat=FRAME, sill=sill, surround=surr(.27))
    T5 = Window(1.15, 2.37, sa, depth=.09, frame=.085, mat=FRAME); T6 = Window(1.08, 1.86, Sash(4, 3, 3, stile=.055, rail=.05, muntin=.034), depth=.09, frame=.085, mat=FRAME, sill=dict(h=.10, out=.05, ext=.06, mat=STONE))
    for g, us, mid in ((f, [M - 6.5, M - 3.56, M, M + 3.56, M + 6.5], True), (so, [12.99, 10.19, 7.4, 4.6, 1.8], False), (no, [2.51, 5.31, 8.1, 10.9, 13.7], False)):
        for i, u in enumerate(us):
            if mid and i == 2: pass
            elif g is not so:
                g.put(Panel(1.12, .80, STONE, .16), u, 11.0); g.put(G, u, 11.97, use="library"); blocks(g, u)
            g.put(T3, u, 16.13, use="library"); g.put(T4M if mid and i == 2 else T4, u, 20.09, use="library"); g.put(T5, u, 24.1, use="library"); g.put(T6, u, 28.04, use="library"); hood_strips(g, u, ("seg", "tri")[i % 2 if mid else (i + 1) % 2])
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
                with p.at(x, 0, .42) as q: q.revolve(Profile(.10, 0).to(.115, .36).to(.05, .80).to(.09, 1.08), "cast_stone", n=(5, 0, 0), caps=False)
    with b.at(62.36, -1.6, zb, rot=180) as p:
        p.box(-1.9, 1.9, -.28, .28, .3, 2.05, "cast_stone", skip="D"); p.box(-2.05, 2.05, -.36, .34, 2.05, 2.17, "cast_stone")
        t = np.radians(np.linspace(0, 180, 11)); top = [(-1.45, 2.17), (1.45, 2.17), (1.2, 2.42)] + [(.85 * np.cos(a), 2.42 + .42 * np.sin(a)) for a in t] + [(-1.2, 2.42)]
        with p.at(y=.14) as q: q.plate(top, .30, "cast_stone")
        with p.at(y=-.14, rot=180) as q: q.plate(top, .02, "cast_stone")
        for x, z in ((-1.68, 2.17), (1.68, 2.17), (0, 2.84)):
            with p.at(x, 0, z, lod=MID) as q: q.urn(.46, "cast_stone", kind="ball")
    entrance_street(b, f, M)


def entrance_street(b, f, M):
    """Round arch between two free columns under a broken pediment, eleven steps up from the terrace. Sizes from euh/023, 4 cm to a pixel."""
    field = f.pier(M - 1.95, M + 1.95, 11.0, 15.0, .05, mat=STONE, name="field of the entrance").front_side; field.put(Void(2.3, 3.55, shape="round", depth=.05, passage=False), field.L / 2, 11.0)
    n = f.recess(Void(2.3, 3.55, shape="round", depth=1.75), M, 11.0, mat=STONE)
    n.put(Door(1.86, 2.22, leaves=2, leaf=Leaf("gp", (.50,), stile=.12, muntins=(3, 3), handle="pull"), mat="paint_cream", depth=.10, use="lobby"), n.L / 2, 11.0); n.put(Window(1.86, .95, shape="round", fan=Fan(rings=((.36, .03), (.68, .03)), spokes=((.36, 1, 6, None),)), frame=.07, mat="paint_cream", depth=.10), n.L / 2, 13.32, use="lobby")
    arc = lambda r, a0, a1, k, zc=13.4: [(r * np.cos(a), zc + r * np.sin(a)) for a in np.radians(np.linspace(a0, a1, k))]; CORN = Profile(0, 0).to(.05, .02).to(.09, .12).to(.11, .20).to(.27, .22).to(.29, .33).to(.36, .42).to(.36, .47).to(0, .47)
    with b.at(62.36, -1.15, 0, rot=180) as p:
        p.surround(arc(1.15, 0, 180, 17), P.architrave(.30, .09), STONE)
        for s in (-1, 1): p.box(s * 1.31 - .22, s * 1.31 + .22, -.14, .02, 13.22, 13.44, STONE, skip="B", lod=MID); p.box(s * 1.30 - .15, s * 1.30 + .15, -.05, .02, 11.0, 13.22, STONE, skip="BD", lod=FINE)
        p.plate([(-.20, 14.52), (.20, 14.52), (.27, 15.0), (-.27, 15.0)], .24, STONE, lod=MID)
        for x in (-.13, 0, .13): p.box(x - .035, x + .035, -.275, -.2, 14.58, 14.96, STONE, skip="B", lod=FINE, bevel=0)
        for s in (-1, 1): q = [(s * .29, 14.53), (s * .62, 14.42), (s * .80, 15.0), (s * .36, 15.0)]; p.plate(q if s > 0 else q[::-1], .06, STONE, lod=FINE)
        for s in (-1, 1):                                     # drum pedestals, columns, white railings on the drums
            with p.at(s * 1.77, -.80) as q:
                q.revolve(Profile(.74, 8.7).to(.74, 9.72).to(.82, 9.76).to(.82, 9.92).to(.76, 9.98).to(0, 9.98), STONE, n=(24, 12, 6), arc=(180, 360), caps=False); q.collide_box(-.74, .74, -.74, .8, 8.8, 10.9)
                for x in (-1, 1): e = [(x * .74, 0, 8.7), (x * .74, .8, 8.7), (x * .74, .8, 9.98), (x * .74, 0, 9.98)]; q.poly(e if x > 0 else e[::-1], STONE)
                q.quad((-.8, 0, 9.98), (.8, 0, 9.98), (.8, .8, 9.98), (-.8, .8, 9.98), STONE)
                with q.at(z=9.98) as c: c.column(.29, 4.92, "tuscan", STONE, n=(16, 8, 0)); c.box(-.29, .29, -.29, .29, 0, 4.92, STONE, skip="DTB", lod=FAR)
                t = np.radians(np.linspace(180, 360, 9)); q.handrail([(-.68, .7, 9.98)] + [(.68 * np.cos(a), .68 * np.sin(a), 9.98) for a in t] + [(.68, .7, 9.98)], h=.95, mat=FRAME, kind="pickets", post=9, spacing=.11)
                q.box(-.37, .37, -.37, .80, 14.9, 15.2, STONE, skip="B"); q.sweep([(-.37, .80), (-.37, -.37), (.37, -.37), (.37, .80)], CORN, STONE, z=15.2, tol=(0, .06, .3)); q.quad((-.7, -.7, 15.668), (.7, -.7, 15.668), (.7, .80, 15.668), (-.7, .80, 15.668), STONE)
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
    """Low building in front of the north wing: grey wall behind the hedge, dark roof with two plant pits."""
    r = [(5.6, -16.6), (52.4, -16.6), (52.4, 0), (50.3, 0), (50.3, 4.6), (36, 4.6), (36, 2.9), (1.85, 2.9), (1.85, -13.6), (5.6, -13.6)]; w = mass(b, r, 10.3, "concrete_smooth", GRAV, rim=.22, name="street terrace", rtint=96)
    for f in (w[6], w[4]): f.row(Window(1.5, .8, Louver(.1), depth=.12, mat="aluminium"), 9.2 if f is w[4] else 8.7, f.sym(3.2, 9.6) if f.L > 25 else f.sym(4.2))
    f = w[7]; f.put(Door(1.9, 2.3, leaves=2, leaf=Leaf("p", ()), mat="paint_grey", kind="service", use="stair"), 4.6, 7.2)
    for x0, x1, y0, y1 in ((4.5, 13.5, -8.5, .5), (17, 30, -11.5, -3.5)):
        b.box(x0, x1, y0, y1, 10.3, 10.56, "concrete_smooth", skip="D", lod=MID); level(b, rect(x0 + .25, x1 - .25, y0 + .25, y1 - .25), 10.57, "louver", tint=70, lod=MID)


# ---------------------------------------------------------------- behind the front: courts and flat roofs
def rear(b):
    w = run(b, [(52.7, -71.5), (117.2, -71.5), (117.2, -60.4), (52.7, -60.4)], 32.0, mat=WHITE, name="rear wing")
    r = b.roof([(51, -73.2), (118.9, -73.2), (118.9, -58.7), (51, -58.7)], z=32.2, pitch=21.8, mat="roof_tile", tint=92, tiles=False, caps=False); r.eaves(w, mat="paint_cream", fascia_mat="paint_umber", far_mat="paint_umber")
    w[2].grid(WING, ROWS[3:], [117.2 - 113.5 + 3.9 * j for j in range(12)], rooms=1); w[0].grid(WING, ROWS[2:], [74.5 - 52.7 + 3.9 * j for j in range(11)], rooms=1); w.band(17.4, P.belt(.4, .08), STONE, sides=[w[1], w[2]])
    w[1].put(Door(1.0, 2.2, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", kind="exit", use="stair"), 3.0, 7.02)
    m1 = mass(b, [(8.95, -61.6), (34.0, -61.6), (34.0, -33.5), (8.95, -33.5), (8.95, -48.4), (6.85, -48.4), (6.85, -57.0), (8.95, -57.0)], 26.25); mass(b, rect(9.0, 50.0, -33.5, -28.9), 19.35); mass(b, rect(34.0, 50.0, -61.6, -33.5), 23.3)
    mass(b, [(8.2, -67.4), (12.2, -67.4), (12.2, -72.3), (41.8, -72.3), (41.8, -61.6), (8.2, -61.6)], 23.3); br = [(1.0, -69.7), (5.7, -69.7), (5.7, -67.4), (8.2, -67.4), (8.2, -61.6), (1.0, -61.6)]; mass(b, br, 23.3, z0=6.0, name="block over the lane"); level(b, br, 6.0, "concrete_smooth", down=True, lod=MID); mass(b, rect(41.8, 50.8, -68.1, -60.1), 31.15, z0=23); mass(b, rect(41.8, 50.8, -72.3, -68.1), 27.15, z0=20)
    m1[3].grid(WING, ROWS[:3], [2.2, 6.0, 9.8, 13.2], rooms=1); m1[3].put(Door(1.0, 2.2, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", kind="exit", use="stair"), 11.5, 6.87); m1[3].row(Window(1.13, 1.6, S11, depth=.14, frame=.07, sill=dict(h=.1, out=.05, mat=STONE)), 8.2, [2.2, 6.0, 13.6], use="office")
    b.foot_ok(12, "emergency exit onto the flat roof of the low building", 8.9, -44.9, 2.5); b.foot_ok(12, "emergency exit onto the flat roof of the low building", 5.8, -28.8, 2.5)
    mass(b, [(60.15, -60.4), (69.9, -60.4), (69.9, -28.9), (50.0, -28.9), (50.0, -40.85), (58.1, -40.85), (58.1, -48.1), (60.15, -48.1)], 31.15, z0=10); mass(b, rect(50.0, 58.1, -48.1, -40.85), 35.5, z0=20); mass(b, rect(47.7, 56.5, -52.1, -48.1), 25.8, z0=20); mass(b, [(50.0, -60.4), (60.15, -60.4), (60.15, -48.1), (56.5, -48.1), (56.5, -52.1), (50.0, -52.1)], 23.3, z0=10)
    mass(b, [(69.9, -60.4), (82.7, -60.4), (82.7, -37.0), (76.0, -37.0), (76.0, -34.5), (69.9, -34.5)], 27.15, z0=10); mass(b, [(82.7, -60.4), (87.9, -60.4), (87.9, -37.3), (86.6, -37.3), (86.6, -28.9), (76.0, -28.9), (76.0, -37.0), (82.7, -37.0)], 20.3, z0=10)
    so = mass(b, rect(87.9, 107.6, -60.4, -37.3), 19.4, WHITE, z0=1.0); mass(b, rect(86.6, 107.6, -37.3, -28.9), 11.4, WHITE, z0=2.4); lo = mass(b, rect(107.6, 113.85, -50.7, -29.6), 10.7, WHITE)
    so[1].grid(WING, (12.2, 15.8), [3.0, 7.6, 12.2, 16.8, 20.6], rooms=1); lo[1].row(Window(1.13, 1.7, S11, depth=.14, frame=.07, sill=dict(h=.1, out=.05, mat=STONE)), 8.0, [3.6, 7.6, 17.6], use="office"); lo[1].put(Door(1.9, 2.9, leaves=2, leaf=Leaf("gp", (.6,)), transom=.6, mat=FRAME, depth=.15, use="lobby"), 12.7, 6.97)
    v = [(-50.6, 6.88), (-44.0, 6.88), (-40.2, 6.95), (-35.8, 7.0), (-31.0, 7.06)]     # service court at the south end: the drawn ground reaches it only at x 116
    for (y0, z0), (y1, z1) in zip(v[:-1], v[1:]): pad(b, [(113.8, y0, z0), (116.4, y0, z0), (116.4, y1, z1), (113.8, y1, z1)], "walk_concrete", down=1.2)
    mass(b, rect(107.6, 116.1, -57.6, -50.7), 8.35, WHITE, MEMB, z0=-.4, rim=.2); lg = mass(b, rect(107.0, 119.3, -76.2, -57.6), 7.0, "concrete_smooth", MEMB, z0=-.4, rim=.22)
    lg[1].put(Door(1.9, 2.3, leaves=2, leaf=Leaf("p", ()), mat="paint_grey", kind="service", use="stair"), 5.0, 1.52); lg[1].row(Window(1.5, .8, Louver(.1), depth=.12, mat="aluminium"), 5.2, [2.2, 8.4, 11.8, 15.2])
    b.box(119.3, 121.6, -73.6, -69.0, 3.72, 3.98, FRAME); [b.box(121.3, 121.45, y, y + .15, .9, 3.72, FRAME, skip="DT") for y in (-73.4, -69.35)]
    mass(b, rect(69.6, 77.0, -60.4, -54.0), 35.2, z0=27, rim=.25, name="lift head rear"); mass(b, rect(62.2, 69.9, -65.5, -59.3), 34.8, WHITE, MEMB, z0=31, rim=.25, name="tank room rear"); mass(b, rect(-.3, 6.85, -54.7, -48.2), 11.1, WHITE, MEMB)
    for x, y, w_, d, z, h, m in ((89.3, -47, 2.4, 13.6, 19.4, 3.7, "paint_cream"), (100.0, -50.3, 3.4, 13.4, 19.4, 2.7, FRAME), (90.9, -48.5, 1.1, 11, 19.4, .8, "hvac"), (73.0, -49, 2.0, 5.0, 27.15, 1.2, "hvac"), (15, -48, 2.2, 7, 26.25, .6, "hvac"), (24, -54, 2.2, 2.2, 26.25, .9, "hvac"), (28, -40, 3.4, 2.0, 26.25, 1.1, "hvac"),
                                (43, -46, 3, 2, 23.3, 1.2, "hvac"), (20, -66, 3.6, 2.2, 23.3, 1.2, "hvac"), (62, -38, 3, 2, 31.15, 1.1, "hvac"), (64, -50, 2.4, 2.4, 31.15, 1, "hvac"), (53.5, -44.5, 3.2, 2.2, 35.5, 1.1, "hvac"), (30, -31.2, 26, 1.3, 19.35, .75, "hvac")):
        with b.at(x, y, z, lod=ALL if h > 2 else MID) as p: p.equipment(w_, d, h, mat=m)


def north_court(b):
    """Between the two hospitals: pavement level with the street, its edge with a stair down to a sunken court, behind the court a low building with a hipped tile roof and
    a flat one beside it. All heights and edges from the lidar; walls, stair rail, doors and windows are not on any photograph."""
    zp, zc = 6.98, 3.3; y0 = -15.15
    e = [(1.85, -5.6), (-3.0, -8.6), (-9.0, -10.2), (-14.6, -11.0)]; i = [(1.85, -10.0), (-3.0, -12.0), (-9.0, -13.0), (-14.4, -13.6)]; G = [(x, y, float(b.ground(x, y)) + .015) for x, y in e]
    for (p, q), (r, t) in zip(zip(G[:-1], G[1:]), zip(i[:-1], i[1:])): f = [p, q, (*t, zp), (*r, zp)]; b.poly(f, "walk_concrete"); b.collide_quad(*f)
    q = i + [(-14.1, y0), (.8, y0), (.8, -14.9), (5.6, -14.9), (5.6, -13.6), (1.85, -13.6)]; level(b, q, zp, "walk_concrete"); b.collide([(*c, zp) for c in q], [[0, 1, 9], [1, 5, 9], [1, 2, 5], [2, 4, 5], [2, 3, 4], [5, 6, 9], [6, 7, 9], [7, 8, 9]])
    b.paving.append(np.round(b.campus(np.array([(-8.6, -10.3), (-4.0, -9.1), (-4.0, -1.9), (-8.6, -3.4)])), 2).tolist())
    # bed with a kerb round the three trees between the pavement and the railing: the aerial of October 2025 shows leaves and soil there; the kerb is a guess
    x0, x1, v0, v1, zk = -13.4, -2.9, -14.75, -11.75, 7.42
    for r in ((x0, x1, v0, v0 + .2), (x0, x1, v1 - .2, v1), (x0, x0 + .2, v0 + .2, v1 - .2), (x1 - .2, x1, v0 + .2, v1 - .2)): b.box(*r, zp - .25, zk, "cast_stone", skip="D", collide=True)
    planting(b, rect(x0 + .2, x1 - .2, v0 + .2, v1 - .2), zk - .1, .14, tufts=22, seed=5)
    # sunken court, its walls and the stair along the wall
    c = [(-14.1, y0), (-12.6, -21.1), (-10.1, -21.1), (-1.9, -18.66), (-1.9, -20.2), (5.8, -20.2), (5.8, -14.9), (.8, -14.9), (.8, y0)]; b.pit(c, zc - .06); level(b, c, zc, "step_concrete", tint=112); b.collide([(*k, zc) for k in c], [[0, 1, 2], [0, 2, 3], [0, 3, 8], [3, 4, 5], [3, 5, 8], [5, 7, 8], [5, 6, 7]])
    w = run(b, [(-14.1, y0), (.8, y0), (.8, -14.9), (5.6, -14.9)], zp, zc - .4, mat="concrete_formed", closed=False, name="wall of the court", shadow=False, collide=False); w.band(zp - .02, P.coping(.04, .12), "cast_stone", lod=MID)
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
    # low building: turned by 16.6 degrees, ridge 9.95, eaves 8.06
    t, n = np.array([-.286, .958]), np.array([.958, .286]); o = np.array([-6.17, -19.3]); at = lambda s_, a_: tuple(o + n * a_ - t * s_)
    W4 = [at(30.0, -4.25), at(30.0, 4.25), at(.55, 4.25), at(.55, -4.25)]; w = run(b, W4, 7.93, z0=-.4, mat=WHITE, name="low building")
    r = b.roof([at(30.3, -4.73), at(30.3, 4.73), at(0, 4.73), at(0, -4.73)], z=8.06, pitch=22.35, gables=[0], mat="roof_tile", tint=96, tiles=False, caps=False); r.eaves(w, slope=False, mat="paint_cream", drop=.14, fascia_mat="paint_umber"); f = w[2]
    f.put(Door(1.9, 2.9, leaves=2, leaf=Leaf("gp", (.6,)), transom=.6, mat=FRAME, depth=.15, use="lobby"), f.L / 2, zc + .02); f.row(Window(1.13, 2.0, S11, depth=.12, frame=.07, sill=dict(h=.1, out=.05, mat=STONE)), zc + 1.1, [1.2, 7.3], use="office")
    w[1].row(Window(1.13, .8, Fixed(1, 1), depth=.12, frame=.06), 7.02, [3 + 4 * k for k in range(7)], use="office")
    # flat part, L-shaped: its corner fills the space under the eave of the front wing. The walls stand .3 and .08 m before the edge of the drawn ground (the pit ends at y -20.2 and x 5.8)
    z, xw, yw, zt = 6.85, 5.72, -19.9, 7.1; cor, v = run(b, [(xw, -16.6), (xw, yw), (-1.6, yw)], zt, zc - .4, mat=WHITE, closed=False, name="flat part")
    level(b, [(-2.6, yw), at(29.6, 4.25), (8.95, -48.3), (8.95, -16.6), (xw, -16.6), (xw, yw)], z, MEMB); level(b, [(-1.6, yw - .25), (xw + .25, yw - .25), (xw + .25, -16.6), (xw, -16.6), (xw, yw), (-1.6, yw)], zt, "aluminium", lod=MID)
    b.quad((-1.6, yw - .25, z), (xw + .25, yw - .25, z), (xw + .25, yw - .25, zt), (-1.6, yw - .25, zt), WHITE, lod=FINE); b.quad((xw + .25, yw - .25, z), (xw + .25, -16.6, z), (xw + .25, -16.6, zt), (xw + .25, yw - .25, zt), WHITE, lod=FINE)
    b.collide([(-2.6, -20.2, z), (*at(29.6, 4.25), z), (8.95, -48.3, z), (8.95, -20.2, z)], [[0, 1, 2], [0, 2, 3]]); b.collide_quad((-1.6, -20.2, z), (xw, -20.2, z), (xw, yw, z), (-1.6, yw, z)); b.collide_quad((xw, -20.2, z), (8.95, -20.2, z), (8.95, -16.6, z), (xw, -16.6, z))
    v.put(Door(1.9, 2.3, leaves=2, leaf=Leaf("p", ()), mat="paint_grey", kind="service", use="stair"), 2.28, zc + .02); v.put(Window(1.13, 2.0, S11, depth=.12, frame=.07, sill=dict(h=.1, out=.05, mat=STONE)), 5.28, zc + 1.1, use="office")
    b.foot_ok(12, "the doors open into the sunken court, a stair leads up to the pavement of Clifton Road", -2, -19.5, 9.0)
    b.note("emory-university-hospital: the sunken court, the stair and the low building with the tile roof between the two hospitals are measured in the lidar; their walls, doors and windows are guesses.")


def build():
    b = Building("emory-university-hospital", "Emory University Hospital", osm=["way/61494982"], origin=(234.3, 233.1), angle=-63.83, floors=(2.6, 6.9, 11.0, 15.1, 19.1, 23.15, 27.0, 31.2, 35.2, 39.15, 43.1, 47.05)); b.paving = getattr(b, "paving", [])
    b.thrift = "far"; front_wing(b); centre(b); terrace_street(b); rear(b); north_court(b)
    b.note("emory-university-hospital: walls in the courts, the back of the wings and the low building in front of the north wing are not on any photograph; their windows and doors are guesses.")
    return b


if __name__ == "__main__": build().save(budget=(60300, 9000, 2200), check="--check" in sys.argv)
