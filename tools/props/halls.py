"""Things that stand before the halls: the granite block with the hall's name on its sloping top (every hall round the quadrangle has one), and long garden tables of teak.
Read from photographs of the campus; the crest that is cut into the front of the real blocks is left out on purpose."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from kit import *
from materials import ID as I
from furniture import B, INST, R
REG = {}


def prop(name, lods, **kw):
    def deco(f): REG[name] = dict(fn=f, lods=lods, **kw); return f
    return deco


W, D, LO, HI = .45, .50, .47, .66                                                    # width, depth, height at the front and at the back
@prop("plaque_hall", (9, 28, 80, 180), box=(W, .6, D), near=2, shade=.9)
def plaque_hall(q):
    """Sawn granite, 0.47 m high in front and 0.66 m behind; on the slope a dark plate with the name, read by somebody who stands before it."""
    g = I["granite"]; a = np.arctan2(HI - LO, D); m = [box(W, HI, D, .010 if q == 0 else 0, g, foot=True).warp(lambda p: np.c_[p[:, 0], np.where(p[:, 1] > .3, p[:, 1] + (HI - LO) * (p[:, 2:3].ravel() / D - .5), p[:, 1]), p[:, 2]])]
    lay = lambda t: t.rx(-np.degrees(a)).move(0, (LO + HI) / 2, 0); w = W - .07                 # flat things on the slope
    if q < 3: m.append(lay(box(W - .05, .012, D / np.cos(a) - .06, .003 if q == 0 else 0, I["black"])))
    if q < 3: m += [lay(panel(w, w * h, I["signblack"], (0, 0, 0), r).ex(INST).rx(90).move(0, .0135, z)) for h, r, z in ((.2148, (0, .3125, 1, 1), .0), (.0977, (0, 0, 1, .3125), -.085))]
    return join(m)


def _table(q, w, d, h=.76, boards=7, cross=()):
    """Rectangular teak table: boards along its length, `cross` boards across it, square legs, an apron."""
    k = I["teak"]; t = .030; m = []; n = (boards, boards, 1, 1)[q]; s = (d - .004 * (n - 1)) / n; X = [-w / 2, *[x for c in cross for x in (c - .045, c + .045)], w / 2]
    for x0, x1 in zip(X[::2], X[1::2]): m += [B(x1 - x0 - (.004 if cross else 0), t, s, q, k, ((x0 + x1) / 2, h - t, -d / 2 + s / 2 + i * (s + .004)), .003) for i in range(n)]
    m += [B(.086, t, d, q, k, (c, h - t, 0), .003) for c in cross]
    m += [B(.07, h - t, .07, q, k, (x * (w / 2 - .10), 0, z * (d / 2 - .09)), .004, foot=True) for x in (-1, 1) for z in (-1, 1)]
    if q < 3: m += [B(w - .27, .085, .024, q, k, (0, h - t - .085, z * (d / 2 - .09)), .002) for z in (-1, 1)] + [B(.024, .085, d - .25, q, k, (x * (w / 2 - .10), h - t - .085, 0), .002) for x in (-1, 1)]
    return join(m)


@prop("table_long", (9, 28, 75, 150), box=(2.9, .77, 1.05), near=2, shade=1.)
def table_long(q): return _table(q, 2.90, 1.05, .77, 8, (-.05, .05))
@prop("table_mid", (9, 28, 75, 150), box=(1.4, .74, .90), near=2, shade=1.)
def table_mid(q): return _table(q, 1.40, .90, .74, 7)
