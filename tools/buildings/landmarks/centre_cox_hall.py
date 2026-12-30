"""Cox Hall (1960, rebuilt in the 1990s, food market and court of August 2025): glass dining hall on the sunken court beside Cox Bridge, the Robinson clock tower, the big
tiled block behind, the pergola, the outside stair and the curved steps on the lawn side.

Frame: x along the hall to the right (south-east) as you stand on the plaza, y into the building (north-east), z = world height. The plaza is at -2.2, the court before the
glass at -4.05, the terrace on the lawn side at +0.3. Tower and hall from seven photographs solved together (poses/cox-hall.json), 2 to 10 cm; the court with its ramp,
tiers and white canopy from two of August 2025 (coxhall25/n1, n2: 5 to 15 cm); roofs and the stairs on the lawn side from the lidar of 2018."""
import os, sys
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."), os.path.dirname(os.path.abspath(__file__))]
import numpy as np
from kit import *
from kit.mesh import MAT
from _centre_parts import numeral, rail as railing

have = lambda *names: next(m for m in names if m in MAT)          # the first of these materials that exists
W, IV, TP, BUFF = have("stucco_bright", "stucco_white"), "stucco_ivory", have("stucco_taupe", "metal_khaki"), "stucco_greige"      # white below, warm above, taupe under the eaves, bands
BLK, WH, ALU, BRZ, JOINT = "paint_black", "paint_white", "aluminium", "paint_umber", "stucco_grey"
INK = "shadow_void"                                               # clock near by: black without the dust of paint_black
TERRA, TILE, PIPE, PAVE, STEP = have("terracotta_red", "granite_pink"), "roof_tile", "zinc_panel", "walk_concrete", "step_concrete"
MEMB, RUBBER = "roof_membrane", have("roof_epdm", "roof_membrane")      # white sheet that has weathered (183 in the photograph of 2025, a little under the new roofs of the clinics in 2024), black sheet in the valley behind the hall
CON, CAP, SLATE, STEEL, WOOD, MULCH, LEAF = "concrete_cast", "limestone_plain", "slate_slab", "aluminium", have("wood_ipe", "wood_deck"), have("mulch_pine", "paint_umber"), "leaf_green"      # the court
CX, CY, S = 6.02, -.045, 1.757                                     # clock tower: middle and half its width
XM, LH, YP = 23.12, 11.99, 1.83                                   # glass hall: middle, half length, plane of the piers
X0, X1 = XM - LH, XM + LH
WALK, PLAZA, YARD, LAND, BALC = -4.05, -2.2, .28, 2.44, 4.47       # floors outside
FOOT = (1.12, 7.39, -1.42, 4.79)                                   # white block at the foot of the tower
SIL = 24
TT = 255                                                          # tint of the tiles, a fifth lighter than the material: aerial photograph of 2025
HANDS = True                                                      # hands baked at ten past ten; switch off once the runtime turns them (mark "clock")


def rect(x0, x1, y0, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
def prof(*p): q = Profile(*p[0]); [q.to(*t) for t in p[1:]]; return q


def two_tones(r):
    """The tint of this roof belongs to its tiles only, the flat top keeps the colour of its covering."""
    def draw():
        f, d, t = r.facets, r.decks, r.tint; r.decks = []; type(r)._surface(r); r.facets, r.decks, r.tint = [], d, None; type(r)._surface(r); r.facets, r.tint = f, t
    r._surface = draw; return r


def joints(f, zs=(), us=(), z0=None, z1=None, u0=0, u1=None, w=.018, tint=10):
    """Open joints in smooth stucco: thin dark lines on a facade, level ones at zs, upright ones at us from z0 to z1."""
    u1 = f.L if u1 is None else u1
    with f.on() as p, p.lod(FINE):
        for z in zs: p.quad((u0, -.004, z - w / 2), (u1, -.004, z - w / 2), (u1, -.004, z + w / 2), (u0, -.004, z + w / 2), JOINT, tint=tint)
        for u in us: p.quad((u - w / 2, -.004, z0), (u + w / 2, -.004, z0), (u + w / 2, -.004, z1), (u - w / 2, -.004, z1), JOINT, tint=tint)


# ---------------------------------------------------------------------------------------------- the clock tower
def roman(f, text, y, z0=.414, z1=.642, w=.0101):
    """Roman numeral of even bars without serifs, middle at x = 0, foot at z0: bars 20 mm wide, 41.5 mm apart (straightened photograph of August 2025)."""
    x = [0.]; half = {"I": 0, "V": .031, "X": .031}
    for c in zip(text, text[1:]): x.append(x[-1] + {"II": .0415, "VI": .072}.get("".join(c), .074))
    m0 = (x[0] - half[text[0]] + x[-1] + half[text[-1]]) / 2
    for c, m in zip(text, x):
        for head, foot in {"I": ((0, 0),), "V": ((-.031, -.0025), (.031, .0025)), "X": ((-.031, .031), (.031, -.031))}[c]:
            h, k = m - m0 + head, m - m0 + foot; f.quad((k - w, y, z0), (k + w, y, z0), (h + w, y, z1), (h - w, y, z1), INK)


def dial():
    """Clock face, middle in the origin. Near, after the photograph turned upright: flat black ring, white disc, square minute marks, longer ones at the hours, Roman numerals with
    their feet to the middle. Farther away a simple face with a raised rim."""
    q = Part(); R, r = .84, .72; ring = lambda rr, y, k: np.array([(rr * np.cos(t), y, rr * np.sin(t)) for t in np.linspace(0, 2 * np.pi, k, endpoint=False)])
    for lv, k, C in ((0, 96, (ring(R, 0, 96), ring(R, -.024, 96), ring(r, -.024, 96))), (1, 14, (ring(R, -.05, 14), ring(r, -.05, 14), ring(r, -.022, 14)))):
        for A, B in zip(C, C[1:]):
            for i in range(k): j = (i + 1) % k; q.quad(A[i], A[j], B[j], B[i], BLK if lv or A is C[0] else INK, lod=(lv,))
        q.poly(C[-1] if lv else ring(r + .008, -.020, k), WH, lod=(lv,))
    q.poly(ring(R, -.05, 8), BLK, lod=(2,)); q.poly(ring(r, -.17, 8), WH, lod=(2,))
    with q.lod(FINE):
        for m in range(60):
            s, t = (.0104, .0104) if m % 5 else (.0112, .018)
            with q.at(0, 0, 0, tilt=(0, 6 * m)) as f: f.quad((-s, -.0235, .686 - t), (s, -.0235, .686 - t), (s, -.0235, .686 + t), (-s, -.0235, .686 + t), INK)
        for h, text in enumerate("XII I II III IIII V VI VII VIII IX X XI".split()):
            with q.at(0, 0, 0, tilt=(0, 30 * h)) as f: roman(f, text, -.0235)
    with q.lod((1,)):
        for h in range(0, 12, 1):
            with q.at(0, 0, 0, tilt=(0, 30 * h)) as f: f.quad((-.07, -.026, .43), (.07, -.026, .43), (.09, -.026, .64), (-.09, -.026, .64), BLK, tint=150)
    return q


# right half of each hand from the tip down to the hub, then the tail with its anchor, (x, z) from the pivot: drawn after the straightened photograph; a break (None) keeps a corner sharp
HOUR = [(0, .452), (.0065, .432), (.013, .405), (.0215, .380), (.0262, .357), (.0235, .333), (.0170, .310), None, (.0265, .3065), (.040, .3165), (.055, .3215), (.071, .3170), (.0812, .304), (.0822, .291), (.0775, .2785), None, (.0700, .2790),
        (.0640, .2880), (.0560, .2965), (.0460, .2995), (.0360, .2965), (.0265, .2890), (.0185, .274), (.0168, .258), (.0205, .238), (.0300, .220), (.0490, .2015), None, (.0330, .1985), (.0170, .187), None, (.0178, .049)]
MINUTE = [(0, .655), (.0050, .636), (.0100, .613), (.0170, .588), (.0232, .563), (.0252, .543), (.0232, .520), (.0200, .4965), None, (.0330, .4995), (.0470, .4970), (.0580, .4875), (.0640, .4700), None, (.0550, .4785), (.0440, .4845), (.0330, .4850),
          (.0235, .4790), None, (.0265, .462), (.0290, .440), (.0255, .420), (.0195, .405), (.0225, .394), (.0310, .381), (.0435, .3690), None, (.0310, .3700), (.0217, .364), None, (.0285, .0435)]
TAIL = [(.0165, -.049), None, (.0152, -.110), (.0178, -.130), (.0270, -.1450), (.0400, -.1500), (.0545, -.1495), None, (.0430, -.1620), (.0290, -.1720), (.0150, -.1860), (0, -.1935)]


def outline(half, tail, hub=.052):
    """Closed outline of a hand from its measured points: curves through them, as few corners as .8 mm allows, a round hub between shaft and tail."""
    def curve(P):
        P = np.array(P, float)
        if len(P) < 3: return P
        E = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); t = np.linspace(0, 1, 9)[:-1, None]
        F = np.vstack([.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(E, E[1:], E[2:], E[3:])] + [P[-1:]]); keep = [0, len(F) - 1]; todo = [(0, len(F) - 1)]
        while todo:
            i, j = todo.pop(); u = F[j] - F[i]; w = F[i + 1:j] - F[i]
            if j - i < 2: continue
            d = np.abs(w[:, 0] * u[1] - w[:, 1] * u[0]) / max(np.hypot(*u), 1e-9); m = int(d.argmax())
            if d[m] > .0008: keep.append(i + 1 + m); todo += [(i, i + 1 + m), (i + 1 + m, j)]
        return F[sorted(keep)]
    def side(pts):
        runs = [[]]
        for q in pts:
            if q is None: runs.append([runs[-1][-1]])
            else: runs[-1].append(q)
        out = [curve(runs[0])]; out += [curve(q)[1:] for q in runs[1:]]; return np.vstack(out)
    a, c = side(half), side(tail); t0, t1 = np.arctan2(a[-1][1], a[-1][0]), np.arctan2(c[0][1], c[0][0]); arc = [(hub * np.cos(t), hub * np.sin(t)) for t in np.linspace(t0, t1, 10)[1:-1]]
    h = np.vstack([a, arc, c]); return np.vstack([h, h[-2:0:-1] * (-1, 1)])


def hands(p, hour=10, minute=10):
    """Hands of black sheet metal with a lily at the end and an anchor at the tail, 4 and 5.5 cm off the dial. The only place where the time is baked in. From afar two plain hands."""
    for a, half, y in ((30 * hour + minute / 2, HOUR, -.060), (6 * minute, MINUTE, -.075)):
        P = outline(half, TAIL)
        with p.at(0, y, 0, tilt=(0, a)) as f, f.lod(FINE):
            f.poly([(x, 0, z) for x, z in P[::-1]], INK)
            for (x, z), (u, w) in zip(P, np.roll(P, -1, 0)): f.quad((x, 0, z), (u, 0, w), (u, .004, w), (x, .004, z), BLK)
    p.disc(0, -.075, 0, .017, .012, INK, 12, lod=FINE); p.disc(0, -.087, 0, .0075, .003, ALU, 8, lod=FINE)
    for a, L, tail, w, y, k in ((30 * hour + minute / 2, .48, .17, .040, -.034, .115), (6 * minute, .635, .20, .032, -.044, .095)):
        half = [(w * .6, -tail), (w, L - 2.1 * k), (k * .75, L - 1.55 * k), (k * .55, L - .95 * k), (w * .7, L - .85 * k)]
        with p.at(0, y, 0, tilt=(0, a)) as f: f.poly([(x, 0, z) for x, z in half + [(0, L)] + [(-x, z) for x, z in half[::-1]]], BLK, lod=(1,))


