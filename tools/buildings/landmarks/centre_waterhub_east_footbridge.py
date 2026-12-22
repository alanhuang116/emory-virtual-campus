"""Short wooden footbridge from the outer path of the pond garden to the ring path of the island, way 887077468. s from its east end to the west-north-west, o to the left (south).

MEASURED in the lidar of 2018: both ends, heights (3.68 falling to 3.24), width (about 1.6 m), the pond 2 to 4 m below. GUESSED: everything else (no photograph); it follows the long bridge beside it."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _footbridges import *

LINE, S_, Z_, W = [(-369.0, 853.8), (-376.3, 857.05)], [0, 1.5, 3.5, 6.5, 8], [3.66, 3.57, 3.45, 3.32, 3.24], .82


def build():
    w = Walk("waterhub-east-footbridge", "Pond footbridge (short)", LINE, S_, Z_); b = w.b; L, A = w.L, -1.0                       # the boards begin on the path, 1 m before the bank falls away
    w.deck(W, A, L, along=True, tint=146); S = w.st(A, L, 2.5); zb = -.31
    for o in (-W + .03, W - .03): w.beam(o, .05, zb, -.03, S, lod=ALL, skip=(0,), tint=146)
    w.beam(0, .07, zb, -.04, S, lod=FINE, skip=(0,), caps=False, tint=130)
    for s in (2.6, 5.3): w.bent_(s, W, zb, foot=False)
    w.sill(A + .15, W, zb, 1); w.sill(L - .15, W, zb, -1)
    for o in (-W - .045, W + .045): w.rail(o, A + .08, L - .08, every=2.0, gap=.14)
    w.shade(W, A, L, .32, rails=(-W - .045, W + .045))
    return w.done("Pond footbridge (short): position, width and heights are measured; trestles, beams and rail are guessed")


if __name__ == "__main__": build().save(budget=(8000, 1600, 400), check="--check" in sys.argv)
