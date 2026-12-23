"""Long wooden footbridge over the pond in the garden south of the towers at the north-west corner, way 887077472. s along the walk from its north end, o to the left (east).

MEASURED in the lidar of 2018: the bent line, width (2.3 m), the even fall from 1.75 to -0.40, rails about 1.0 m high on both sides, the pond below. SEEN on the aerial of 2021: a pinkish-beige deck whose
boards run lengthwise, with a cross board about every 3 m. GUESSED: posts, beams and the kind of the rail (no photograph)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _footbridges import *

LINE = [(-400.3, 873), (-399.6, 869.5), (-398.9, 866), (-398.5, 862), (-398.6, 858), (-399.0, 854), (-399.9, 850), (-401.4, 846), (-403.5, 842.3), (-405.9, 839), (-408.8, 836), (-411.5, 833.6)]
P = np.array(LINE, float); _d = np.gradient(P, axis=0); LINE = P + np.c_[-_d[:, 1], _d[:, 0]] / np.linalg.norm(_d, axis=1)[:, None] * .20; S_, Z_, W = [-1, 7, 17, 27, 37, 45, 47.6], [1.84, 1.44, .93, .42, -.09, -.42, -.49], 1.02                             # the lidar has the deck from -0.95 to 1.35


def build():
    w = Walk("waterhub-west-footbridge", "Pond footbridge (long)", LINE, S_, Z_); b = w.b; A, L, E = .45, w.L + 2.1, w.L - 1.6           # E: from here on the boards run along the edge of the terrace, which lies to their right
    w.deck(W, A, L, along=True, tint=146); n = int(round((L - A) / 3)); T = np.linspace(A, L, n + 1); zb = -.31
    for s in T[1:-1]:                                          # cross boards over the trestles
        with b.at(*w.P(s, 0), rot=w.ang(s)) as p: p.box(-.075, .075, -W, W, -.03, .003, WOOD, skip="FBD", bevel=0, lod=FINE, tint=150)
    for o in (-W + .03, W - .03):
        for l, k in ((0, 3), (1, 6), (2, 9)): w.beam(o, .05, zb, -.03, w.st(A, L, k), lod=(l,), skip=(0,), tint=146, caps=l == 0)
    for o in (-.34, .34): w.beam(o, .07, zb, -.04, w.st(A, L, 3), lod=FINE, skip=(0,), caps=False, tint=130)
    for s in T[1:-1]: w.bent_(s, W, zb, foot=False)
    w.sill(A + .1, W, zb, 1); w.sill(L - .1, W, zb, -1)
    w.rail(-W - .045, A + .08, E, every=2.0, gap=.14); w.rail(W + .045, A + .08, L - .08, every=2.0, gap=.14)
    w.shade(W, A, L, .32, step=8, rails=(-W - .045, W + .045))
    return w.done("Pond footbridge (long): line, width, fall and the height of the rails are measured; trestles, beams and pickets are guessed")


if __name__ == "__main__": build().save(budget=(8000, 2000, 500), check="--check" in sys.argv)