class Recess(Panel):
    """A blind recess. From afar, where the wall stays closed, it is drawn as the shade in it instead of in the colour of the wall."""
    SHADE = "stucco_taupe", 0
    def _paint_fill(self, p, l, y): a = self.w / 2; p.quad((-a, y, 0), (a, y, 0), (a, y, self.h), (-a, y, self.h), self.SHADE[0], tint=self.SHADE[1], lod=(l,))


def tower(b):
    ring = lambda h: rect(CX - h, CX + h, CY - h, CY + h); face = dial()
    t = b.walls(ring(S), 18.46, -4.75, IV, name="tower", thrift=True); t.zone(-9, 8.95, W)
    t.band(8.90, Profile().by(.04).by(0, .21).by(-.04, .015), BUFF); t.band(2.60, Profile().by(.035).by(0, .2).by(-.035, .012), BUFF, sides=[t[0], t[1], t[3]])
    hole = Recess(.40, .40, IV, depth=.12, lod2=False, extra=lambda p: p.box(-.23, .23, -.05, 0, -.088, 0, IV, skip="BTLR", lod=FINE))
    for f in t:
        m = f.L / 2; v = (m - 1.235, m + 1.235)
        for z in (14.0, 12.9, 11.8, 10.72): f.row(hole, z - .4, [m - 1.03, m, m + 1.03])
        joints(f, (18.10, 14.85, 7.96, 5.72, 3.43), v, 14.86, 18.09); joints(f, (), v, 9.14, 14.84); joints(f, (), v, 2.82, 8.88); joints(f, (), v, -4.2, 2.58)
        with f.on(m, 0) as p:
            p.box(-1.317, 1.317, -.08, 0, 15.24, 15.40, BUFF, skip="B", lod=MID)
            with p.at(0, 0, 16.70) as c:
                c.put(face); c.mark("clock", 0, -.03, 0, r=.635)
                if HANDS: hands(c)
    b.extrude(ring(S + .045), 18.45, 18.622, BUFF)                      # sill course and floor of the belfry
    for f in t:
        with f.on(f.L / 2, 0) as p, p.lod(FINE):
            for u in (-.6, .6): p.quad((u - .007, -.049, 18.455), (u + .007, -.049, 18.455), (u + .007, -.049, 18.625), (u - .007, -.049, 18.625), JOINT, tint=10)
    belfry(b, ring)


def belfry(b, ring):
    """Four square piers a side, blue-grey crosses and a rail in the openings, dark bells, a coffered eave on sloping struts."""
    e, pier = S - .11, .37; gap = (2 * e - 4 * pier) / 3; mid = [k * (gap + pier) for k in (-1, 0, 1)]
    w = b.walls(ring(e), 21.95, 18.6, IV, thick=pier, inner=IV, name="belfry")
    for f in w:
        f.row(Void(gap, 2.295, passage=False, depth=pier), 18.63, [f.L / 2 + k for k in mid])
        with f.on(f.L / 2, 0) as p:
            p.box(-e - .03, e + .03, -.03, 0, 21.18, 21.24, IV, skip="B", lod=MID)
            for k in mid:
                with p.at(k, pier / 2, 18.63) as g, g.lod(FINE):
                    h = gap / 2
                    for z in (.05, .59): g.quad((-h, 0, z - .015), (h, 0, z - .015), (h, 0, z + .015), (-h, 0, z + .015), "paint_grey")
                    for sx in (-1, 1): q = [(-h * sx, 0, .045), (h * sx, 0, .565), (h * sx, 0, .595), (-h * sx, 0, .075)]; g.quad(*(q if sx > 0 else q[::-1]), "paint_grey")
                    g.quad((-h, 0, .83), (h, 0, .83), (h, 0, .87), (-h, 0, .87), BLK)
    bell = prof((.27, .0), (.20, .15), (.15, .50), (.0, .62))
    with b.at(CX, CY, 0) as p:
        p.quad((-e, -e, 21.0), (-e, e, 21.0), (e, e, 21.0), (e, -e, 21.0), "sign_dark")
        for x, y, k in ((-.62, -.55, 1.15), (.62, -.5, 1.0), (-.6, .6, .85), (.6, .62, .75), (0, .05, 1.3)):
            with p.at(x, y, 20.3 - .62 * k) as g:
                with g.at(0, 0, 0, scale=k) as s: s.revolve(bell, "bronze_dark", n=(9, 5, 0), lod=MID)
                g.pipe([(0, 0, .6 * k), (0, 0, .75 + .62 * k)], .03, BLK, n=(4, 0, 0), caps=False, lod=FINE)
        for x, y in ((-.62, -.5), (.6, .6)): p.mark("light", x, y, 19.0, d=(0, 0, 1), light="spot")
        for y in (-.52, .6): p.bar([(-e + pier, y, 20.95), (e - pier, y, 20.95)], .1, .14, BLK, lod=MID)
    h = 2.655; r = b.roof(ring(h), z=21.93, pitch=26.5, mat=TILE, tint=TT, name="tower roof", tiles=dict(seg=2))
    r.eaves(w, slope=False, drop=.30, mat=IV, fascia=prof((-.04, -.30), (0, -.30), (0, -.10), (.03, -.09), (.03, -.03), (-.02, -.03)), fascia_mat=IV)
    z0, z1, y0, y1, a = 21.56, 21.64, -h + .17, -e - .16, .05
    for i in range(4):
        with b.at(CX, CY, 0, rot=90 * i) as p, p.lod(FINE):
            p.box(-h, h, -h, y0, z0, z1, IV, skip="T"); p.box(-e - .2, e + .2, y1, -e, z0, z1, IV, skip="TB")
            for x in (-1.47, -.49, .49, 1.47):
                p.box(x - .10, x + .10, y0, y1, z0, z1, IV, skip="TFB")
            p.quad((-.34, y1 - a, 21.622), (.34, y1 - a, 21.622), (.34, y0 + a, 21.622), (-.34, y0 + a, 21.622), "louver", tint=0)      # louvres in the middle coffer
        with b.at(CX, CY, 0, rot=90 * i) as p:
            for x in (-1.47, -.49, .49, 1.47): p.slab([(-e, 21.24), (-e, z0), (-h + .1, z0), (-h + .1, 21.50)], x - .055, x + .055, IV, lod=FINE)


# ---------------------------------------------------------------------------------------------- the glass hall
def hall(b):
    w = b.walls([(X0, 10.0), (X0, YP), (X1, YP), (X1, 7.12)], 4.47, -4.75, W, closed=False, name="hall"); west, f, east = w[0], w[1], w[2]; w.zone(2.24, 9, TP)
    us = [f.L / 2 + (k - 2.5) * 3.792 for k in range(6)]; lights = Fixed(1, 1, stile=.0); G = dict(mat=WH, glass="glass_curtain", use="lobby")          # satin silver frames: white paint, darkened with SIL
    zz = (-3.76, -2.98, -2.24, -1.41, -.48, .445, 1.29, 2.04)              # sill, bars and head of the big windows

    def heavy(p):                                                          # two double transoms and a high bottom rail
        for a, d in ((-3.75, -3.65), (-1.533, -1.32), (.222, .498)):
            p.box(-1.28, 1.28, .135, .18, a - zz[0], d - zz[0], WH, skip="B", lod=FINE, bevel=0)
            if d - a > .15: p.box(-1.225, 1.225, .10, .135, a - zz[0], a + .045 - zz[0], WH, skip="B", lod=FINE, bevel=0); p.box(-1.225, 1.225, .10, .135, d - .055 - zz[0], d - zz[0], WH, skip="B", lod=FINE, bevel=0)
    big = Window(2.565, zz[-1] - zz[0], lights, div_x=[-.72, .72], div_z=[z - zz[0] for z in zz[1:-1]], frame=.055, mullion=.05, depth=.18, extra=heavy, **G)
    upper = Window(2.90, 1.45, lights, div_x=[-1.2, -.7, .7, 1.2], div_z=[.70], frame=.05, mullion=.045, depth=.12, **G)
    for u in us: f.put(big, u, zz[0], tint=SIL); f.put(upper, u, 2.40, tint=SIL)
    um, uw = 2.58, west.L - 2.6
    east.put(Window(2.07, 1.27, lights, div_x=[.72], frame=.05, mullion=.05, depth=.18, **G), 2.68, .77, tint=SIL); east.put(upper, um, 2.40, tint=SIL)
    west.put(Window(2.565, 3.4, lights, div_x=[-.72, .72], div_z=[1.05, 2.1], frame=.055, mullion=.05, depth=.18, **G), uw, -1.41, tint=SIL); west.put(upper, uw, 2.40, tint=SIL)
    piers = [(0, us[0] - 1.2825)] + [(a + 1.2825, c - 1.2825) for a, c in zip(us, us[1:])] + [(us[-1] + 1.2825, f.L)]
    w.band(2.035, Profile().by(.117, .045).by(0, .16).by(-.117, .012), W)
    for u0, u1 in piers:                                                   # band stone round every pier, into the reveals of the windows
        with f.on(0, 0) as p: a, c = (u0 - (.012 if u0 > 0 else 0)), (u1 + .012); p.box(a, c, -.012, .16 if u0 > 0 else 0, -1.555, -1.335, TERRA, skip="B", bevel=0, lod=MID, tint=28)
    with east.on(0, 0) as p: p.box(-.012, 1.60, -.012, 0, -1.555, -1.335, TERRA, skip="BL", bevel=0, lod=MID, tint=28)
    for s in w: joints(s, (3.96, 4.10, 4.24, 4.38), w=.022, tint=30)
    r = b.roof(rect(9.61, 36.47, .28, 10.1), z=4.87, pitch=13.75, pitches={1: 13.8, 2: 12.9, 3: 12.5}, mat=TILE, tint=TT, name="hall roof", tiles=dict(seg=2), holes=[rect(9.4, 32.3, VALLEY, 10.4)]); valley(b, r)
    r.eaves(w, slope=False, drop=.42, mat="stucco_greige", fascia=prof((-.12, -.426), (-.07, -.426), (-.07, -.29), (-.03, -.27), (-.03, -.16), (0, -.14), (0, -.045), (-.02, -.045)), fascia_mat=TP); r.gutter(P.gutter(.12, .13), PIPE, drop=.05, edges=[0, 1, 3])
    soffit(b, [X0 + (a + c) / 2 for a, c in piers])
    for k, (u0, u1) in enumerate(piers):
        with f.on((u0 + u1) / 2, 0) as p:
            knees(p, pipe=k % 2 == 0)
            if k % 2:                                                      # lamp that shines up and down, a sensor above it
                with p.at(.04, -.17, .24) as q: q.revolve(prof((0, .01), (.062, 0), (.062, .39), (0, .38)), "paint_grey", n=(10, 0, 0), lod=FINE); q.box(-.03, .03, .05, .17, .15, .24, "paint_grey", skip="FB", bevel=0, lod=FINE); q.mark("light", 0, 0, -.02, d=(0, 0, -1), light="spot"); q.mark("light", 0, 0, .41, d=(0, 0, 1), light="spot")
                p.box(-.04, .04, -.075, 0, .755, .835, "paint_grey", skip="B", bevel=0, lod=FINE); p.box(-.07, .07, -.07, 0, -3.62, -3.50, "paint_grey", skip="B", bevel=0, lod=FINE); p.pipe([(0, -.04, -3.62), (0, -.04, -3.78)], .014, "paint_grey", n=(5, 0, 0), lod=FINE)
    for s, us_, pipe in ((east, (.62, 4.55), True), (west, (west.L - .62, west.L - 4.6), False)):
        for u in us_:
            with s.on(u, 0) as p: knees(p, pipe)
    with f.on(f.u_of(34.43, YP), -1.99) as p: p.box(-.07, .07, -.06, 0, 0, .16, "paint_signal_red", skip="B", lod=FINE)
    with f.on(f.u_of(35.0, YP), -.95) as p: p.camera("dome")


