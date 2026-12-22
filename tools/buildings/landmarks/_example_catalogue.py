"""Every part of the kit once, on a lawn. Not a building: it is there to look things up and to test the kit.

    python tools/buildings/landmarks/_example_catalogue.py            builds it
    python tools/buildings/camera.py _example-catalogue 0/5/30/10/0/3  shows a piece of it (az/el/dist/x/y/z)"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *
import numpy as np


def build():
    b = Building("_example-catalogue", "Catalogue of the kit", origin=(-15, 0), angle=-54, datum=0, floors=[.6, 5]); b.datum = float(b.ground(20, -5)) + .3
    # ------------------------------------------------ wall of windows, x 0..60
    ring = [(0, 0), (60, 0), (60, 6), (0, 6)]; w = b.walls(ring, z1=9.5, mat="marble_slab"); f = w.front
    w.zone(-3, .6, "granite").band(.6, P.watertable(.2, .1), "marble_white").band(4.6, P.belt(.25, .09), "marble_pink").band(8.9, P.cornice(.6, .5), "marble_white")
    fan = Fan(rings=((.34, .02), (.62, .06)), spokes=((0, .34, 1, None), (.34, .62, 6, None), (.62, 1, 8, None)))
    row = [Window(1.1, 2.2, Sash(4, 3), sill=dict(out=.06), surround=(P.architrave(.16, .05), "marble_pink")),
           Window(1.1, 2.2, Sash(3, 2), sill=dict(out=.05), lintel=dict(h=.28, splay=.09, mat="limestone"), key=dict(w=.18, h=.36, out=.05, mat="limestone")),
           Window(1.1, 2.2, Sash(2, 2), shape="segment", rise=.16, sill=dict(out=.05), shutters=dict(w=.55, mat="paint_black")),
           Window(1.3, 2.4, Casement(2, 2, 4), hood=dict(kind="flat", mat="limestone"), sill=dict(out=.08, h=.12)),
           Window(1.2, 2.2, Sash(3, 3), hood=dict(kind="tri", mat="marble_white")), Window(1.2, 2.2, Sash(3, 3), hood=dict(kind="seg", mat="marble_white")),
           Window(1.8, 2.9, Sash(4, 2), shape="round", fan=fan, surround=(P.architrave(.2, .07), "marble_white"), key=dict(w=.22, h=.4, out=.09, mat="marble_white")),
           Window(2.6, 3.2, Fixed(2, 2), shape="round", fan=fan, div_x=[-.55, .55], surround=(P.flat(.2, .04), "marble_pink")),
           Window(1.6, 3.2, Fixed(4, 6), shape="gothic", surround=(P.architrave(.15, .05), "limestone"), mat="bronze_dark"), Window(1.2, 1.2, Fixed(1, 1), shape="circle", surround=(P.architrave(.16, .05), "marble_white")),
           Window(2.4, 1.5, Fixed(1, 1), div_x=[-.4, .4], mat="aluminium", frame=.05, mullion=.05), Window(1.2, 1.6, Louver()), Niche(1.0, 2.4), Panel(1.2, 2.0, "marble_pink", depth=.03), Panel(1.2, 2.0, "marble_pink", depth=-.03)]
    u = 1.6
    for k, o in enumerate(row): x0, x1, *_ = o.bounds(); u += (x1 - x0) / 2; f.put(o, u, 1.2, use=["office", "classroom", "library", "lab"][k % 4]); u += (x1 - x0) / 2 + 1.55
    f.put(Curtain(9, 3.4, cols=6, rows=[.62, .74], spandrel=(1,), doors={2: Leaf("g", (), hand="right"), 3: Leaf("g", (), hand="left")}), 54.5, .82)
    f.row(Window(1.0, 1.7, Sash(3, 2)), 5.4, us=np.arange(3, 58, 3.0).tolist(), rooms=2, use="office")
    for k, x in enumerate(np.arange(1.5, 20, 3.0)):
        with f.on(x, 4.85) as p: p.pilaster(.5, 4.05, .12, "marble_white", flutes=5 if k % 2 else 0)
    w.right.put(Door(1.9, 3.0, leaf=Leaf("gp", (.68,), muntins=(2, 3)), transom=.5, transom_cols=4), 3, .82); w.left.put(Door(3.2, 2.9, leaf=Leaf("ppp", (.3, .35), handle="knob"), side=.6, transom=.4, transom_cols=6, mat="paint_white"), 3, .82)
    b.flat_roof(ring, 9.5); w.quoins(.85, 4.55, "marble_white", corners=[0, 1])
    # ------------------------------------------------ things standing free, y = -9
    y = -9.0
    for k, o in enumerate(("tuscan", "doric", "ionic", "corinthian")):
        with b.at(2 + k * 2.6, y, 0) as p: p.column(.36, 5.2, o, "marble_white")
    with b.at(13, y, 0) as p: p.balustrade([(0, 0), (6, 0), (6, 3)], .95, "limestone")
    for k, o in enumerate(("urn", "ball", "pineapple", "vase")):
        with b.at(21 + k * 1.4, y, 0) as p: p.urn(1.0, "limestone", kind=o, plinth=.25)
    with b.at(29, y, 0) as p: p.steps(3.0, 5, landing=1.2, cheeks=dict(w=.4, h=.5, mat="granite")); p.handrail([(-1.2, -1.2, 0), (-1.2, -2.6, -.75)], end=.3)
    with b.at(35.5, y, 0) as p: p.steps(2.4, 5, landing=1.0, sides=True)
    with b.at(40.5, y, 0) as p: p.steps(2.4, 5, landing=.6, cheeks=dict(w=.3, h=.25, slope=True)); p.lamp(2.6)
    for k, o in enumerate(("scroll", "console", "block", "ogee", "knee")):
        with b.at(45 + k * .8, y, 2.0) as p: p.box(-.4, .4, 0, .2, -2.2, .3, "stucco_cream"); p.bracket(.2, .5, .7, "terracotta_cream", kind=o)
    with b.at(51, y, 0) as p: p.lamp(3.0, kind="lantern")
    with b.at(52.5, y, 0) as p: p.lamp(3.0, kind="arms")
    with b.at(54.4, y, 2.4) as p: p.box(-1, 1, 0, .2, -2.6, .8, "stucco_cream"); p.wall_lantern(); p.downpipe(-2.3, .5, x=.7)
    with b.at(58, y, 2.5) as p: p.box(-1.8, 1.8, 0, .2, -2.7, .8, "brick_red"); p.awning(2.4, 1.1, .7, "paint_black")
    # ------------------------------------------------ y = -18: arcade with groin vaults, cupolas, pediment, dome
    y = -18.0
    with b.at(0, y, 0) as p:
        with p.shell([(0, 0), (12, 0), (12, 3), (0, 3)], 4.4, -.6, "limestone") as s:
            for x in (2, 6, 10): s.front.put(Void(3.0, 3.6, shape="round", surround=(P.architrave(.22, .05), "limestone")), x, 0)
        p.deck([(-.2, -.2), (12.2, -.2), (12.2, 3.2), (-.2, 3.2)], 4.4, 4.6, "limestone", collide=False)
        for k in range(3): p.vault(k * 4 + .2, k * 4 + 3.8, .4, 3, 2.0, "plaster_ceiling")
    with b.at(17, y, 0) as p: p.box(-3, 3, 0, 1, -.5, 4, "marble_slab", skip="D")
    with b.at(17, y, 4) as p: p.pediment(6, 1.3, "marble_white", tympanum="marble_pink", profile=P.cornice(.4, .35)); p.dentils([(-3, 0), (3, 0)], "marble_white", z=-.12)
    with b.at(25, y, 0) as p: p.revolve(Profile(2.6, -.5).to(2.6, 2.0), "limestone", n=(32, 16, 8), caps=False); p.dome(2.7, 2.0, "roof_copper", z=2.0, ribs=12, top=.5); p.sweep(polygon(2.6, 32), P.cornice(.35, .25), "limestone", z=1.75, closed=True)
    with b.at(31, y, 0) as p: p.cupola(2.4, 2.4, base=1.0, opening=Window(1.1, 1.7, Louver(mat="paint_white"), shape="round"), roof="ogee", pilasters=True)
    with b.at(36, y, 0) as p: p.cupola(2.4, 2.2, sides=8, base=1.0, opening=Window(.6, 1.5, Fixed(2, 4), shape="round"), roof="dome")
    with b.at(41, y, 0) as p: p.box(-1.5, 1.5, 0, .3, -.4, 2, "marble_white", skip="D"); p.letters("CANDLER LIBRARY", .2, "shadow_void", z=1.2); p.letters("1915", .4, "bronze_dark", z=.4, y=0, raised=.03)
    with b.at(46, y, 0) as p: p.solid(boolean(solid_box(-1.5, 1.5, -1.5, 1.5, -.5, 2.5), solid_cylinder((-3, 0, 1.2), (3, 0, 1.2), .8, 40)), "concrete_cast")
    b.garden_wall([(50, y), (55, y), (55, y - 4)], [1.0, 1.0, .5]); b.terrace([(57, y - 3), (62, y - 3), (62, y + 1), (57, y + 1)], .5)
    # ------------------------------------------------ y = -30: roofs
    y = -30.0
    for k, kind in enumerate(("hip", "gable", "mansard", "L")):
        x = k * 14.0; ring = [(x, y), (x + 9, y), (x + 9, y + 6), (x, y + 6)] if kind != "L" else [(x, y), (x + 9, y), (x + 9, y + 9), (x + 5, y + 9), (x + 5, y + 5), (x, y + 5)]; q = b.walls(ring, z1=3, mat="siding_white" if k % 2 else "brick_red"); q.front.row(Window(1.0, 1.5, Sash(3, 2)), .9, n=3)
        if kind == "mansard": r = b.roof(walls=q, overhang=.3, z=3, stages=[stage(run=.8, rise=2.0), stage(pitch=15)], mat="roof_slate"); r.eaves(q, slope=False, mat="paint_white")
        else: r = b.roof(walls=q, overhang=.5, z=3, pitch=35, gables=[1, 3] if kind == "gable" else [], mat="roof_tile" if kind != "gable" else "roof_shingle_grey"); r.eaves(q, mat="paint_white" if kind == "gable" else "wood_soffit", rafters=dict(step=.6) if kind == "hip" else None)
        if kind == "gable": r.dormer(x + 4.5, y + .9, 1.4, 1.2, window=Window(.8, .9, Sash(2, 2), depth=.05))
        if kind == "L":
            with r.on(x + 2.5, y + 1.6) as p: p.skylight(1.0, 1.6, .2, kind="flat")
            with b.at(x + 7, y + 6, r.height(x + 7, y + 6)) as p: p.chimney(.9, .6, 1.4, "brick_red", pots=2)
    return b


if __name__ == "__main__": build().save(budget=(2e5, 5e4, 1e4), check=True)
