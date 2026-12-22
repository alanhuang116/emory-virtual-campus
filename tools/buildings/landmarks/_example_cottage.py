"""Smallest complete example: a square cottage with a hip roof, seven sash windows, a door with a hood, steps. Not a real Emory building."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *


def build():
    b = Building("_example-cottage", "Example cottage", origin=(-15, 0), angle=-54, datum=0, floors=[1.0])
    b.datum = float(b.ground(5, 4))                                              # stand on the lawn: z = 0 is the ground in front
    w = b.walls([(0, 0), (10, 0), (10, 8), (0, 8)], z1=4.2, mat="brick_red")     # counter-clockwise, seen from above
    w.zone(-2, .85, "granite").band(.85, P.watertable(.15, .06), "limestone").band(3.75, P.belt(.2, .06), "limestone")
    win = Window(1.0, 1.7, Sash(3, 2), sill=dict(out=.06, mat="limestone"), lintel=dict(h=.24, mat="limestone", splay=.06), use="office")
    w.front.row(win, v=1.75, us=[2, 8]); w.left.row(win, v=1.75, n=2); w.right.row(win, v=1.75, n=2); w.back.row(win, v=1.75, us=[5])
    w.front.put(Door(1.2, 2.5, leaves=1, leaf=Leaf("gp", (.55,), muntins=(3, 2)), transom=.35, transom_cols=3, hood=dict(kind="tri", mat="paint_white")), 5, 1.0)
    r = b.roof(walls=w, overhang=.6, z=4.2, pitch=32); r.eaves(w, mat="wood_soffit", rafters=dict(step=.6)).gutter(P.gutter(), "copper_brown")
    return b


if __name__ == "__main__": build().save(check=True)