VALLEY = 8.75                                                     # the tiles of the hall end here, 1.2 m before the wall of the main block


def valley(b, r):
    """Flat strip of black sheet between the back slope of the hall and the main block, turned up under the clerestory (drone photograph 138, lidar 2018)."""
    x0, x1, z = 9.61, 32.3, 4.55; e = lambda x: r.height(x, VALLEY - .01)
    b.flat_roof(rect(x0, x1, VALLEY - .3, 9.98), z, mat=RUBBER)
    X = [x0, 10.4, 11.3, x1]; [b.quad((c, VALLEY + .004, z), (a, VALLEY + .004, z), (a, VALLEY + .004, e(a) + .02), (c, VALLEY + .004, e(c) + .02), RUBBER) for a, c in zip(X, X[1:])]      # end of the tiles
    b.quad((11.95, 9.955, z), (x1, 9.955, z), (x1, 9.955, 5.15), (11.95, 9.955, 5.15), RUBBER); b.quad((11.95, 9.955, 5.15), (x1, 9.955, 5.15), (x1, 9.985, 5.17), (11.95, 9.985, 5.17), RUBBER, lod=MID)
    b.box(11.55, 11.95, VALLEY - .25, 9.98, z - .3, 5.25, W, skip="DB")


def knees(p, pipe):
    """The pair of taupe plates that carry the eave at every pier, with the down pipe between them."""
    o = [(0, 2.25), (0, 3.90), (-.10, 3.90), (-.86, 4.44), (-1.18, 4.44), (-1.18, 4.36), (-.62, 4.0), (-.62, 3.94), (-.21, 3.66), (-.21, 3.07), (-.26, 3.02), (-.26, 2.76), (-.30, 2.72), (-.30, 2.25)]
    with p.at(0, 0, 0, tint=118, lod=FINE):
        for x in (-.21, .21):
            for s in (-1, 1): q = [(x + s * .055, y, z) for y, z in o]; p.poly(q if s < 0 else q[::-1], TP)
            for (y0, z0), (y1, z1) in zip(o[4:], o[5:] + [o[0]]): p.quad((x + .055, y0, z0), (x - .055, y0, z0), (x - .055, y1, z1), (x + .055, y1, z1), TP)
    p.slab([(0, 2.25), (0, 3.9), (-1.18, 4.44), (-1.18, 4.36), (-.21, 3.66), (-.21, 3.05), (-.30, 2.72), (-.30, 2.25)], -.265, .265, TP, tint=112, lod=(1,), skip="L", tol=(0, .08, .1))
    if pipe:
        p.pipe([(0, -1.46, 4.70), (0, -1.42, 4.52), (0, -1.22, 4.32), (0, -.24, 3.64), (0, -.17, 3.5), (0, -.17, -3.70), (0, -.27, -3.86), (0, -.27, WALK + .02)], .05, PIPE, n=(8, 0, 0)); p.pipe([(0, -.17, 3.6), (0, -.17, -3.8)], .055, PIPE, n=(0, 4, 0), caps=False)
        for z in (2.7, .9, -.9, -2.7): p.box(-.062, .062, -.228, 0, z, z + .03, PIPE, skip="B", bevel=0, lod=FINE)


def soffit(b, X):
    """Boards along wall, eave and brackets leave shallow panels in the ceiling of the overhang."""
    z0, z1, ye, yw, k = 4.41, 4.455, .30, YP, dict(skip="T", bevel=0)
    with b.lod(FINE):
        for y0, y1 in ((ye, ye + .28), (yw - .30, yw)): b.box(9.63, 36.45, y0, y1, z0, z1, TP, **k)
        for x in [9.63 + .42] + X + [36.45 - .42]: b.box(x - .42, x + .42, ye + .28, yw - .30, z0, z1, TP, **k)
        for x0, x1 in ((9.63, 9.91), (X0 - .30, X0), (X1, X1 + .30), (36.17, 36.45)): b.box(x0, x1, yw, 7.1, z0, z1, TP, **k)
        for a, c in zip(X, X[1:]):                                         # a second frame in every bay
            for x0, x1, y0, y1 in ((a + .62, c - .62, ye + .44, ye + .50), (a + .62, c - .62, yw - .52, yw - .46), (a + .62, a + .68, ye + .50, yw - .52), (c - .68, c - .62, ye + .50, yw - .52)): b.box(x0, x1, y0, y1, z0 + .02, z1, TP, **k)
    for d, z in ((.05, 4.12), (.10, 4.24)):                                # stepped caps of the two corner piers
        for x, s in ((X0, -1), (X1, 1)): b.box(min(x + s * d, x - s * .42), max(x + s * d, x - s * .42), yw - d, yw + .42, z, z + (.13 if d < .1 else .21), TP, skip="B", lod=MID)


# ---------------------------------------------------------------------------------------------- the block behind
WINDOW = Window(.90, .95, Fixed(1, 1, stile=.0), frame=.07, mat=WH, depth=.10, glass="glass_dark", use="office")
BLIND = Panel(.90, .95, W, depth=.07)


