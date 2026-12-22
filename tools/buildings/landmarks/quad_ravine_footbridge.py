"""Wooden footbridge from Tull Plaza to the walk north-east of the Modern Languages Building, way 171973379. x from the edge of the plaza to the south-east, y to the left.

MEASURED in the lidar of 2018: both ends, width (1.9 m), height of the deck (-4.36 to -3.92), rails 1.0 to 1.09 m high, the wall of the plaza (4 m) and the bank below. The line of the map lies 2.2 m
too far north-east. SEEN on the aerial: a pale grey strip of weathered boards. GUESSED: trestles, beams and the pickets of the rail (no photograph).
EXTRA: the plaza of the lidar (-4.36) begins at the first point of the line, but the roof of the Quadrangle Energy Plant that serves as the plaza in the game begins 2.6 m farther on; the deck is
drawn longer by this much until the plaza is modelled where it really lies. Set EXTRA to 0 then."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _footbridges import *

EXTRA = 2.75
LINE, S_, Z_, W = [(-23.473 - .6017 * EXTRA, 126.538 + .7987 * EXTRA), (-14.504, 114.633)], [0, EXTRA, EXTRA + 15] if EXTRA else [0, 15], [-4.38, -4.355, -3.915] if EXTRA else [-4.355, -3.915], .95


def build():
    w = Walk("ravine-footbridge", "Footbridge at Tull Plaza", LINE, S_, Z_); b = w.b; L = w.L
    w.deck(W, 0, L, tint=150); S = w.st(0, L, 5); zb = -.32
    for o in (-W + .03, W - .03): w.beam(o, .05, zb, -.03, S, lod=ALL, skip=(0,), tint=146)
    for o in (-.32, .32): w.beam(o, .07, zb, -.04, S, lod=FINE, skip=(0,), caps=False, tint=130)
    for s in (.30, 3.9, 7.7, 11.3): w.bent_(s + EXTRA, W, zb)            # the first one stands close to the wall of the plaza
    w.sill(L - .15, W, zb, -1)
    for o in (-W - .045, W + .045): w.rail(o, .24 if EXTRA else .08, L - .08)
    w.shade(W, 0, L, .32, rails=(-W - .045, W + .045))
    return w.done("Footbridge at Tull Plaza: position, width, heights and the height of the rails are measured; trestles, beams and pickets are the common way to build such a bridge, no photograph was found")


if __name__ == "__main__": build().save(budget=(8000, 1600, 400), check="--check" in sys.argv)
