"""Footbridge from the terrace of the towers in the north-west corner over two garden paths to the walk above the pond garden, way 887077469 (missing in bridges.pkl). s from its west end, o to the left (north).

MEASURED in the lidar of 2018: the line, height with its camber (8.74 - 8.88 - 8.66), width (about 2.6 m), 5 to 6 m of free height, the sheer drop of 4.3 m on the south side of the walk east of the free span.
SEEN on the aerial of 2021: a pale concrete deck. A thin metal rail is certain (single returns 1.05 to 1.18 m above the deck), its form is GUESSED, as are the beams and the walls."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _footbridges import *

LINE = [(-401.6, 885.45), (-397.4, 884.65), (-393.1, 883.8), (-389.2, 882.9), (-385.4, 881.6), (-382.0, 879.7), (-378.6, 877.5), (-375.4, 875.0), (-371.8, 873.0)]
S_, Z_ = [0, 3, 5, 7, 9, 10.5, 12, 14, 16, 34], [8.74, 8.78, 8.82, 8.865, 8.875, 8.83, 8.76, 8.71, 8.66, 8.66]
W, E, A0 = 1.3, 15.6, -.66                                     # half width; end of the free span: behind it the walk lies on a bank between walls; west end of the slab (its wall stands clear of the brick path below)
PAVE, WALL, RUST = "walk_concrete", "concrete_cast", "paint_charcoal"


def build():
    w = Walk("waterhub-north-footbridge", "Footbridge to the towers terrace", LINE, S_, Z_); b = w.b; L = w.L
    w.deck(W, A0, L, mat=PAVE, t=.16, step=1.9); zt = -.16; h = .58
    for o in (-W + .07, W - .07):                              # low kerbs with the posts of the rail on them
        for l, k in ((0, 1.9), (1, 3.8), (2, 8)): w.beam(o, .14, -.01, .09, w.st(A0, L, k), PAVE, lod=(l,), tint=136, skip=(2,), caps=l == 0)
    T = w.st(A0 + .1, E, 2.2)
    for o in (-.85, .85): ibeam(w, o, T, zt, h, fl=.11, mat=RUST, tint=140)
    for s in np.linspace(1.6, E - 1.4, 5): w.block(s, 0, .06, 1.66, zt - h + .10, zt - .12, RUST, lod=FINE, tint=130)
    w.sill(-.48, W + .1, zt - h, 1, mat="concrete_stained", t=.36, foot=.8, back=h); w.sill(E - .1, W + .1, zt - h, -1, mat="concrete_stained", t=.36, foot=.8, back=h)
    # ------------------------------------------------------------ the bank behind the free span: a wall toward the garden, a lower one toward the slope
    S = w.st(E - .25, L, 2.0)
    for sd in (-1, 1):
        o = sd * (W - .012); g = np.array([w.low(s, sd * (W + .6), .4) for s in S]) - .7; zt_ = w.H(S) - .14; lo = np.minimum(g, zt_ - .3)
        b.grid(np.stack([w.P(S, o, lo, False), w.P(S, o, zt_, False)], 1), WALL, flip=sd > 0); a, c = w.P(S, o, lo, False), w.P(S, o, zt_, False)
        for i in range(0, len(S) - 1): b.collide([a[i], a[i + 1], c[i + 1], c[i]], [[0, 1, 2], [0, 2, 3]])
    e = np.array([-W, W]); c = np.vstack([w.P(L, e, np.array([w.low(L, -W, .5), w.low(L, W, .5)]) - .6, False), w.P(L, e[::-1], w.H(L) - .14, False)]); b.poly(c, WALL, lod=MID)
    # ------------------------------------------------------------ rail
    w.cables(-W + .07, A0 + .1, L - .1); w.cables(W - .07, A0 + .1, 18.0)
    w.shade(W, A0, E, .7, step=4, deep=False); A = [w.P(s, o, z) for s in (A0, -.3) for o, z in ((W, -8), (-W, -8), (-W, -.1), (W, -.1))]; F = [[0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7], [0, 3, 2], [0, 2, 1], [4, 5, 6], [4, 6, 7]]; b.shadow(np.array(A), np.array(F))
    q = np.linspace(E - .3, L, 6)
    for s0, s1 in zip(q[:-1], q[1:]): b.shadow(np.array([w.P(s, o, z) for s in (s0, s1) for o, z in ((W, -7.0), (-W, -7.0), (-W, -.1), (W, -.1))]), np.array(F))
    return w.done("Footbridge to the towers terrace: line, heights, width and the drop beside the walk are measured; beams, walls and the wires of the rail are guessed")


if __name__ == "__main__": build().save(budget=(8000, 1600, 400), check="--check" in sys.argv)
