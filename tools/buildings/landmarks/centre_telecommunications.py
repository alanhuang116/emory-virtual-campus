"""Telecommunications Building, behind Cox Hall on the service lane beside the hospital tower: a low house of several pieces. In front three flat-roofed blocks in one line, the first of white
stucco with maroon bands and windows of small panes over stepped sills, the second of brick with a pointed gable on its parapet and tall narrow windows, the third lower again; behind them the older
house under a single slope of dark red metal, a flat roof that bridges the passage to the hospital, a stair along a wall down to the yard behind, 2.65 m lower, and a store on that lower level.

Frame: x along the lane to the right (north-east) as you stand before the house, y into the building, z = world height. All roofs and edges from the lidar of 2018 (5 to 10 cm). The west and south faces
of the first two blocks from the only photograph taken in the lane, 140 by 105 pixels, on the campus map (emap/1800); the roofs of the three blocks, the ladder and the copings from a drone photograph
over Cox Hall (studentcenter/138); the back from the aerial photograph of 2025, everything else is a guess and noted as such."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from kit import *
from kit.shapes import box_profile

STUCCO, BRICK, ROOF, WHITE = "stucco_white", "brick_red", "roof_membrane", "paint_white"
RED, DARK = "brick_oxblood", 40                                                                           # maroon bands, sills and lintels
COPE, FLASH = "concrete_cast", "roof_tpo"                                                                 # tops of the long parapets, weathered to a warm grey; turned-up membrane at the foot of a wall
CRIMSON = "brick_oxblood"                                                                                 # the standing seam roof of the old house: an even crimson in the drone photograph


def even(b, a, c, d, e, tint, lod=(0, 1, 2)):
    """A face in the mean colour of its material. The coordinates are so dense that no brick, joint or blotch of the painted wall is left: smooth sheet metal under the same paint, without the white clouds that the
    sun draws on the glossy paints. The second coordinate stays between -32 and 96 m, the packed file holds no more."""
    b.quad(a, c, d, e, CRIMSON, uv=[((p[0] + p[2]) * 100, p[1] * 5) for p in (a, c, d, e)], tint=tint, lod=lod)
AX0, AX1, BX1, CX1, BACK = -6.25, 2.3, 15.1, 22.25, -1.3                                                   # west end, joints between the blocks, east end; their common back
AY, BY, CY = -10.85, -11.1, -10.95                                                                        # the three fronts
LANE = 1.45                                                                                               # the service lane before the house
PANE = .27
SOUTH, EAST, EDGE, WALL = -2.15, 28.0, -2.9, -4.36                                                        # walls of the older house, edge of its flat roof, wall between the two yards


def m2f(u, v): """The old house stands turned by 6.9 degrees against the blocks in front of it."""; return u * .99276 - v * .12014, u * .12014 + v * .99276


def small_panes(w, h, **kw): """Steel window of small square panes in white bars."""; return Window(w, h, Fixed(max(1, round(w / PANE)), max(1, round(h / PANE)), stile=.02), depth=.14, frame=.045, muntin=.022, mat=WHITE, use="office", **kw)


def stepped(f, spans, top, sill, fill=STUCCO):
    """One wide window whose sill climbs in steps, (from, to, height of the sill) along the wall: the grid of the panes runs through behind the pieces of wall that fill its lower corner."""
    u0, u1, z0 = min(q[0] for q in spans), max(q[1] for q in spans), min(q[2] for q in spans); f.put(small_panes(u1 - u0, top - z0), (u0 + u1) / 2, z0)
    with f.on() as p:
        for a, c, z in spans:
            if z > z0 + .01: p.box(a, c, 0, .12, z0, z - sill, fill, skip="BD", bevel=0)
            p.box(a - (.05 if a == u0 else 0), c + (.05 if c == u1 else 0), -.05, .12, z - sill, z + .006, RED, skip="B", tint=DARK, bevel=0)


def block(b, ring, roof, top, mat, joint=None, tint=None, **kw):
    """Walls, roof and parapet of one block. The long parapets in front and behind are half a metre thick under weathered concrete, the short ones thinner under maroon metal (drone photograph).
    joint: the side that stands against the higher neighbour; the roof runs up to that wall and turns up at its foot, there is no parapet."""
    w = b.walls(ring, z1=[roof if i == joint else top for i in range(4)], mat=mat, tint=tint, **kw); q = [np.array(p, float) for p in ring]; c = P.coping(.05, .07); zt = top + c.height; t = [0 if i == joint else (.5, .3)[i % 2] for i in range(4)]
    x0, y0, x1, y1 = q[0][0] + t[3], q[0][1] + t[0], q[2][0] - t[1], q[2][1] - t[2]; r = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; b.poly([(*p, roof) for p in r], ROOF)
    for i in range(4):
        j = (i + 1) % 4; a, e, A, E = q[i], q[j], r[i], r[j]
        if i == joint: k = np.array((-.02 if i == 1 else .02, 0)); b.quad((*(E + k), roof), (*(A + k), roof), (*(A + k), roof + .24), (*(E + k), roof + .24), FLASH); continue
        b.quad((*E, roof), (*A, roof), (*A, top), (*E, top), mat); b.quad((*a, zt), (*e, zt), (*E, zt), (*A, zt), RED if i % 2 else COPE)
        b.sweep([(*E, 0), (*A, 0)], P.coping(.03, c.height), RED if i % 2 else COPE, z=top, lod=FINE)
    n = 0 if joint is None else joint + 1; path = [(*q[(n + i) % 4], 0) for i in range(4)]; b.sweep(path, c, RED, z=top, closed=joint is None, min_out=(0, 0, .3)); return w


def front(b):
    a = block(b, [(AX0, AY), (AX1, AY), (AX1, BACK), (AX0, BACK)], 5.2, 5.95, STUCCO, joint=1, name="white block"); s, w = a.front, a.left; L = w.L
    for z in (4.36, 5.70): a.band(z, box_profile(.045, .27), RED, tint=DARK, sides=[s, w])
    stepped(w, [(L - 2.2, L - .55, 2.0), (L - 2.75, L - 2.2, 2.5), (L - 8.5, L - 2.75, 3.3)], 4.0, .2)
    u = lambda x: x - AX0                                                                                 # south side: the brick of the next block climbs up under the window in steps
    stepped(s, [(.55, u(-2.4), 1.95), (u(-2.4), u(-1.3), 2.5), (u(-1.3), u(.1), 3.2)], 4.0, .16, BRICK)
    s.put(Panel(AX1 - AX0 - .56, .74, BRICK, 0), (.55 + s.L) / 2, 1.2); s.put(Panel(AX1 - .11, 2.05, BRICK, 0), (u(.1) + s.L) / 2, 1.95)

    q = block(b, [(AX1, BY), (BX1, BY), (BX1, BACK), (AX1, BACK)], 6.2, 6.98, BRICK, name="brick block"); f = q.front
    q.band(5.72, box_profile(.04, .27), RED, tint=DARK, sides=[f])
    tall = Window(1.0, 2.7, Fixed(1, 3), depth=.16, frame=.05, mat="bronze_dark", lintel=dict(h=.27, out=.045, mat=RED, ext=.1), sill=dict(h=.1, out=.05, mat="cast_stone"), use="office")
    f.row(tall, v=1.66, us=[x - AX1 for x in (5.1, 8.9, 12.7)])
    g = [(4.6, 6.98), (13.0, 6.98), (9.55, 8.72), (8.25, 8.72)]                                           # the pointed gable: only a wall, the roof behind it is flat
    with b.at(0, BY, 0) as p:
        p.poly([(x, 0, z) for x, z in g], BRICK); p.poly([(x, .46, z) for x, z in g[::-1]], BRICK)
        for (x0, z0), (x1, z1) in zip(g[1:], g[2:] + g[:1]): p.quad((x0, -.05, z0 + .02), (x0, .5, z0 + .02), (x1, .5, z1 + .02), (x1, -.05, z1 + .02), COPE); p.quad((x0, -.05, z0 - .1), (x0, -.05, z0 + .02), (x1, -.05, z1 + .02), (x1, -.05, z1 - .1), RED, lod=MID); p.quad((x1, .5, z1 - .1), (x1, .5, z1 + .02), (x0, .5, z0 + .02), (x0, .5, z0 - .1), COPE, lod=FINE)
    with b.at(AX1, 0, 0, rot=270) as p:                                                                   # wall over the white block, x of this frame = -y: a small dish and switches of the condensing units
        for u, z, k in ((5.4, 6.62, .16), (6.75, 6.5, .26), (8.5, 6.5, .26)): p.junction_box(u, z, k, k, .14, "paint_white"); p.pipe([(u, -.03, z - k / 2), (u, -.03, 5.24)], .016, "aluminium", lod=FINE)

    c = block(b, [(BX1, CY), (CX1, CY), (CX1, BACK), (BX1, BACK)], 5.2, 5.95, BRICK, joint=3, name="last block"); f = c.front
    c.band(5.70, box_profile(.04, .25), RED, tint=DARK, sides=[f, c.right])
    f.put(tall, 16.5 - BX1, 1.75); f.put(Door(1.9, 2.3, leaves=2, leaf=Leaf("p", (), handle="lever"), mat="paint_charcoal", kind="service"), 20.0 - BX1, 1.78)
    c.right.put(Window(1.6, .9, Louver(), depth=.08, frame=.05, mat="aluminium"), 3.6, 3.6)
    for w, us in ((q, (2.6, 9.9)), (c, (3.4,))):                                                          # rain pipes from the scuppers down to the flat strip behind the blocks
        for u in us:
            with w.back.on(u) as p: p.downpipe(4.34, 6.12 if w is q else 5.12, mat="aluminium", r=.045, shoe=True)
    b.note("The brick, the narrow windows and the service door of the third front block are a guess after the second one; the photograph ends there.")


def old_house(b):
    r0, r1, e1, e0 = m2f(.4, .1), m2f(27.9, -4.0), m2f(27.8, 6.05), m2f(.4, 6.05)                         # upper and lower edge of the metal slope
    ring = [(.3, BACK), (CX1, BACK), (CX1, SOUTH), (EAST, SOUTH), (28.1, .5), e1, e0]; hang = .16          # the metal starts under a low kerb of the flat strip
    top = 4.3; w = b.walls(ring, z1=[top] * 4 + [2.45] * 3, mat=STUCCO, name="old house")                 # the flat part stands higher than the eaves
    flat = [(.3, BACK), (CX1, BACK), (CX1, EDGE), (31.25, EDGE), (31.45, .3), (28.1, .5), r1, r0]; b.poly([(*p, top) for p in flat], ROOF); b.quad((*r1, top), (*ring[4], top), (*ring[4], 3.9), (*r1, 3.9), STUCCO, lod=MID)
    b.poly([(*p, 4.05) for p in ((CX1, SOUTH), (EAST, SOUTH), (28.1, .5), (31.45, .3), (31.25, EDGE), (CX1, EDGE))], WHITE)  # the flat roof goes on over the stair and the passage
    for p, r in (((CX1, EDGE), (31.25, EDGE)), ((31.45, .3), (28.1, .5))): b.quad((*p, 4.05), (*r, 4.05), (*r, top), (*p, top), STUCCO)
    n = 8; up = [np.r_[np.array(r0) + (np.array(r1) - r0) * t, top - hang] for t in np.linspace(0, 1, n + 1)]; lo = [np.r_[np.array(e0) + (np.array(e1) - e0) * t, 2.57] for t in np.linspace(0, 1, n + 1)]
    k = np.array(m2f(0, .32)); lo = [q + np.r_[k, -.07] for q in lo]                                      # the metal reaches a foot past the wall
    even(b, up[0], up[-1], lo[-1], lo[0], 255, MID); b.quad(up[0], up[-1], lo[-1], lo[0], "cloth_red", tint=255, lod=(2,))   # the far stage keeps no coordinates and would get the blotches back: there the matt red of a cloth
    b.quad((*r1, top - hang - .02), (*r0, top - hang - .02), (*r0, top), (*r1, top), STUCCO, lod=MID)
    m = 66; nz = np.cross(up[-1] - up[0], lo[0] - up[0]); nz /= np.linalg.norm(nz); side = np.array((np.cos(np.radians(6.9)), np.sin(np.radians(6.9)), 0))
    for i in range(m + 1):                                                                                # standing seams every 0.41 m; the middle stage has every second one as a flat dark line
        a, c = lo[0] + (lo[-1] - lo[0]) * i / m, up[0] + (up[-1] - up[0]) * i / m; h, d = nz * .045, side * .014
        even(b, a - d + h, c - d + h, c + d + h, a + d + h, 255, FINE); even(b, a + d + h, c + d + h, c + d, a + d, 110, FINE); even(b, c - d + h, a - d + h, a - d, c - d, 110, FINE)
        if i % 2: even(b, a - d * 1.6 + h * .9, c - d * 1.6 + h * .9, c + d * 1.6 + h * .9, a + d * 1.6 + h * .9, 60, (1,))
    a, c = lo[0], lo[-1]; dz = np.array((0, 0, .2)); b.quad(c - dz, a - dz, a, c, "copper_dark", lod=MID); b.quad(np.r_[e0, 2.36], np.r_[e1, 2.36], c - dz, a - dz, "wood_soffit", lod=FINE)
    b.poly([(*ring[4], 2.45), (*e1, 2.45), (*e1, 2.57), (*ring[4], 3.92)], STUCCO); b.poly([(*e0, 2.45), (*ring[0], 2.45), (*ring[0], top), (*r0, top), (*r0, top - hang), (*e0, 2.57)], STUCCO, lod=MID)
    b.poly([(AX0, BACK, top), (.3, BACK, top), (.3, .04, top), (AX0, -.77, top)], ROOF)
    b.walls([(AX0, -.77), (AX0, BACK)], z1=top, mat=STUCCO, closed=False, name="gap beside Cox Hall")
    w[2].row(Window(1.5, .5, Fixed(3, 1), depth=.1, frame=.05, mat=WHITE, use="office"), v=3.3, us=[1.5, 4.1])
    w[5].put(Door(1.9, 2.2, leaves=2, leaf=Leaf("gp", (.55,), handle="pull"), mat="paint_grey"), 3.4, -.98); w[5].put(Window(1.6, 1.0, Fixed(3, 2), depth=.12, frame=.05, mat=WHITE, use="office"), 7.0, .3)
    w[5].row(Window(1.5, .9, Fixed(3, 2), depth=.12, frame=.05, mat=WHITE, use="office"), v=.95, us=[11.6, 14.4]); w[5].put(Window(1.1, .7, Louver(), depth=.08, frame=.05, mat="aluminium"), 18.9, 1.2)   # over the roof of the store
    w[5].put(Door(.95, 2.05, leaves=1, leaf=Leaf("p", (), handle="lever", plate=False), mat="paint_grey", kind="service"), 16.6, .02)
    w[4].put(Window(1.2, 1.0, Fixed(2, 2), depth=.12, frame=.05, mat=WHITE, use="office"), 3.2, .3); w[4].put(Window(.9, .6, Louver(), depth=.08, frame=.05, mat="aluminium"), 6.4, .7)
    for u, z in ((.5, -.98), (9.6, -.98), (24.9, -.08)):
        with w[5].on(u) as p: p.downpipe(z + .02, 2.33, mat="aluminium", r=.045, head=False, shoe=True)
    b.note("Walls, windows, doors and rain pipes of the older house are a guess, there is no photograph of them; its roof and the flat roof over the passage to the hospital are measured.")


def stair(b):
    """From the yard before the house down to the yard behind it, 2.65 m lower: two flights with a landing between them, along a wall that carries a railing. The lidar saw every second step."""
    y, w = (SOUTH + WALL) / 2, SOUTH - WALL - .1
    with b.at(23.1, y, 1.93, rot=90) as p: p.steps(w, 8, rise=.178, run=.285, landing=.4, mat="step_concrete")
    with b.at(25.495, y, .506, rot=90) as p: p.steps(w, 7, rise=.175, run=.285, landing=1.25, mat="step_concrete")
    b.garden_wall([(23.5, WALL), (31.35, WALL)], top=[2.04, 2.36], base=-1.3, mat="concrete_cast", thick=.2, coping=.08)
    b.garden_wall([(31.35, WALL + .1), (31.58, .4)], top=4.3, base=-1.3, mat=STUCCO, thick=.2, coping=0)
    b.handrail([(23.55, WALL, 2.04), (31.3, WALL, 2.36)], h=.98, kind="bars", rails=3, mat="paint_grey", post=1.55, flange=False, n=(6, 4, 4), collide=True)
    b.handrail([(23.5, SOUTH - .12, 1.93), (25.495, SOUTH - .12, .506), (26.745, SOUTH - .12, .506), (28.455, SOUTH - .12, -.719)], h=.9, mat="paint_grey", post=1.6, end=.25, flange=False, n=(6, 4, 4))
    b.note("The stair, its landing, the wall and the railing on it are measured; what they are made of is a guess.")


def store(b):
    """The part one floor down: its flat roof lies level with the yard, its wall rises from the lane behind Cox Hall."""
    pts = [(-1.35, 9.35), (.35, 9.35), (.35, 6.1), (17.6, 6.1), (17.6, 9.0), (13.45, 9.0), (13.45, 14.75), (-1.35, 14.75)]; ring = [m2f(*p) for p in pts]; z = lambda v: -.12 + .06 * max(0, v - 7.5)
    e = [z(v) + .1 for _, v in pts]; n = len(ring); w = b.walls(ring, z1=[min(e[i], e[(i + 1) % n]) for i in range(n)], z0=-6.0, mat="stucco_grey", name="store")
    for part in ([(.35, 6.1), (17.6, 6.1), (17.6, 7.5), (.35, 7.5)], [(.35, 7.5), (17.6, 7.5), *pts[4:], *pts[:2]]): b.poly([(*m2f(u, v), z(v)) for u, v in part], ROOF)      # level beside the old house, then a gentle slope
    inner = offset_ring(np.array(ring), -.16)
    for i in range(n):                                                                                    # a low metal edge; the lidar has no parapet here
        j = (i + 1) % n
        if abs(e[i] - e[j]) > .01: lo = min(e[i], e[j]); hi = i if e[i] > e[j] else j; b.poly([(*ring[i], lo), (*ring[j], lo), (*ring[hi], e[hi])], "stucco_grey")
        if i != 2: b.quad((*ring[i], e[i]), (*ring[j], e[j]), (*inner[j], e[j]), (*inner[i], e[i]), "aluminium", lod=MID); b.quad((*inner[j], e[j] - .13), (*inner[i], e[i] - .13), (*inner[i], e[i]), (*inner[j], e[j]), "aluminium", lod=MID)
    f = w[6]; steel = Door(1.9, 2.2, leaves=2, leaf=Leaf("p", (), handle="lever"), mat="paint_grey", kind="service"); g = Window(2.6, 1.1, Louver(), depth=.1, frame=.05, mat="aluminium")
    f.put(steel, 4.2, -4.86); f.put(steel, 10.6, -4.86); f.put(g, 7.4, -2.6); f.put(g, 12.9, -2.6); w[7].put(g, 2.7, -2.6)
    for u in (1.2, 8.9):
        with f.on(u) as p: p.downpipe(-4.84, .1, mat="aluminium", r=.05, shoe=True)
    b.note("Doors, grilles and rain pipes in the lower walls towards the lane behind Cox Hall are a guess.")


def build():
    b = Building("telecommunications", "Telecommunications Building", osm=["way/112912641"], origin=(144.65, 186.08), angle=28.5, floors=(-4.9, 1.55)); b.thrift = "far"; b.entrance = m2f(24.4, 6.05)
    front(b); old_house(b); stair(b); store(b); return b


if __name__ == "__main__": build().save(check=True)
