"""Test buildings for the materials, written with the kit into .cache/buildings_test. None of them is a real Emory building.
    .cache/tools/venv/Scripts/python.exe -X utf8 tools/buildings/pack/testpieces.py [name…]"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *
import kit.building as KB
import numpy as np

KB.OUT = os.path.join(KB.ROOT, ".cache", "buildings_test")
fan = Fan(rings=((.34, .02), (.62, .06)), spokes=((0, .34, 1, None), (.34, .62, 6, None), (.62, 1, 8, None)))


def base(slug, x, z, angle=-54, floors=(1.4, 5.4)): b = Building(slug, slug, origin=(x, z), angle=angle, datum=0, floors=list(floors)); b.datum = float(b.ground(10, -2)); return b


def marble():
    """Coursed marble, three rows of sash windows with pink surrounds, arched entrance, tile roof on brackets: like the 1919 buildings of the Quad."""
    b = base("test-marble", -60, 0, floors=(-2.0, 1.6, 5.7)); L, D = 34, 15; w = b.walls([(0, 0), (L, 0), (L, D), (0, D)], z1=9.6, mat="marble_slab"); f = w.front
    w.zone(-3, .9, "stucco_cream").band(.9, P.band(.42, .03), "marble_grey").band(1.32, Profile().torus(.28, .16), "marble_white").band(2.35, P.belt(.4, .05), "marble_pink").band(8.7, P.band(.7, .04), "marble_pink")
    win = Window(1.22, 2.35, Sash(3, 2), depth=.28, sill=dict(out=.05, mat="marble_pink"), surround=(P.flat(.1, .02), "marble_pink")); low = Window(1.3, 1.2, Sash(3, 2), depth=.2); us = [17 + s * (3.6 + 3.1 * k) for s in (-1, 1) for k in range(5)]
    f.row(win, 2.75, us=us, use="office"); f.row(win, 6.2, us=us + [17], use="classroom", rooms=2); f.row(low, -.6, us=us, use="lab")
    f.put(Window(2.7, 4.4, Fixed(2, 2), shape="round", fan=fan, div_x=[-.6, .6], surround=(P.architrave(.25, .08), "marble_pink"), depth=.7), 17, 1.6, use="lobby")
    for g in (w.back,): g.row(win, 2.75, n=10, use="office"); g.row(win, 6.2, n=10, use="office")
    for g in (w.left, w.right): g.row(win, 2.75, n=3, use="office"); g.row(win, 6.2, n=3, use="classroom", rooms=3)
    w.quoins(1.35, 8.7, "marble_pink", corners=[0, 1])
    with b.at(17, 0, 1.55) as p: p.steps(4.4, 9, landing=1.0, cheeks=dict(w=.5, h=.5, mat="marble_white"))
    r = b.roof(walls=w, overhang=1.35, z=9.9, pitch=27); r.eaves(w, mat="wood_soffit", brackets=dict(step=1.7, mat="terracotta_cream")) if False else r.eaves(w, mat="wood_soffit", rafters=dict(step=.8)); return b


def panels():
    """Big veined slabs, tall arched windows, tile roof: like Candler Library."""
    b = base("test-panels", -10, 40, floors=(0.5, 4.6)); L, D = 30, 18; w = b.walls([(0, 0), (L, 0), (L, D), (0, D)], z1=11.5, mat="marble_white"); f = w.front
    w.zone(-3, .6, "granite").band(.6, P.watertable(.25, .1), "marble_white").band(4.0, P.belt(.35, .1), "marble_white").band(10.4, P.cornice(.8, .55), "marble_white")
    big = Window(2.6, 5.2, Fixed(4, 6), shape="round", fan=fan, surround=(P.architrave(.25, .08), "marble_white"), key=dict(w=.3, h=.5, out=.1, mat="marble_white"), depth=.35); sq = Window(1.5, 2.1, Sash(3, 2), depth=.3, surround=(P.flat(.15, .03), "marble_pink"))
    f.row(big, 4.7, n=5, use="library", rooms=5); f.row(sq, 1.1, us=[3, 8.9, 21.1, 27], use="office"); f.put(Door(2.0, 2.9, leaf=Leaf("gp", (.6,), muntins=(2, 3)), transom=.5, transom_cols=4), 15, .3)
    w.back.row(big, 4.7, n=5, use="library", rooms=5); w.left.row(sq, 1.1, n=4, use="office"); w.right.row(sq, 1.1, n=4, use="office"); w.left.row(sq, 6.2, n=4, use="classroom", rooms=2); w.right.row(sq, 6.2, n=4, use="classroom", rooms=2)
    r = b.roof(walls=w, overhang=.8, z=11.6, pitch=25); r.eaves(w, mat="paint_white"); return b


def curtain():
    """Glass front, zinc and limestone, flat roof: a modern building."""
    b = base("test-curtain", 60, 40, floors=(.15, 4.4, 8.4)); L, D = 32, 16; ring = [(0, 0), (L, 0), (L, D), (0, D)]; w = b.walls(ring, z1=12.6, mat="limestone"); f = w.front; w.zone(4.3, 12.6, "zinc_panel", only=[1, 2]) if False else None
    f.put(Curtain(20, 11.8, cols=14, rows=[.34, .375, .68, .715], spandrel=(1, 3), doors={6: Leaf("g", (), hand="right"), 7: Leaf("g", (), hand="left")}), 11.5, .15, use="lobby")
    f.row(Window(1.8, 2.4, Fixed(2, 1), mat="aluminium", depth=.2), 1.0, us=[24.5, 28.5], use="office"); f.row(Window(1.8, 2.4, Fixed(2, 1), mat="aluminium", depth=.2), 5.2, us=[24.5, 28.5], use="office"); f.row(Window(1.8, 2.4, Fixed(2, 1), mat="aluminium", depth=.2), 9.2, us=[24.5, 28.5], use="lab")
    for g in (w.left, w.right, w.back):
        for v, u in ((1, "lab"), (5.2, "office"), (9.2, "classroom")): g.row(Window(2.4, 2.1, Fixed(2, 1), mat="bronze_dark", depth=.15), v, n=4 if g is not w.back else 9, use=u)
    b.flat_roof(ring, 12.6); return b


def church():
    b = base("test-church", 60, -10, floors=(.8,)); ring = [(0, 0), (12, 0), (12, 30), (0, 30)]; w = b.walls(ring, z1=9, mat="granite_ashlar"); w.zone(-3, .8, "granite").band(.8, P.watertable(.25, .12), "limestone")
    lan = Window(1.5, 5.2, Fixed(1, 1), shape="gothic", surround=(P.architrave(.25, .06), "limestone"), depth=.45, mat="limestone"); lan.glass = "stained_glass"
    for g in (w.left, w.right): g.row(lan, 2.6, n=6, use="church")
    big = Window(3.6, 6.2, Fixed(3, 1), shape="gothic", surround=(P.architrave(.35, .1), "limestone"), depth=.5, mat="limestone"); big.glass = "stained_glass"; w.front.put(big, 6, 4.2, use="church")
    w.front.put(Door(2.2, 3.0, leaf=Leaf("pp", (.5,)), mat="wood_door"), 6, .8); r = b.roof(walls=w, overhang=.5, z=9.1, pitch=48, gables=[0, 2], mat="roof_slate"); r.eaves(w, mat="wood_soffit"); return b


def concrete():
    b = base("test-concrete", 0, -45, floors=(.2, 4.0, 7.6)); ring = [(0, 0), (26, 0), (26, 14), (0, 14)]; w = b.walls(ring, z1=11.6, mat="concrete_cast"); w.zone(-3, .2, "concrete_smooth")
    big = Window(3.2, 2.2, Fixed(2, 1), mat="bronze_dark", depth=.6); big.glass = "glass_dark"
    for g in (w.front, w.back, w.left, w.right):
        for v in (1.0, 4.8, 8.4): g.row(big, v, n=6 if g in (w.front, w.back) else 3, use="classroom")
    b.flat_roof(ring, 11.6); return b


def dorm():
    b = base("test-dorm", -60, -45, floors=(.9, 3.9, 6.9)); L, D = 36, 13; w = b.walls([(0, 0), (L, 0), (L, D), (0, D)], z1=10, mat="brick_red"); w.zone(-3, .9, "limestone").band(3.7, P.belt(.2, .05), "limestone").band(9.5, P.cornice(.5, .4), "paint_white")
    win = Window(1.0, 1.7, Sash(3, 2), sill=dict(out=.05, mat="limestone"), lintel=dict(h=.25, mat="limestone", splay=.06))
    for g in (w.front, w.back, w.left, w.right):
        for v in (1.7, 4.7, 7.6): g.row(win, v, n=11 if g in (w.front, w.back) else 3, use="bedroom")
    r = b.roof(walls=w, overhang=.5, z=10.1, pitch=35, mat="roof_shingle_grey"); r.eaves(w, mat="paint_white"); return b


if __name__ == "__main__":
    for n in sys.argv[1:] or ["marble", "panels", "curtain", "church", "concrete", "dorm"]:
        try: globals()[n]().save()
        except Exception as e: import traceback; traceback.print_exc(limit=-3)