def block(b):
    e0, e1, n0, n1 = 2.88, 39.64, 9.41, 63.44; ring = lambda d: rect(e0 + d, e1 - d, n0 + d, n1 - d); x0, x1, y0, y1 = e0 + .17, e1 - .17, n0 + .57, n1 - .17; u0, u1, v1 = e0 + .57, e1 - .57, n1 - .57
    ym = 52.8; TOP = 11.6                                                  # north of ym the flat roof runs on to the tower with the stairs: no tiles on this side there
    q = rect(x0, x1, y0, y1); low = b.walls(q, [7.62, 7.36, 7.36, 7.36], [-4.75, -2.4, -5.6, -2.2], W, name="block", thrift=True)
    for k, x in enumerate((13.56, 17.35, 21.14, 24.94, 28.73)): low.front.put(Window(3.2, 2.2, Fixed(1, 1, stile=.0), div_x=[-.8, 0, .8], div_z=[.76, 1.48], frame=.06, mullion=.05, mat=WH, depth=.24, glass="glass_curtain", use="lobby"), low.front.u_of(x, y0), 5.36, tint=SIL)      # clerestory over the valley, one window to a bay of the hall
    low.front.put(Window(.48, .48, Fixed(1, 1, stile=.0), frame=.05, mat="paint_umber", depth=.10, glass="glass_dark", use="stair"), low.front.u_of(9.8, y0), 5.86)
    b.poly([(x, y, 7.36) for x, y in [(x0, y0), (u0, y0), (u0, v1), (u1, v1), (u1, y0), (x1, y0), (x1, y1), (x0, y1)]], W, lod=MID)
    fascia = dict(slope=False, drop=.52, mat=TP, fascia=prof((-.14, -.526), (-.08, -.526), (-.08, -.29), (0, -.28), (0, -.045), (-.02, -.045)), fascia_mat=TP); gutter = Profile().by(.1).by(.05, .05).by(0, .22).by(-.03, .02).by(-.15, -.05)
    kw = dict(z=8.71, pitch=26.36, to=TOP, deck=MEMB, mat=TILE, tint=TT, tiles=False)     # the gutter hides the tile ends from below
    r = two_tones(b.roof(rect(e0, e1, n0, ym), gables=(2,), name="main roof", **kw)); up = b.walls(rect(u0, u1, n0 + .57, ym), 8.45, [7.62, 7.36, 7.36, 7.36], TP, name="frieze"); r.eaves(up, **fascia); r.gutter(gutter, BRZ, drop=.02, edges=[0, 1, 3])
    n = two_tones(b.roof(rect(5.1, e1, ym, n1), gables=(0, 3), name="main roof, north end", **kw)); up = b.walls(rect(5.1, u1, ym, v1), 8.45, 7.36, TP, name="frieze, north end"); up.front.zone(7, 20, W); n.eaves(up, **fascia); n.gutter(gutter, BRZ, drop=.02, edges=[1, 2])
    d = (TOP - 8.71) / np.tan(np.radians(26.36)); xa, xc, ya, yc = e0 + d, e1 - d, n0 + d, n1 - d; t = np.tan(np.radians(26.36))
    kerb = Profile().by(.05).by(0, .17).by(-.30, .02).by(0, -.19)            # low white kerb at the head of the tiles
    b.sweep([(xa, ym), (xa, ya), (xc, ya), (xc, yc), (5.1, yc)], kerb, MEMB, z=TOP - .03); b.sweep([(5.1, ym), (xa + .05, ym)], kerb, MEMB, z=TOP - .03)
    # white heads of stairs and lifts that cut through the north-west slope
    q = rect(4.05, 18.3, 32.3, 39.5); v = b.walls(q, 12.40, 8.2, W, name="head"); b.flat_roof(q, 12.36, MEMB, parapet=.04, coping=Profile().by(.03).by(0, .07).by(-.03, .01), coping_mat=WH); joints(v[3], (), (2.4, 4.8), 9.3, 12.3)
    q = rect(.45, 5.1, ym, 63.05); n = b.walls(q, 12.0, None, W, name="north tower"); b.flat_roof(q, 11.85, MEMB, parapet=.15, coping=Profile().by(.03).by(0, .07).by(-.03, .01), coping_mat=WH)
    joints(n[3], (9.6, 7.36, 5.1, 2.9), (3.5, 7.0), .3, 11.9); joints(n[0], (9.6, 7.36, 5.1, 2.9)); joints(n[2], (9.6, 7.36, 5.1, 2.9)); n[3].put(Door(1.0, 2.15, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", depth=.12, use="stair"), 3.0, float(b.ground(-.1, 60.05)) + .03)
    passage = Door(1.95, 2.15, leaves=2, leaf=Leaf("gg", (.62,), hmat=ALU), mat=ALU, depth=.12, use="lobby"); low.front.put(passage, low.front.u_of(9.2, y0), WALK)
    return low, r


def lawn_side(b, low):
    """North-west: pergola, small square windows, fans, the outside stair, the entrance with its balcony."""
    f = low.left; U = lambda y: f.u_of(3.05, y); G = dict(mat="paint_cream", depth=.10, use="lobby"); rail = dict(h=.95, rails=2, mat=WH, r=.024)
    for k in range(9): f.put(WINDOW if k in (0, 2) else BLIND, U(16.75 + 3.79 * k), 5.22)
    f.put(Window(1.2, .40, Louver(pitch=.13), frame=.04, mat=ALU, depth=.05), U(25.2), 3.25); joints(f, (5.05, 3.2, 1.2), (U(15.1), U(38.0), U(45.6)), .3, 7.3, u0=U(52.4), u1=U(10.2))
    f.put(Door(1.95, 2.25, leaves=2, leaf=Leaf("gg", (.62,), hmat=ALU), button=True, **G), U(13.0), YARD); f.put(Window(1.95, 1.42, Fixed(1, 1, stile=.0), div_z=[.72], frame=.05, mullion=.05, **G), U(13.0), 2.80)
    f.put(Door(1.95, 2.0, leaves=2, leaf=Leaf("gp", (.62,), hmat=ALU), **G), U(13.0), BALC)
    with f.on(U(30.05), 0) as p: p.pipe([(0, -.08, 6.98), (0, -.08, .1)], .045, WH, n=(8, 4, 0))
    for y in (30.95, 29.55):                                               # two big kitchen fans
        with f.on(U(y), 3.3) as p, p.at(0, 0, 0, tilt=(90, 0)) as g: g.revolve(prof((.46, 0), (.46, .52), (.40, .56), (.33, .56), (.33, .10), (0, .10)), "hvac", n=(16, 0, 0), lod=FINE); g.revolve(prof((.46, 0), (.46, .55), (0, .56)), "hvac", n=(0, 8, 0), lod=(1,)); g.revolve(prof((.13, .10), (.13, .40), (0, .42)), "paint_charcoal", n=(8, 0, 0), lod=FINE)
    # pergola: seven posts, one beam, cross beams back to the wall
    for k in range(7):
        y = 11.11 + 3.79 * k; foot = min(b.ground(.1, y), b.ground(-.3, y)) - .5; b.box(-.12, .30, y - .21, y + .21, foot, 6.98, "concrete_white", skip="TD", tint=112, collide=True)
        if k: b.box(.55, 3.05, y - .15, y + .15, 6.98, 7.32, "concrete_white", skip="LR", lod=MID)
    b.box(-.20, .55, 10.85, 34.10, 6.96, 7.38, "concrete_white", tint=104); b.shadow_box(-.2, .55, 10.85, 34.1, 6.96, 7.38); b.box(.55, 3.05, 10.85, 15.15, 7.02, 7.24, "concrete_white", skip="LR", lod=MID)
    # outside stair: lower flight in front of the posts, landing, upper flight behind a white wall, balcony over the entrance
    with b.at(-1.68, 19.15, LAND) as p: p.steps(2.7, 13, rise=(LAND - YARD) / 13, run=.34, mat=STEP, side_mat=W, below=.4)
    back = [(-.33, 19.15, YARD - .8), (-3.03, 19.15, YARD - .8), (-3.03, 19.15, LAND - .25), (-.33, 19.15, LAND - .25)]; b.quad(*back, W); b.collide_quad(*back)      # back of the flight, seen from under the landing
    b.deck(rect(-3.1, 3.05, 19.15, 21.75), LAND - .25, LAND, STEP, under=W); b.box(-.35, 3.05, 19.15, 21.7, -1.1, LAND - .25, W, skip="TDR", collide=True)
    for y0, y1 in ((19.45, 19.7), (21.45, 21.7)): b.box(-3.05, -2.8, y0, y1, -.6, LAND - .25, W, skip="TD", collide=True)
    with b.at(1.975, 14.95, BALC, rot=180) as p: p.steps(2.15, 12, rise=(BALC - LAND) / 12, run=.37, mat=STEP, side_mat=W, below=.2)
    b.slab([(14.2, -1.7), (19.1, -1.7), (19.1, LAND + .62), (14.95, BALC + .62), (14.95, 5.36), (11.12, 5.36), (11.12, BALC - .22), (14.2, BALC - .22)], .72, .90, W); b.collide_box(.72, .90, 14.2, 19.1, -.5, LAND + .6)
    b.deck(rect(.9, 3.05, 11.3, 14.95), BALC - .22, BALC, STEP, under=W); b.box(.9, 3.05, 11.12, 11.3, BALC - .22, 5.36, W, skip="RL", collide=True); b.box(.9, 3.05, 14.2, 14.95, -2.2, BALC - .22, W, skip="TDRB", collide=True)
    with b.at(.72, 0, 0, rot=270) as p, p.lod(FINE):                         # joints of that wall, x of this frame = -y
        for z, y0, y1 in ((3.95, 16.6, 14.2), (3.2, 18.1, 14.2), (2.33, 19.1, 14.2), (1.45, 19.1, 14.2)): p.quad((-y0, -.004, z - .009), (-y1, -.004, z - .009), (-y1, -.004, z + .009), (-y0, -.004, z + .009), JOINT, tint=10)
    with b.at(3.05, 12.25, 2.62, rot=270) as p: p.canopy(3.7, 2.15, .16, WH, rods=0)
    railing(b, [(-2.98, 21.7, LAND), (-2.98, 19.15, LAND), (-2.98, 15.07, YARD)], end=.3, collide=True, **rail); railing(b, [(-.42, 19.15, LAND), (-.42, 15.07, YARD)], end=.3, collide=True, **rail); railing(b, [(-2.9, 21.7, LAND), (2.95, 21.7, LAND)], collide=True, **rail)
    for path, h in (([(.81, 19.0, LAND + .62), (.81, 14.95, BALC + .62)], .34), ([(.81, 14.9, 5.36), (.81, 11.2, 5.36), (3.0, 11.2, 5.36)], .12)): railing(b, path, h=h, mat=WH, flange=False)
    b.poly([(x, y, YARD + .01) for x, y in rect(-.35, 3.05, 11.25, 14.2)], "paver_herring"); b.collide_quad(*[(x, y, YARD + .01) for x, y in rect(-.35, 3.05, 11.25, 14.2)])      # floor of the entrance recess


# ---------------------------------------------------------------------------------------------- foot of the tower and the glazed link
def foot(b):
    x0, x1, y0, y1 = FOOT; q = rect(x0, x1, y0, y1); t = b.walls(q, 8.80, -4.75, W, name="foot"); fr, se, ne, nw = t; b.flat_roof(q, 8.45, parapet=.35, coping=Profile().by(.04).by(0, .14).by(-.04, .01), coping_mat=BUFF)
    t.band(2.60, Profile().by(.035).by(0, .2).by(-.035, .012), BUFF, sides=[fr, se, nw]); square = lambda s, d, m: Window(s, s, Fixed(1, 1, stile=.02), frame=.05, mat=m, depth=d, glass="glass_dark", use="stair")
    for f in (fr, se, nw): joints(f, (7.96, 5.72, 3.43))
    se.put(square(1.15, .16, ALU), se.u_of(x1, 2.85), 5.0); se.put(square(1.12, .12, "paint_cream"), se.u_of(x1, 2.82), -1.15); nw.put(square(1.1, .16, ALU), nw.u_of(x0, 2.9), 4.72)
    joints(se, (), (se.u_of(x1, 2.9),), 6.15, 8.8); joints(nw, (), (nw.u_of(x0, 2.9),), 2.85, 4.7)
    nw.put(Door(1.90, 2.15, leaves=2, leaf=Leaf("gg", (.62,), hmat=ALU), mat=WH, depth=.22, use="lobby", button=True), nw.u_of(x0, 3.15), PLAZA + .02)
    with nw.on(nw.u_of(x0, 3.1), 0) as p:                                  # slab over the door, on one white side wall
        p.box(-1.55, 1.55, -1.75, 0, .36, .58, WH, skip="B"); p.box(1.17, 1.55, -1.6, 0, PLAZA - .8, .36, W, skip="BTD", collide=True); p.mark("light", 0, -.8, .33, d=(0, 0, -1), light="spot"); p.box(-.12, .12, -.92, -.68, .335, .36, "lamp_glow", skip="T", lod=FINE)
    with nw.on(nw.u_of(x0, 1.35), -.36) as p: p.box(-.05, .05, -.07, 0, -.05, .05, BLK, skip="B", bevel=0, lod=FINE); [p.box(q - .055, q + .055, -.13, -.02, -.05, .06, BLK, bevel=0, lod=FINE) for q in (-.12, .12)]
    with se.on(se.u_of(x1, 1.95), 1.15) as p: p.camera("bullet")
    # glazed link to the main block over the passage from the lawn side
    q = rect(4.9, 7.2, y1, 9.98); g = b.walls(q, 7.72, 4.3, WH, name="link"); b.flat_roof(q, 7.6, parapet=.12, coping_mat=ALU)
    for i in (1, 3): g[i].put(Curtain(5.0, 2.55, cols=4, rows=2, mat=WH, glass="spandrel_teal", use="stair", cap=(.05, .06)), g[i].L / 2, 4.5)
    s = b.walls([(7.2, y1), (7.2, 9.98)], 4.32, -4.75, W, closed=False, name="link base"); joints(s[0], (2.7, .5, -1.7))
    b.deck(rect(4.9, 8.1, y1, 9.98), 4.08, 4.32, W, top="roof_membrane", under=W, collide=False); b.box(7.2, 7.72, y1 + .1, 9.98, -4.7, -3.15, W, skip="LDB", collide=True)
    # lawn side of it: flat roof on two pairs of white piers, tall windows set back in the shade
    b.deck(rect(0, 4.9, y1, 10.12), 3.82, 4.32, W, top="roof_membrane", under=W, collide=False)
    for c, d in ((9.62, .21), (8.80, .23), (5.72, .21), (5.12, .21)): b.box(.20, .62, c - d, c + d, -3.1, 3.82, "concrete_white", skip="TD", tint=118, collide=True)
    i = b.walls([(3.6, 10.0), (3.6, y1)], 3.84, None, W, closed=False, name="link window"); i[0].put(Window(2.55, 3.95, Fixed(1, 1, stile=.0), div_x=[-.42, .42], div_z=[.32, 1.35, 2.38], frame=.07, mullion=.06, mat="paint_cream", depth=.12, use="stair"), i[0].L / 2, -.28)
    for y in (8.60, 5.92): b.box(.62, 3.6, y - .09, y + .09, -3.1, 3.82, W, skip="TDLR", lod=MID)


# ---------------------------------------------------------------------------------------------- south corner: the box, the food court entrance
def south_corner(b):
    w = b.walls([(32.3, 9.98), (32.3, 7.12), (40.75, 7.12), (40.75, 16.2), (39.47, 16.2)], 7.62, None, IV, closed=False, name="box")
    b.flat_roof([(32.3, 7.12), (40.75, 7.12), (40.75, 16.2), (39.47, 16.2), (39.47, 9.98), (32.3, 9.98)], 7.30, MEMB, parapet=.32, coping=Profile().by(.04).by(0, .09).by(-.02).by(0, .05).by(.03).by(0, .13).by(-.05, .01), coping_mat=WH)
    joints(w[1], (5.58, 3.39, 1.2), (2.2, 5.6), .4, 7.6); joints(w[2], (5.58, 3.39, 1.2, -.98), (3.0, 6.0), -1.6, 7.6); b.deck(rect(39.47, 41.35, 16.2, 20.5), 2.62, 2.80, IV, top="roof_membrane", under=IV, collide=False)
    # glazed front of the food court on the level of the sunken walk, ribbed panel over the doors, thin canopy
    d = b.walls([(X1, 3.2), (39.35, 3.2)], .1, -4.75, ALU, closed=False, name="food court")[0]; K = dict(frame=.05, mat=ALU, glass="glass_curtain", depth=.10, use="lobby"); one = Fixed(1, 1, stile=.0)
    for u, s in ((.62, 1.0), (2.11, 1.86), (3.60, 1.0)): d.put(Window(s, .95, one, **K), u, -1.50)
    for u in (.62, 3.60): d.put(Window(1.0, 2.15, one, **K), u, WALK + .02)
    d.put(Door(1.86, 2.17, leaves=2, leaf=Leaf("g", (), hmat=ALU, handle="long"), mat=ALU, depth=.10, use="lobby", button=True), 2.11, WALK)
    with d.on(2.11, 0) as p: p.letters("COX HALL", .15, "paint_cream", z=-.93, y=.085); p.letters("FOOD MARKET", .15, "paint_cream", z=-1.19, y=.085)
    joints(d, (-1.98, -1.87, -1.76, -1.65), w=.012, tint=20, u0=.08, u1=4.12)
    b.slab([(2.02, .42), (2.15, .09), (3.2, -.21), (7.12, -.21), (7.12, .10), (2.02, .47)], X1, 39.40, "metal_panel_light"); b.box(39.35, 39.6, 3.0, 7.12, -4.7, -.15, W, skip="D", collide=True)
    b.sweep([(X1 - .02, 2.02), (39.42, 2.02), (39.42, 7.1)], Profile().by(.03).by(.08, .02).by(0, .13).by(-.05).by(-.02, -.03).by(-.04), ALU, z=.355)


# ---------------------------------------------------------------------------------------------- the sunken court, state of August 2025
RAMP = ((10.5, WALK), (11.2, WALK + .02), (19.1, -3.39), (20.7, -3.39), (26.9, -2.875), (28.1, -2.875), (36.6, -2.17), (38.8, -2.17))      # floor of the ramp, 1 : 12 with two landings
def ramp_z(x): return float(np.interp(x, *zip(*RAMP)))


def low_wall(b, x0, x1, y0, y1, z):
    """Board-marked concrete wall with a pale cap flush with its faces."""
    b.box(x0, x1, y0, y1, WALK - .3, z - .035, CON, skip="TD", collide=True); b.box(x0, x1, y0, y1, z - .035, z, CAP, skip="D", bevel=.008)


def boards(p, a, c, z0, z1, mat=None, lod=MID):
    """Upright cladding between plan points a and c (left to right seen from outside), boards level: the grain of the material runs along the wall."""
    s = float(np.hypot(c[0] - a[0], c[1] - a[1])); p.quad((*a, z0), (*c, z0), (*c, z1), (*a, z1), mat or WOOD, uv=[(z0 - z1, 0), (z0 - z1, s), (0, s), (0, 0)], lod=lod)


def court(b):
    F, KY = WALK, 1.72; steel = dict(h=.87, r=.024, mat=STEEL, post=1.19)
    slab = [(19.02, -2.59), (22.72, -2.59), (22.72, 1.70), (19.02, 1.70)]      # one bay of the floor is of darker concrete
    b.poly([(x, y, F) for x, y in [(7.39, -3.36), (10.5, -3.36), (10.5, -5.0), (11.2, -5.0), (11.2, -3.54), (23.9, -3.54), (23.9, -.38), (36.6, -.38), (36.6, -.62), (38.95, -.62), (39.3, 3.2), (X1, 3.2), (X1, YP), (X0, YP), (X0, 9.98), (7.39, 9.98)]], PAVE, holes=[[(x, y, F) for x, y in slab]])
    b.poly([(x, y, F) for x, y in slab], PAVE, tint=98)
    for x0, x1, y0, y1 in ((7.39, 10.5, -3.36, 9.98), (10.5, X0, -5.0, 9.98), (X0, 11.25, -5.0, -3.54), (X0, 39.35, -3.54, YP), (X1, 39.35, YP, 3.2)): b.collide_quad(*[(x, y, F) for x, y in rect(x0, x1, y0, y1)])      # the short one reaches under the foot of the ramp: no slit between court and ramp
    b.box(X0 - .05, X1 + .05, KY, YP, F - .4, -3.78, CAP, skip="BD", lod=MID, collide=True)                                 # kerb under the glass
    for (xa, za), (xc, zc) in zip(RAMP[1:], RAMP[2:]):
        y0, y1 = (-5.6 if xa > 36 else -5.0), (-3.35 if xa > 36 else -3.54); q = [(xa, y0, za), (xc, y0, zc), (xc, y1, zc), (xa, y1, za)]; b.quad(*q, PAVE); b.collide_quad(*q)
    # the low wall between ramp and court: level beside the benches, then rising with the ramp; the wall at its foot
    with b.lod(MID): low_wall(b, 11.88, 12.2, -3.54, -.46, -3.48); low_wall(b, 12.2, 15.9, -3.54, -3.24, -3.48)
    top = [(15.9, -3.48)] + [(x, z + .17) for x, z in RAMP[2:6]] + [(36.45, ramp_z(36.45) + .17)]
    with b.at(0, 0, 0, rot=90) as p:
        p.slab([(-x, z - .035) for x, z in top] + [(-36.45, F - .75), (-15.9, F - .75)], -3.54, -3.24, CON); p.slab([(-x, z) for x, z in top] + [(-x, z - .035) for x, z in top[::-1]], -3.54, -3.24, CAP)
    for (xa, za), (xc, zc) in zip(top, top[1:]):
        for y in (-3.54, -3.24): b.collide_quad((xa, y, F), (xc, y, F), (xc, y, zc), (xa, y, za)); b.collide_quad((xc, y, F), (xa, y, F), (xa, y, za), (xc, y, zc))
    # retaining wall of the plaza with its dark coping and a rail, upright joints every 1.9 m
    b.box(10.5, 36.75, -5.32, -5.0, F - .75, -2.17, CON, skip="TDFL", collide=True); b.box(10.5, 36.75, -5.60, -4.96, -2.17, -2.02, SLATE, skip="D", lod=MID, collide=True, tint=104)
    with b.at(0, 0, 0, rot=180) as p, p.lod(FINE):
        for k in range(14): x = 11.95 + 1.8954 * k; z = ramp_z(x) - .02; p.quad((-x - .011, 4.996, z), (-x + .011, 4.996, z), (-x + .011, 4.996, -2.18), (-x - .011, 4.996, -2.18), JOINT, tint=4)
        for k in range(25): x = 10.9 + 1.0535 * k; p.quad((-x - .004, 4.957, -2.168), (-x + .004, 4.957, -2.168), (-x + .004, 4.957, -2.022), (-x - .004, 4.957, -2.022), CAP); p.quad((-x - .004, 4.957, -2.0185), (-x + .004, 4.957, -2.0185), (-x + .004, 5.60, -2.0185), (-x - .004, 5.60, -2.0185), CAP)
    with b.lod(FINE): b.handrail([(10.75, -5.40, -2.02), (36.6, -5.40, -2.02)], h=1.0, mat=STEEL, kind="bars", rails=6, post=1.2633, collide=True)
    y = lambda v: [(x, v, ramp_z(x)) for x in (19.1, 20.7, 26.9, 28.1, 36.5)]
    railing(b, [(11.80, -.5, F), (11.80, -3.61, F + .02)] + y(-3.61), collide=True, **steel); railing(b, [(10.75, -4.91, F), (11.2, -4.91, F + .02)] + y(-4.91), **steel); railing(b, [(10.2, -.35, F), (10.2, -2.95, F)], collide=True, **steel)
    # stair from the plaza beside the tower, still the one of 2018: white parapets, twelve risers
    b.garden_wall([(7.575, -6.6), (7.575, -1.8)], -1.05, thick=.25, mat=W, base=F - .9, coping=0); b.garden_wall([(10.375, -6.6), (10.375, -5.0)], -1.05, thick=.25, mat=W, base=F - .9, coping=0)
    b.slab([(-5.0, F - .3), (-3.0, F - .3), (-3.0, F + .35), (-5.0, F + 1.38)], 10.25, 10.5, W); b.collide_box(10.25, 10.5, -5.0, -3.0, F, F + 1.0)
    with b.at(8.975, -6.6, PLAZA, rot=180) as p: p.steps(2.55, 12, rise=(PLAZA - F) / 12, run=.30, mat=STEP, side_mat=W, below=.2)
    for x in (7.80, 10.15): railing(b, [(x, -6.5, PLAZA), (x, -3.05, F)], h=.9, r=.022, mat=STEEL, end=.3)
    # white wall at the south-east end, the straight stair in front of it
    b.garden_wall([(38.90, -2.0), (39.26, 3.15)], -.12, thick=.40, mat=W, base=F - .75, coping=0); b.garden_wall([(38.72, -1.92), (43.6, -3.2)], -.2, thick=.22, mat=W, base=-3.7, coping=0); low_wall_end = [(38.93, -5.6), (38.93, -2.1)]; b.garden_wall(low_wall_end, -1.5, thick=.44, mat=CON, base=-4.75, coping=.035, coping_mat=CAP, over=0)
    with b.at(37.73, -3.35, -2.17, rot=180) as p: p.steps(2.0, 11, rise=(-2.17 - F) / 11, run=.28, mat=STEP, side_mat=CON, below=.2)
    b.slab([(-3.6, F - .75), (-.27, F - .75), (-.27, F + .22), (-3.35, -1.98), (-3.6, -1.98)], 36.45, 36.73, CON); b.collide_box(36.45, 36.73, -3.3, -.27, F, F + 1.2)
    for x in (36.6, 38.55): railing(b, [(x, -4.1, -2.17), (x, -3.35, -2.17), (x, -.27, F)], h=.9, r=.024, mat=STEEL, posts=(0, .75, 2.4, 4.1), end=.3 if x > 37 else 0)
    with b.lod(MID): benches(b); tiers(b)
    canopy(b)
    with b.lod(FINE):
        for x, y, r in ((13.67, -.95, .345), (14.97, -1.45, .10), (25.9, .85, .22)): cover(b, x, y, r)
    b.pit([(7.45, -6.6), (10.5, -6.6), (10.5, -5.6), (38.8, -5.6), (38.8, -2.0), (39.22, 4.6), (X1 - .8, 4.6), (X1 - .8, YP + .9), (X0 + .9, YP + .9), (X0 + .9, 10.9), (6.6, 10.9), (6.6, -.9), (7.45, -1.8)], F - .35)      # its edge lies inside the walls


def cover(b, x, y, r):
    """Round cast iron cover in the paving, gone brown: a rim and rows of short raised bars (photograph of August 2025; what is written on it is left out)."""
    F, k, m = WALK, 40 if r > .3 else 24, "copper_dark"; t = np.linspace(0, 2 * np.pi, k, endpoint=False); ring = lambda q, z: np.c_[x + q * np.cos(t), y + q * np.sin(t), np.full(k, F + z)]; e = .09 * r
    b.poly(ring(r + .03, .003), "stucco_grey"); b.poly(ring(r - e, .005), m, tint=96); A, B, C = ring(r, .011), ring(r - e, .011), ring(r - e, .005)
    for i in range(k): j = (i + 1) % k; b.quad(A[i], A[j], B[j], B[i], m); b.quad(B[i], B[j], C[j], C[i], m, tint=96)
    for n in range(-6, 7):                                          # rows of bars, every other one moved by half a step; the pattern is the same on all sides
        for q in range(-9, 10):
            u, v = .045 * (q + .5 * (n % 2)), .062 * n
            if np.hypot(abs(u) + .011, abs(v) + .022) < r - e - .008: b.box(x + u - .0105, x + u + .0105, y + v - .021, y + v + .021, F + .005, F + .011, m, skip="D", bevel=0)


def benches(b):
    """Planters of board-marked concrete, a wooden bench round the three sides of the alcove."""
    F, zs, k = WALK, -3.63, dict(bevel=0, lod=MID); out = [(17.88, -3.24), (23.9, -3.24), (23.9, -.31), (22.77, -.31), (22.77, -2.59), (19.02, -2.59), (19.02, -.31), (17.88, -.31)]; soil = [(18.08, -3.24), (23.7, -3.24), (23.7, -.51), (22.97, -.51), (22.97, -2.79), (18.82, -2.79), (18.82, -.51), (18.08, -.51)]
    b.extrude(out, F - .3, -3.515, CON, top=False, collide=True, skip=(0,)); b.poly([(x, y, -3.48) for x, y in out], CAP, holes=[[(x, y, -3.48) for x, y in soil]]); b.poly([(x, y, -3.54) for x, y in soil], MULCH)
    for q, s in ((out, 1), (soil, -1)):
        for a, c in zip(q, q[1:] + q[:1]):
            if a[1] == c[1] == -3.24: continue
            a, c = (a, c) if s > 0 else (c, a); b.quad((*a, -3.515 if s > 0 else -3.56), (*c, -3.515 if s > 0 else -3.56), (*c, -3.48), (*a, -3.48), CAP, lod=MID)
    g = np.random.default_rng(5); green = [(18.45, -.95), (18.35, -1.75), (18.55, -2.5), (19.7, -3.02), (20.9, -3.0), (22.0, -3.03), (23.3, -.9), (23.4, -1.7), (23.3, -2.5)]
    for i, (x, y) in enumerate(green): plant_tuft(b, x, y, -3.54, "fern" if i % 3 else "broad", g); plant_tuft(b, x + g.uniform(-.25, .25), y + (.42 if y > -2.6 else 0) + g.uniform(-.05, .05), -3.54, "low", g)
    # bench: seat of three boards an arm, clad front, metal grille in the recess at the foot
    arms = ((90, 17.88, .54, -2.72, -.44), (180, -3.24, .52, -17.34, -12.72), (270, -12.2, .52, .59, 2.72)); W3 = lambda d: [(d * i / 3 + .003, d * (i + 1) / 3 - .003) for i in range(3)]
    for rot, back, d, s0, s1 in arms:                                      # in the frame of each arm: x' along it, y' = 0 at its back, the front toward -y'
        o = {90: (back, 0), 180: (0, back), 270: (-back, 0)}[rot]
        with b.at(*o, 0, rot={90: 270, 180: 180, 270: 90}[rot]) as p:
            a0, a1 = {90: (-s1, -s0 + .52), 180: (s0, s1), 270: (-s1 - .52, -s0)}[rot]
            for y0, y1 in W3(d):
                with p.at(0, 0, 0, rot=90) as q: q.box(-y1, -y0, -a1, -a0, zs - .045, zs, WOOD, skip="D", **k)
            boards(p, (a0 + .03, -d + .04), (a1 - .03, -d + .04), F + .09, zs - .045); grille(p, a0 + .05, a1 - .05, -d + .06, F)
            for e, s in ((a0 + .03, 1), (a1 - .03, -1)): boards(p, (e, -.0) if s > 0 else (e, -d + .04), (e, -d + .04) if s > 0 else (e, 0), F + .09, zs - .045)
            p.collide_box(a0, a1, -d, 0, F, zs)
    for x, y, r in ((17.3, -1.2, 0), (17.3, -2.0, 0), (14.0, -2.7, 0), (15.6, -2.7, 0)): b.mark("seat", x, y, zs, d=(-1, 0, 0) if x > 17 else (0, 1, 0))


def grille(p, x0, x1, y, z):
    """Strip of slotted metal panels, .37 m long and .08 high, in the recess at the foot of the bench."""
    n = max(1, int(round((x1 - x0) / .372))); w = (x1 - x0) / n
    with p.lod(FINE):
        p.quad((x0, y + .012, z), (x1, y + .012, z), (x1, y + .012, z + .092), (x0, y + .012, z + .092), "sign_dark")
        for i in range(n):
            a, c = x0 + i * w + .004, x0 + (i + 1) * w - .004
            for z0, z1 in ((.008, .030), (.056, .084)): p.quad((a, y, z + z0), (c, y, z + z0), (c, y, z + z1), (a, y, z + z1), STEEL)
            for u in (a, c - .02): p.quad((u, y - .001, z + .008), (u + .02, y - .001, z + .008), (u + .02, y - .001, z + .084), (u, y - .001, z + .084), STEEL)


def plant_tuft(b, x, y, z, kind, g):
    """Fern with arching fronds, clump of broad upright leaves, or a low plant: single strips of leaf."""
    n, L, w, rise, V, I = *dict(fern=(12, .56, .070, 1.55), broad=(7, .52, .10, 1.9), low=(7, .22, .09, .9))[kind], [], []
    for i in range(n):
        a = 2 * np.pi * (i + g.uniform(-.3, .3)) / n; l = L * g.uniform(.7, 1.1); d, s = np.array([np.cos(a), np.sin(a), 0]), np.array([-np.sin(a), np.cos(a), 0]); m = 3; k0 = len(V); lean = {"fern": .95, "broad": .55, "low": .9}[kind]
        for j in range(m + 1):
            t = j / m; c = d * l * lean * t + np.array([0, 0, l * rise * (t - .62 * t * t) * .9]); hw = w * .5 * (np.sin(np.pi * min(1, t * .86 + .14)) + .05); V += [c - s * hw, c + s * hw]
        for j in range(m): q = k0 + 2 * j; I += [[q, q + 2, q + 3], [q, q + 3, q + 1]]
    V = np.array(V) + [x, y, z]; I = np.array(I); N = np.cross(V[I[:, 1]] - V[I[:, 0]], V[I[:, 2]] - V[I[:, 0]])[:, 2]; I[N < 0] = I[N < 0][:, ::-1]; b.tris(V, I, LEAF, crease=80, seed=int(g.integers(90, 190)), lod=FINE)


def tiers(b):
    """Wooden tiers that climb beside the ramp, each half a metre above the last; navy steel bar tables with stools fixed to the floor."""
    E, y0 = 36.45, -3.24; T = ((23.9, -.38, -3.58), (26.8, -1.26, -3.06), (31.15, -2.05, -2.53)); foot = (WALK, -3.58, -3.06)
    for i, ((x, y, z), f) in enumerate(zip(T, foot)):
        boards(b, (E, T[i + 1][1] if i < 2 else y0), (E, y), f - .1, z)                    # end beside the stair, seen above its low side wall
        nx, ny = T[i + 1][:2] if i < 2 else (E, y); ring = [(x, y0), (nx, y0), (nx, ny), (E, ny), (E, y), (x, y)] if i < 2 else rect(x, E, y0, y)
        b.poly([(u, v, z) for u, v in ring], WOOD, uv=[(v, u) for u, v in ring]); b.collide_quad(*[(u, v, z) for u, v in rect(x, E, y0, y)]); b.collide_box(x, E, y0, y, f - .1, z)
        for a, c, n in (((x, y), (x, y0), (1, 0)), ((E, y), (x, y), (0, -1))):
            r = [(q[0] + n[0] * .05, q[1] + n[1] * .05) for q in (a, c)]
            if i == 0 and n == (1, 0): boards(b, (x, y), (x, -.31), f, z); continue
            boards(b, a, c, f + .10, z); boards(b, *r, f, f + .105); b.quad((*r[0], f + .10), (*r[1], f + .10), (*c, f + .10), (*a, f + .10), "sign_dark", lod=FINE)
            s = .4; b.quad(*[(q[0] - n[0] * .002, q[1] - n[1] * .002, f + h) for q, h in ((r[0], .080), (r[1], .080), (r[1], .098), (r[0], .098))], "lamp_glow", lod=FINE)
    for x, y0_, y1_, z in ((25.17, -3.12, -1.0, -3.58), (27.95, -3.15, -1.55, -3.06), (29.85, -3.15, -1.55, -3.06)):
        with b.at(x, 0, z) as p: bar_table(p, y0_, y1_)
    for x, y in ((32.3, -2.62), (33.9, -2.68), (35.5, -2.6)):                  # white tables on the uppermost tier
        with b.at(x, y, -2.53) as p:
            p.revolve(prof((.33, .715), (.34, .735), (0, .745)), WH, n=(16, 8, 0), lod=MID, caps=False); p.pipe([(0, 0, .02), (0, 0, .72)], .03, BLK, n=(6, 0, 0), caps=False); p.revolve(prof((.22, 0), (.22, .012), (.03, .035)), BLK, n=(10, 0, 0), lod=FINE, caps=False); p.collide_box(-.25, .25, -.25, .25, 0, .7)
            for s in (-1, 1):
                with p.at(s * .62, 0, 0, rot=90 * s) as c: chair(c)


def bar_table(p, y0, y1):
    """High table of square steel tubes, .86 m, four posts, an open top of level bars; a row of round stools on each side."""
    N, h = "paint_navy", .86
    for x in (-.255, .255):
        for y in (y0 + .035, y1 - .035): p.box(x - .035, x + .035, y - .035, y + .035, 0, h - .06, N, skip="TD", bevel=0, lod=FINE)
        p.box(x - .035, x + .035, y0, y1, h - .06, h, N, bevel=0, lod=FINE); p.box(x - .02, x + .02, y0 + .07, y1 - .07, .10, .14, N, skip="FB", bevel=0, lod=FINE)
    for x in (-.115, .0, .115): p.box(x - .045, x + .045, y0 + .005, y1 - .005, h - .03, h - .004, N, bevel=0, lod=FINE)
    p.box(-.29, .29, y0, y1, h - .12, h, N, skip="D", bevel=0, lod=(1,)); p.collide_box(-.29, .29, y0, y1, 0, h)
    for y in (y0, y1 - .07): p.box(-.22, .22, y, y + .07, h - .06, h, N, skip="LR", bevel=0, lod=FINE)
    n = 4 if y1 - y0 > 2 else 3
    for s in (-1, 1):
        for k in range(n):
            y = y1 - .27 - k * (y1 - y0 - .54) / (n - 1); x = s * .55; p.box(x - .03, x + .03, y - .03, y + .03, 0, .455, N, skip="TD", bevel=0, lod=FINE)
            with p.at(x, y, .455) as q: q.revolve(prof((.168, .0), (.17, .022), (.0, .024)), N, n=(12, 0, 0), lod=FINE, caps=False)
            p.box(min(x, x - s * .28), max(x, x - s * .28), y - .012, y + .012, .10, .125, N, skip="LR", bevel=0, lod=FINE)


def chair(p):
    """Light café chair, seen from the front: seat, back, four legs."""
    for x in (-.19, .19):
        p.pipe([(x, -.19, 0), (x, -.17, .44)], .011, BLK, n=(5, 0, 0), caps=False, lod=FINE); p.pipe([(x, .23, 0), (x, .17, .44), (x, .24, .80)], .011, BLK, n=(5, 0, 0), caps=False, lod=FINE)
    p.box(-.20, .20, -.19, .19, .435, .455, BLK, bevel=0, lod=FINE); p.slab([(.185, .56), (.235, .79), (.25, .79), (.20, .56)], -.19, .19, BLK, lod=FINE)


def canopy(b):
    """White sunshade over the court: level slats 63 mm apart along the hall, hung under pairs of cross tubes, on seven posts that stand on the coping of the plaza."""
    x0, x1, y0, y1, z, yp = 9.86, 36.42, -7.98, -.16, 1.94, -5.33; X = [11.745 + 3.79 * k for k in range(7)]; n = 124; st = (y1 - y0 - .03) / (n - 1); d = .014
    for i in range(n): y = y0 + .015 + i * st; V = [(x, y + v, z + h) for x in (x0, x1) for v, h in ((-.012, 0), (.012, 0), (0, d))]; b.quad(V[0], V[1], V[4], V[3], WH, lod=FINE); b.quad(V[0], V[3], V[5], V[2], WH, lod=FINE); b.quad(V[1], V[2], V[5], V[4], WH, lod=FINE)
    b.box(x0, x1, y0, y1, z, z + d, WH, bevel=0, lod=COARSE, tint=112); b.shadow_box(x0, x1, y0, y1, z, z + .1)
    for k, x in enumerate(X):
        for s in (-.31, .31): b.box(x + s - .05, x + s + .05, y0 + .02, y1 - .02, z + d, z + .27, WH, skip="D", bevel=0, lod=MID)
        if k < 6:
            for s in (-.31, .31): b.box(x + 1.895 + s - .035, x + 1.895 + s + .035, y0 + .02, y1 - .02, z + d, z + .19, WH, skip="D", bevel=0, lod=FINE)
        b.box(x - .09, x + .09, yp - .14, yp + .14, -2.02, z + .30, WH, skip="D", bevel=.012, collide=True); b.box(x - .16, x + .16, yp - .21, yp + .21, -2.02, -2.0, WH, skip="D", bevel=0, lod=FINE)
        b.box(x - .045, x + .045, yp - .23, yp - .14, .62, .87, WH, skip="B", lod=FINE); b.mark("light", x, yp - .2, .6, d=(0, 0, -1), light="spot")
    for y, w in ((-1.0, .065), (yp, .08), (-7.3, .065)): b.box(x0 + .05, x1 - .05, y - w, y + w, z + .27, z + .42, WH, bevel=0, lod=MID)


# ---------------------------------------------------------------------------------------------- lawn side: the curved way down to the plaza
def curved_stairs(b):
    """Two concentric flights (arcs fitted to the lidar, 3 cm): regular steps at both ends of the upper one, big seat steps between, a landing, six more risers."""
    U, L, ZT, ZL = (-1.13, -4.59), (-.3, -6.5), YARD - .01, -1.28; S0, S1 = STEP, "concrete_smooth"
    pt = lambda c, r, a: (c[0] + r * np.cos(np.radians(a)), c[1] + r * np.sin(np.radians(a)))
    def arc(c, r, a0, a1, z, n): return np.array([(*pt(c, r, a), z) for a in np.linspace(a0, a1, n + 1)])
    def flight(c, r0, z0, rise, run, n, a0, a1, mat, last=0):              # a0 > a1; first riser at r0, going down toward the centre; last: the lowest tread reaches to this radius
        m = max(1, int(round((a0 - a1) / 12))); b.grid(np.stack([arc(c, r0 - (n - 1) * run, a0, a1, z0 - n * rise, m), arc(c, r0, a0, a1, z0 - rise * .5, m)], 1), mat, lod=FAR)
        for lv, step in ((0, 2.9), (1, 8.0)):
            m = max(1, int(round((a0 - a1) / step)))
            for i in range(n):
                r, z = r0 - i * run, z0 - i * rise; b.grid(np.stack([arc(c, r, a0, a1, z - rise, m), arc(c, r, a0, a1, z, m)], 1), mat, lod=(lv,))
                e = run if i < n - 1 else r - last if last else 0
                if e: b.grid(np.stack([arc(c, r - e, a0, a1, z - rise, m), arc(c, r, a0, a1, z - rise, m)], 1), mat, lod=(lv,))
        m = max(1, int(round((a0 - a1) / 8)))
        for a, c_ in zip(np.linspace(a0, a1, m + 1), np.linspace(a0, a1, m + 1)[1:]): b.collide_quad(*[(*pt(c, r, q), z) for r, q, z in ((r0 - n * run, a, z0 - n * rise), (r0 - n * run, c_, z0 - n * rise), (r0, c_, z0), (r0, a, z0))][::-1])
    R0, run = 16.79, .361; rise = (ZT - ZL) / 10
    for a0, a1 in ((136.1, 130.1), (90.3, 85.4)): flight(U, R0, ZT, rise, run, 10, a0, a1, S0)
    flight(U, R0, ZT, 2 * rise, 2 * run, 5, 130.1, 90.3, S1, last=R0 - 9 * run)
    for a, s in ((130.1, 1), (90.3, -1)):                                  # sides of the regular steps where they stand above the seats
        for i in range(0, 10, 2):
            r1, r0, z1, z0 = R0 - i * run, R0 - (i + 1) * run, ZT - (i + 1) * rise, ZT - (i + 2) * rise; q = [(*pt(U, r0, a), z0), (*pt(U, r1, a), z0), (*pt(U, r1, a), z1), (*pt(U, r0, a), z1)]; b.quad(*(q if s > 0 else [q[1], q[0], q[3], q[2]]), S0, lod=MID)
    for a, s in ((85.4, 1), (136.1, -1)): q = [(*pt(U, r, a), z) for r, z in ((17.49, -1.0), (19.3, -1.0), (19.3, .15), (18.3, ZT), (17.49, ZT))]; b.poly(q if s > 0 else q[::-1], S1)      # its two ends
    for n, lv in ((8, COARSE), (32, FINE)):
        top = [pt(U, 18.3, a) for a in np.linspace(85.4, 136.1, n)] + [pt(U, R0, a) for a in np.linspace(136.1, 85.4, n)]; b.poly([(*q, ZT) for q in top], PAVE, lod=lv)      # pale landing, 1.5 m wide as in the aerials
        rim = [pt(U, 19.3, a) for a in np.linspace(85.4, 136.1, n)]; b.grid(np.array([[(*q, .15), (*p, ZT)] for q, p in zip(rim, top[:n])]), PAVE, lod=lv)      # apron that dips under the terrace, so that no gap opens where the drawn ground is coarse
        b.grid(np.array([[(*q, -.9), (*q, .15)] for q in rim]), S1, lod=lv)
        mid = [pt(U, R0 - 9 * run, a) for a in np.linspace(85.4, 136.1, n)] + [pt(L, 13.09, a) for a in np.linspace(136, 89, n)]; b.poly([(*q, ZL) for q in mid], PAVE, lod=lv)
    b.collide_quad(*[(*q, ZL) for q in (mid[0], mid[n // 2], mid[n + n // 2], mid[-1])]); b.collide_quad(*[(*q, ZL) for q in (mid[n // 2], mid[n - 1], mid[n], mid[n + n // 2])])
    b.grid(np.stack([arc(U, 17.49, 85.4, 136.1, PLAZA - .75, 14), arc(U, 17.49, 85.4, 136.1, ZT, 14)], 1), CON, lod=MID)
    A = np.linspace(136.1, 85.4, 9)
    for a, c in zip(A, A[1:]):                                             # the terrace edge people walk on: from the first riser well onto the ground behind
        for r0, r1, z1 in ((R0, 18.3, ZT), (18.3, 19.3, .15)): b.collide_quad((*pt(U, r0, a), ZT), (*pt(U, r0, c), ZT), (*pt(U, r1, c), z1), (*pt(U, r1, a), z1))
    flight(L, 13.09, ZL, (ZL - PLAZA) / 6, .388, 6, 136, 89, S0)
    # ends: a low concrete wall beside the bed at the building, the same against the slope at the far end
    for (p0, p1, p2, p3), s in (((pt(U, 17.49, 85.4), pt(U, R0 - 9 * run, 85.4), pt(L, 13.09, 89), pt(L, 11.0, 89)), 1), ((pt(U, 17.49, 136.1), pt(U, R0 - 9 * run, 136.1), pt(L, 13.09, 136), pt(L, 11.0, 136)), -1)):
        for (a, za), (c, zc) in zip(((p0, ZT), (pt(U, R0, 85.4 if s > 0 else 136.1), ZT), (p1, ZL), (p2, ZL)), ((pt(U, R0, 85.4 if s > 0 else 136.1), ZT), (p1, ZL), (p2, ZL), (p3, PLAZA))):
            a, c, za, zc = (a, c, za, zc) if s < 0 else (c, a, zc, za); d = np.subtract(c, a); l = float(np.hypot(*d))
            with b.at(*a, 0, rot=float(np.degrees(np.arctan2(d[1], d[0])))) as p: p.solid(wedge(l, .22, PLAZA - .75, za + .12, zc + .12), CON, crease=20, lod=MID)
            b.collide_quad((*a, za - .5), (*c, zc - .5), (*c, zc + .5), (*a, za + .5)); b.collide_quad((*c, zc - .5), (*a, za - .5), (*a, za + .5), (*c, zc + .5))
    rail = dict(h=.9, r=.024, mat=WH, post=1.5)                           # photograph 027 shows the rails at 86, 130 and 136 degrees and the lift
    for a in (130.1, 90.3): railing(b, [(*pt(U, R0 - .14, a), ZT), (*pt(U, R0 - 9 * run, a), ZL)], end=.38, collide=True, **rail)
    q = [(*pt(U, R0 + .1, 85.9), ZT), (*pt(U, R0 - 9 * run, 85.9), ZL), (*pt(L, 13.09, 89.6), ZL), (*pt(L, 11.15, 89.6), PLAZA)]; railing(b, q, rails=3, collide=True, **rail)
    railing(b, [(*pt(U, R0 + .25, 135.6), ZT), (*pt(U, R0 - .14, 135.6), ZT), (*pt(U, R0 - 9 * run, 135.6), ZL), (*pt(L, 13.09, 135.4), ZL), (*pt(L, 11.15, 135.4), PLAZA)], **rail); railing(b, [(*pt(L, 13.0, 128), ZL), (*pt(L, 11.15, 128), PLAZA)], end=.3, collide=True, **rail); railing(b, [(*pt(L, 13.0, 104), ZL), (*pt(L, 11.15, 104), PLAZA)], end=.3, collide=True, **rail)
    railing(b, [(.46, 10.3, YARD - .3), (.46, 11.1, YARD - .3)], h=1.0, r=.02, rails=4, mat=WH)
    chair_lift(b, [(*pt(U, R0 + .15, 121.5), ZT), (*pt(U, R0 - 9 * run, 121.5), ZL), (*pt(L, 13.09, 120), ZL), (*pt(L, 11.0, 120), PLAZA)])
    ring = [pt(U, 17.0, a) for a in np.linspace(86, 135.5, 18)] + [pt(L, 11.15, a) for a in np.linspace(136, 89, 16)]; b.pit(ring, PLAZA - .3)      # its edge lies under the upper landing


def chair_lift(b, foot):
    """Platform lift along the steps (photograph 027): two white tubes on posts, the platform folded up at the upper end."""
    P = [np.array(q, float) for q in foot]; up = lambda q, h: tuple(q + [0, 0, h])
    for h in (1.07, .78): b.pipe([up(q, h) for q in P], .036, WH, n=(7, 4, 0))
    for q, c, ts in zip(P, P[1:], ((.04, .36, .70, .97), (), (.03, .5, .97))):
        for t in ts: m = q + (c - q) * t; b.pipe([up(m, -.35), up(m, 1.07)], .03, WH, n=(6, 3, 0), caps=False)
    d = P[1] - P[0]; m = P[0] + d * .10
    with b.at(m[0], m[1], P[0][2] - .02, rot=float(np.degrees(np.arctan2(d[1], d[0]))) + 180) as p:
        p.box(-.42, .42, -.30, -.07, .02, 1.0, WH, bevel=.02, lod=MID, collide=True); p.box(-.30, .30, -.312, -.30, .10, .62, "paint_grey", skip="B", bevel=0, lod=FINE); p.box(-.16, .16, -.33, -.30, .78, .92, BLK, skip="B", bevel=0, lod=FINE)


def wedge(l, t, z0, za, zc):
    """Wall piece l long and t thick behind its face, its top rising from za to zc."""
    P = np.array([(x, y, z) for x, zt in ((0, za), (l, zc)) for y in (0, t) for z in (z0, zt)], float); return P, np.array([[0, 4, 5], [0, 5, 1], [6, 2, 3], [6, 3, 7], [1, 5, 7], [1, 7, 3], [4, 6, 7], [4, 7, 5], [2, 0, 1], [2, 1, 3]])


# ---------------------------------------------------------------------------------------------- the sides nobody photographs
def rear(b, low):
    """South-east and north-east. The aerial of 2013 shows a plain white wall under the south-east eave and over the wing, no dark windows: the blind squares of the lawn side go on there."""
    se, ne, G = low.right, low.back, b.ground; X = lambda x: ne.u_of(x, 63.27); Y = lambda y: se.u_of(39.47, y); steel = dict(leaf=Leaf("p", (), hardware=False), mat="paint_grey", depth=.12, use="office"); lou = lambda w, h: Window(w, h, Louver(pitch=.13), frame=.05, mat=ALU, depth=.06)
    for k, y in enumerate(np.arange(22.5, 60, 3.79)): se.put(WINDOW if k in (1, 3) else BLIND, Y(y), 5.22)
    for k, x in enumerate(np.arange(9.0, 28, 3.79)): ne.put(WINDOW if k in (0, 3) else BLIND, X(x), 5.22)
    joints(se, (4.75, 3.2, 1.2), [Y(y) for y in (28, 40, 52)], .3, 7.3); joints(ne, (4.75, 3.2, 1.2), [X(x) for x in (12, 22)], .3, 7.3)
    se.put(Door(1.9, 2.2, leaves=2, **steel), Y(26.6), YARD); b.quad(*[(39.24, 26.6 + v, YARD + z) for v, z in ((-.03, 0), (.03, 0), (.03, 2.2), (-.03, 2.2))], "shadow_void", lod=FINE); se.put(lou(1.8, 1.0), Y(35.5), 2.5); se.put(lou(1.2, .8), Y(47.6), 2.6)
    [b.mark("thing", x, y, z, name="camera") for x, y, z in ((39.47, 26.6, 3.4), (11.9, 63.27, -1.0), (.45, 60.05, 3.7))]      # no cameras at the back
    for y in (17.6, 44.0, 62.0):
        with se.on(Y(y), 0) as p: p.downpipe(float(G(39.7, y)) - .05, 8.2, mat=WH, r=.055, head=False)
    for x in (28.6, 6.0):
        with ne.on(X(x), 0) as p: p.downpipe(DOCK if x > 7.8 else float(G(x, 63.5)), 8.2, mat=WH, r=.055, head=False)
    for x, w, h, z in ((16.4, 2.4, 1.0, 2.4), (20.3, 1.5, .9, 2.4), (25.2, 1.5, .9, 2.4)): ne.put(lou(w, h), X(x), z)
    ne.put(Door(1.0, 2.15, leaves=1, **steel), X(12.9), DOCK + .02); ne.put(Door(1.0, 2.15, leaves=1, **steel), X(22.9), DOCK + .02)
    for x in (12.9, 22.9):
        with ne.on(X(x) + .85, 2.35) as p: p.wall_light()
    b.foot_ok(11, "service doors onto the slab over the dock, behind a guard rail", x=17.9, y=63.27, r=7)
    dock(b, ne)
    # wing at the east corner: roof 7.9, its outer third 0.8 m higher
    ws, wm, wn = 63.2, 68.55, 72.6; o = b.walls([(39.47, ws), (39.47, wm)], 8.06, -1.2, W, closed=False, name="wing"); i = b.walls([(29.6, wm), (29.6, ws)], 8.06, -5.6, W, closed=False, name="wing, yard"); rim = dict(coping=Profile().by(.03).by(0, .07).by(-.03, .01), coping_mat=WH)
    h = b.walls([(39.47, wm), (39.47, wn), (29.6, wn), (29.6, wm)], 8.80, [-1.2, -5.6, -5.6], W, closed=False, name="wing, high part"); b.walls([(29.6, wm), (39.47, wm)], 8.80, 7.8, W, closed=False, name="step of the wing")
    b.flat_roof(rect(29.6, 39.47, 63.27, wm), 7.92, MEMB, parapet=.14, **rim); b.flat_roof(rect(29.6, 39.47, wm, wn), 8.62, MEMB, parapet=.18, **rim)
    joints(o[0], (4.75, 1.2), (3.1,), .3, 7.9); joints(h[0], (4.75, 1.2), (.0,), .3, 8.6); joints(h[1], (5.4, 2.0, -1.4), (3.3, 6.6), -4.6, 8.6); joints(i[0], (5.4, 2.0), (2.6,), -.2, 7.9)
    b.note("Cox Hall: the south-east side is on the aerial of 2013 only (plain white wall under the eave, no dark windows), the north-east side on no photograph; the squares, louvres, exits and down pipes there continue the lawn side")
    b.note("Cox Hall: the slab over the service yard (z -0.14, 4 m deep, along the whole back) and the thin line 1.1 m above its middle are in the lidar; that it roofs the dock of the kitchens and that the line is a guard rail is a guess, so are doors and platform under it")
    b.note("Cox Hall: rail on the coping above the ramp, the stair well beside the tower (as in 2018), low concrete wall and white wall at the south-east end of the court and the depth of the seat tiers are partly hidden on both photographs of 2025")
    b.note("Cox Hall: the wheelchair lift on the curved steps is on photograph 027 (before 2020) and may be gone")
    b.foot_ok(12, "door at the foot of the tower, photograph coxhall/027: garden and brick walk in front", x=1.12, y=3.15, r=2); b.foot_ok(12, "balcony door, photographs coxhall/027 and 015", x=3.05, y=13.0, r=2)
    b.foot_ok(12, "food court door: the court of 2025 leads there, coxhall25/n2", x=37.2, y=3.2, r=4); b.foot_ok(11, "ramp and stair lead onto the deck of Cox Bridge (asbury-bridge), which this check does not see", x=37.2, y=3.2, r=4); b.foot_ok(11, "ramp and stair lead onto the deck of Cox Bridge (asbury-bridge)", x=9.2, y=9.98, r=3); b.foot_ok(8, "white stucco runs down to the paving, coxhall/001 and coxhall25/n1")


DOCK = -.14                                                       # top of the slab over the dock


def dock(b, ne):
    """Loading dock of the kitchens over the service yard (yard about -4.9): platform on the level of the lower floor, two roller doors, one door, steps; over it a slab with a walk along the wall."""
    F = WALK; shut = Panel(2.7, 2.7, "louver", depth=.14)
    for x in (15.2, 19.4): ne.put(shut, ne.u_of(x, 63.27), F)
    ne.put(Door(1.0, 2.15, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", depth=.12, use="office"), ne.u_of(11.9, 63.27), F + .02)
    b.box(10.4, 21.8, 63.27, 65.6, -5.7, F, "concrete_smooth", skip="FD", collide=True)
    b.deck(rect(7.75, 29.6, 63.27, 67.25), DOCK - .42, DOCK, W, top="roof_membrane_grey", under="concrete_smooth", collide=True); b.shadow_box(7.75, 29.6, 63.27, 67.25, DOCK - .42, DOCK)
    for x in (9.0, 13.1, 17.3, 21.6, 25.6): b.box(x - .16, x + .16, 66.72, 67.04, -5.6, DOCK - .42, W, skip="TD", collide=True)
    with b.at(0, 0, DOCK) as p: p.guard_rail([(28.9, 65.1), (8.1, 65.1), (8.1, 63.5)], h=1.07, mat="paint_grey", feet=False)
    for x in (14.0, 16.4, 18.2, 20.6): b.box(x - .1, x + .1, 65.6, 65.72, F - .55, F - .08, BLK, skip="F", bevel=0, lod=FINE)
    with b.at(9.9, 64.4, F, rot=270) as p: p.steps(1.2, 5, rise=.155, run=.3, mat=STEP, side_mat="concrete_smooth", below=.6)
    b.box(9.88, 10.42, 63.8, 65.0, -5.7, F, "concrete_smooth", skip="DR", collide=True); railing(b, [(10.5, 65.5, F), (13.4, 65.5, F)], h=1.05, r=.024, rails=2, mat="paint_grey", collide=True)
    for x in (12.6, 17.3): b.mark("light", x, 64.6, DOCK - .45, d=(0, 0, -1), light="flood")
    for x0, x1, z in ((7.5, 13.0, -4.55), (13.0, 17.0, -4.8), (17.0, 26.0, -5.0), (26.0, 30.5, -4.6)): b.pit(rect(x0, x1, 60.0, 68.2), z, open=False)      # the measured ground is smoothed into the wall there
    # retaining wall with its parapet between the terrace toward Alabama Hall and the yard (white line on the orthophoto of October 2025)
    b.garden_wall([(7.41, 63.2), (7.41, 69.6), (1.8, 72.6), (1.5, 75.6), (-2.7, 75.6), (-4.9, 78.4)], 1.42, thick=.3, mat="concrete_white", base=-5.6, coping=.06, collide=True)


def build():
    b = Building("cox-hall", "Cox Hall", osm=["way/51305052"], origin=(63.03, 174.95), angle=-53.65, floors=(-4.2, .28, 4.47))
    low, r = block(b); tower(b); hall(b); foot(b); lawn_side(b, low); curved_stairs(b); south_corner(b); court(b); rear(b, low)          # everything on the roofs: tools/buildings/roofs/cox-hall.json
    return b


if __name__ == "__main__": build().save(budget=(60000, 10000, 2200), check="--check" in sys.argv)
