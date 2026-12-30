"""Telecommunications Building, behind Cox Hall on the service lane beside the hospital tower: a low house of several pieces. In front three flat-roofed blocks in one line, the first of white
stucco with maroon bands and windows of small panes over stepped sills, the second of brick with a pointed gable on its parapet and tall narrow windows, the third lower again; behind them the older
house under a single slope of dark red metal, a flat roof that bridges the passage to the hospital, a stair along a wall down to the yard behind, 2.65 m lower, and a store on that lower level.

Frame: x along the lane to the right (north-east) as you stand before the house, y into the building, z = world height. All roofs and edges from the lidar of 2018 (5 to 10 cm). The west and south faces
of the first two blocks from the only photograph there is, 140 by 105 pixels, on the campus map (emap/1800); everything else is a guess and noted as such."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from kit import *
from kit.shapes import box_profile

STUCCO, BRICK, ROOF, METAL, WHITE = "stucco_white", "brick_red", "roof_membrane", "roof_metal_red", "paint_white"
RED, DARK = "brick_oxblood", 40                                                                           # maroon bands, sills and lintels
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


def block(b, ring, roof, top, mat, tint=None, **kw):
    w = b.walls(ring, z1=top, mat=mat, tint=tint, **kw); b.flat_roof(ring, roof, ROOF, parapet=top - roof, thick=.3, wall_mat=mat, coping=P.coping(.05, .07), coping_mat=RED); return w


def front(b):
    a = block(b, [(AX0, AY), (AX1, AY), (AX1, BACK), (AX0, BACK)], 5.2, 5.95, STUCCO, name="white block"); s, w = a.front, a.left; L = w.L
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
        p.poly([(x, 0, z) for x, z in g], BRICK); p.poly([(x, .3, z) for x, z in g[::-1]], BRICK)
        for (x0, z0), (x1, z1) in zip(g[1:], g[2:] + g[:1]): p.quad((x0, -.05, z0 + .02), (x0, .35, z0 + .02), (x1, .35, z1 + .02), (x1, -.05, z1 + .02), RED); p.quad((x0, -.05, z0 - .1), (x0, -.05, z0 + .02), (x1, -.05, z1 + .02), (x1, -.05, z1 - .1), RED, lod=MID); p.quad((x1, .35, z1 - .1), (x1, .35, z1 + .02), (x0, .35, z0 + .02), (x0, .35, z0 - .1), RED, lod=FINE)
    for x, y, w, d in ((5.55, -9.05, 2.3, 2.3), (12.1, -6.55, 1.8, 1.5)):
        with b.at(x, y, 6.2) as p: p.equipment(w, d, 1.5)
    with b.at(9.2, -4.2, 6.2) as p: p.exhaust_fan()

    c = block(b, [(BX1, CY), (CX1, CY), (CX1, BACK), (BX1, BACK)], 5.2, 5.95, BRICK, name="last block"); f = c.front
    c.band(5.70, box_profile(.04, .25), RED, tint=DARK, sides=[f, c.right])
    f.put(tall, 16.5 - BX1, 1.75); f.put(Door(1.9, 2.3, leaves=2, leaf=Leaf("p", (), handle="lever"), mat="paint_charcoal", kind="service"), 20.0 - BX1, 1.78)
    c.right.put(Window(1.6, .9, Louver(), depth=.08, frame=.05, mat="aluminium"), 3.6, 3.6)
    b.box(15.4, 19.7, -10.2, -7.6, 5.2, 6.4, "metal_panel_light", skip="D")                               # raised piece of the roof
    b.note("The brick, the narrow windows and the service door of the third front block are a guess after the second one; the photograph ends there.")


def old_house(b):
    r0, r1, e1, e0 = m2f(.4, .1), m2f(27.9, -4.0), m2f(27.8, 6.05), m2f(.4, 6.05)                         # upper and lower edge of the metal slope
    ring = [(.3, BACK), (CX1, BACK), (CX1, SOUTH), (EAST, SOUTH), (28.1, .5), e1, e0]
    top = 4.3; w = b.walls(ring, z1=[top] * 4 + [2.45] * 3, mat=STUCCO, name="old house")                 # the flat part stands higher than the eaves
    flat = [(.3, BACK), (CX1, BACK), (CX1, EDGE), (31.25, EDGE), (31.45, .3), (28.1, .5), r1, r0]; b.poly([(*p, top) for p in flat], ROOF); b.quad((*ring[4], top), (*r1, top), (*r1, 3.9), (*ring[4], 3.9), STUCCO, lod=MID)
    b.poly([(*p, 4.05) for p in ((CX1, SOUTH), (EAST, SOUTH), (28.1, .5), (31.45, .3), (31.25, EDGE), (CX1, EDGE))], WHITE)  # the flat roof goes on over the stair and the passage
    for p, r in (((CX1, EDGE), (31.25, EDGE)), ((31.45, .3), (28.1, .5))): b.quad((*p, 4.05), (*r, 4.05), (*r, top), (*p, top), STUCCO)
    n = 8; up = [np.r_[np.array(r0) + (np.array(r1) - r0) * t, top] for t in np.linspace(0, 1, n + 1)]; lo = [np.r_[np.array(e0) + (np.array(e1) - e0) * t, 2.62] for t in np.linspace(0, 1, n + 1)]
    k = np.array(m2f(0, .32)); lo = [q + np.r_[k, -.07] for q in lo]                                      # the metal reaches a foot past the wall
    for i in range(n): b.quad(up[i], up[i + 1], lo[i + 1], lo[i], METAL, uv=[(i * 3.4, 6.2), (i * 3.4 + 3.4, 6.2), (i * 3.4 + 3.4, 0), (i * 3.4, 0)])
    a, c = lo[0], lo[-1]; dz = np.array((0, 0, .2)); b.quad(c - dz, a - dz, a, c, "copper_dark", lod=MID); b.quad(np.r_[e0, 2.36], np.r_[e1, 2.36], c - dz, a - dz, "wood_soffit", lod=FINE)
    b.poly([(*ring[4], 2.45), (*e1, 2.45), (*e1, 2.62), (*ring[4], 4.1)], STUCCO); b.poly([(*e0, 2.45), (*ring[0], 2.45), (*ring[0], top), (*r0, top), (*e0, 2.62)], STUCCO, lod=MID)
    b.poly([(AX0, BACK, top), (.3, BACK, top), (.3, .04, top), (AX0, -.77, top)], ROOF)
    b.walls([(AX0, -.77), (AX0, BACK)], z1=top, mat=STUCCO, closed=False, name="gap beside Cox Hall")
    w[2].row(Window(1.5, .5, Fixed(3, 1), depth=.1, frame=.05, mat=WHITE, use="office"), v=3.3, us=[1.5, 4.1])
    w[5].put(Door(1.9, 2.2, leaves=2, leaf=Leaf("gp", (.55,), handle="pull"), mat="paint_grey"), 3.4, -.98); w[5].put(Window(1.6, 1.0, Fixed(3, 2), depth=.12, frame=.05, mat=WHITE, use="office"), 7.0, .3)
    b.note("Walls, windows and the entrance of the older house are a guess, there is no photograph of them; its roof and the flat roof over the passage to the hospital are measured.")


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
    w = b.walls(ring, z1=.62, z0=-6.0, mat="stucco_grey", name="store"); b.poly([(*m2f(u, v), z(v)) for u, v in pts], ROOF)
    inner = offset_ring(np.array(ring), -.25); n = len(ring)
    for i in range(n): j = (i + 1) % n; b.quad((*ring[i], .62), (*ring[j], .62), (*inner[j], .62), (*inner[i], .62), "aluminium", lod=MID); b.quad((*inner[j], -.15), (*inner[i], -.15), (*inner[i], .62), (*inner[j], .62), "stucco_grey", lod=MID)
    f = w[6]; steel = Door(1.9, 2.2, leaves=2, leaf=Leaf("p", (), handle="lever"), mat="paint_grey", kind="service"); g = Window(2.6, 1.1, Louver(), depth=.1, frame=.05, mat="aluminium")
    f.put(steel, 4.2, -4.86); f.put(steel, 10.6, -4.86); f.put(g, 7.4, -2.6); f.put(g, 12.9, -2.6)
    b.note("Doors and grilles in the lower wall towards the lane behind Cox Hall are a guess.")


def build():
    b = Building("telecommunications", "Telecommunications Building", osm=["way/112912641"], origin=(144.65, 186.08), angle=28.5, floors=(-4.9, 1.55)); b.thrift = "far"; b.entrance = m2f(24.4, 6.05)
    front(b); old_house(b); stair(b); store(b); return b


if __name__ == "__main__": build().save(check=True)
