"""The small fountain on the plaza of Emory Village, in front of 1593 North Decatur Road: a round rendered basin and a carved stone bowl on a square pedestal.

Frame: origin in the middle of the basin, turned like the shop front behind it (quad_village_corner.py): x to the west along the front, y toward the shop, z = world height.
Place, size and heights from four pictures of 2017 to 2025 with solved cameras (2.7 to 3 px) and the lidar of 2018; the masks sit over the corners of the pedestal in two of them.
Newest state: white render with runs of rain, bare weathered stone.  A model with water has no windows, so it is a file of its own."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, ".."), HERE]
import numpy as np
from kit import *

RIM, SOIL, POOL, FOOT, TOP = -8.96, -9.44, -9.17, -8.89, -8.39                            # rim of the basin, paving, water, foot and rim of the bowl
RO, RI = 1.53, .985
STONE, MASK, WALL = "concrete_stained", "cast_stone", "stucco_streaked"
ring = lambda n: np.linspace(0, 2 * np.pi, n + 1)


def turned(p, rows, n, mat, wob=0.0, seed=1, **k):
    """Smooth skin through (radius, height) rows, bottom to top as seen from outside; wob: unevenness of the hand-made render."""
    t = ring(n); w = np.zeros((n + 1, len(rows)))
    if wob:
        g = np.random.default_rng(seed)
        for j in range(len(rows)): w[:, j] = sum(np.sin(t * f + a) * s for f, a, s in zip((2, 5, 9, 14), g.uniform(0, 6.28, 4), (.4, .5, .6, .5))) * wob * (j > 0)
    p.grid(np.array([[((r + w[i, j]) * np.cos(a), (r + w[i, j]) * np.sin(a), z + w[i, j] * .6) for j, (r, z) in enumerate(rows)] for i, a in enumerate(t)]), mat, **k)


def basin(b):
    """Wall, overhanging rim with rounded edges, dark inner face, water."""
    for l, n, wob in (((0,), 48, .0035), ((1,), 16, 0), (FAR, 8, 0)):
        turned(b, [(1.497, SOIL - .45), (1.497, SOIL + .03), (1.497, -9.07)], n, WALL, lod=l)
        o = [(1.494, -9.078), (1.522, -9.074), (RO, -9.055), (RO + .002, RIM - .025), (RO - .008, RIM - .006), (RO - .026, RIM)] if l == (0,) else [(1.494, -9.075), (RO, -9.07), (RO, RIM)]
        i = [(1.25, RIM + .004), (RI + .035, RIM - .004), (RI + .010, RIM - .012), (RI, RIM - .035), (RI + .004, -9.065), (RI + .022, -9.075)] if l == (0,) else [(RI, RIM), (RI + .01, -9.075)]
        if l == FAR: o, i = o[1:], i[:1]
        turned(b, o + i, n, "stucco_white", wob, tint=122, lod=l, **({} if l == (0,) else dict(sharp_v=[len(o) - 1, len(o)][:1 if l == FAR else 2])))
        if l != FAR: turned(b, [(RI + .02, -9.07), (RI + .012, POOL - .03)], n, "concrete_mossy", tint=70, lod=l)
        t = ring(n)[:-1]; m = len(t); r = RI + .015
        if l == (0,):                                                                       # rings of small cells: still water, a little livelier round the pedestal
            R = (r, .72, .46, .20); V = np.vstack([np.c_[q * np.cos(t), q * np.sin(t)] for q in R]); I = np.vstack([[(a * m + j, (a + 1) * m + (j + 1) % m, (a + 1) * m + j), (a * m + j, a * m + (j + 1) % m, (a + 1) * m + (j + 1) % m)] for a in range(3) for j in range(m)]); u = np.repeat([22, 26, 40, 52], m)
        else: V = np.c_[r * np.cos(t), r * np.sin(t)]; I = np.array([(0, j, j + 1) for j in range(1, m - 1)]); u = np.full(m, 28)
        b.emit(np.c_[V, np.full(len(V), POOL if l != FAR else POOL + .03)], I, np.broadcast_to([0, 0, 1.0], (len(V), 3)), V, "water_pool", tint=u, lod=l)
    with b.at(0, 0, 0, rot=-33 + 90) as p: p.pipe([(0, -1.48, -9.34), (0, -1.56, -9.34)], .021, "paint_white", n=(6, 0, 0), lod=FINE)      # stub of a white pipe in the wall


NECK = [(.235, FOOT), (.262, FOOT + .012), (.318, FOOT + .055), (.352, FOOT + .10), (.367, FOOT + .15), (.366, FOOT + .180), (.373, FOOT + .188), (.373, FOOT + .205), (.350, FOOT + .215), (.335, FOOT + .245), (.331, FOOT + .29), (.340, FOOT + .345), (.372, FOOT + .40), (.425, FOOT + .438), (.449, FOOT + .446), (.456, FOOT + .458), (.456, TOP - .012), (.446, TOP), (.425, TOP), (.405, TOP - .02), (.385, TOP - .06)]


def bowl(b):
    """Square pedestal with bevelled corners and the bowl: a round body, a hollow neck with four masks and four panels of scrolls, a wide lip."""
    h, c = .23, .045; o = [(h, -h + c), (h, h - c), (h - c, h), (-h + c, h), (-h, h - c), (-h, -h + c), (-h + c, -h), (h - c, -h)]; o = [(-h + c, -h), (h - c, -h), (h, -h + c), (h, h - c), (h - c, h), (-h + c, h), (-h, h - c), (-h, -h + c)]
    b.extrude(o, POOL - .15, FOOT + .004, "granite_wet", tint=150, lod=MID); b.extrude([(-h, -h), (h, -h), (h, h), (-h, h)], POOL, FOOT, "granite_wet", tint=150, lod=FAR)
    turned(b, NECK, 28, STONE, tint=140, lod=(0,)); turned(b, [NECK[k] for k in (0, 2, 4, 10, 12, 15, 17, 18, 20)], 10, STONE, tint=140, lod=(1,)); turned(b, [NECK[k] for k in (0, 4, 10, 16)], 6, STONE, tint=140, lod=FAR)
    for l, n in (((0,), 16), ((1,), 10), (FAR, 6)): t = ring(n)[:-1]; V = np.c_[.40 * np.cos(t), .40 * np.sin(t)]; b.emit(np.c_[V, np.full(n, TOP - .035)], [(0, j, j + 1) for j in range(1, n - 1)], np.broadcast_to([0, 0, 1.0], (n, 3)), V, "water_pool", tint=np.full(n, 12), lod=l)
    for k in range(4):
        with b.at(0, 0, FOOT + .30, rot=45 + 90 * k) as q: mask(q, k)
        with b.at(0, 0, FOOT + .275, rot=90 * k) as q: scrolls(q)


def mask(p, k):
    """Face of an old man between two leaves, 0.15 m high, in relief on the neck of the bowl."""
    x = np.linspace(-1, 1, 11) * .062; z = np.linspace(-1, 1, 13) * .092; X, Z = np.meshgrid(x, z, indexing="ij"); g = lambda u, s: np.exp(-(u / s) ** 2); A = abs(X)
    q = np.clip(1 - (X / .064) ** 2 - ((Z - .004) / .094) ** 2, 0, 1); h = .044 * np.sqrt(q)
    h += (.032 * g(X, .0105) * np.where(Z < -.004, g(Z + .004, .009), g(Z + .004, .030)) + .014 * g(Z - .031, .010) * g(A, .046) - .015 * g(A - .024, .011) * g(Z - .013, .009) + .012 * g(A - .031, .014) * g(Z + .017, .015)
          + .011 * g(A - .015, .013) * g(Z + .035, .008) - .016 * g(X, .022) * g(Z + .047, .006) + .015 * g(X, .018) * g(Z + .068, .014) + .007 * g(X, .012) * g(Z - .070, .016)) * (q > .04)
    r = .350 + np.where(Z > .03, (Z - .03) * .55, 0) + np.where(Z < -.06, (-.06 - Z) * .5, 0); P = np.stack([X, -(np.sqrt(r * r - X * X) - .026 + h), Z], 2); p.grid(P, MASK, tint=118 + 6 * k, lod=(0,))
    for s in (-1, 1):                                                                       # leaves that frame the face
        t = np.linspace(-1.42, 1.38, 8); leaf(p, np.c_[s * (.066 + .008 * np.cos(t)) * np.cos(t), .094 * np.sin(t)], np.interp(t, [-1.42, 0, 1.38], [.009, .017, .010]), .024, flare=True)
    a = [(-.055, 0), (-.03, -.085), (.03, -.085), (.055, 0), (.03, .085), (-.03, .085)]; p.poly([(u, -.385 - (.04 if v > .05 else 0), v) for u, v in a], MASK, tint=120, lod=(1,))


def leaf(p, path, w, h, flare=False):
    """Carved leaf on the neck of the bowl: a ribbon along (x, z) points, w to each side of a ridge that stands h proud."""
    q = np.asarray(path, float); d = np.gradient(q, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; n = np.c_[-d[:, 1], d[:, 0]] * np.broadcast_to(w, len(q))[:, None]; h = np.r_[-.003, np.full(len(q) - 2, h), -.003]; G = []
    for s, o in ((1, -.004), (.35, .8 * h), (-.35, .8 * h), (-1, -.004)): v = q + n * s; r = .336 + (np.clip(v[:, 1] - .03, 0, 1) * .55 + np.clip(-.06 - v[:, 1], 0, 1) * .5 if flare else 0); G.append(np.c_[v[:, 0], -(np.sqrt(r * r - v[:, 0] ** 2) + o), v[:, 1]])
    p.grid(np.stack(G, 1)[::-1], MASK, lod=(0,))


def scrolls(p):
    """Panel between two masks: two unequal C-scrolls, each round a rolled-up leaf."""
    turn = lambda x, z, r0, r1, a0, a1, m: [(x + r * np.cos(a), z + r * np.sin(a)) for r, a in zip(np.linspace(r0, r1, m), np.radians(np.linspace(a0, a1, m)))]
    leaf(p, [(-.035, .046), (-.01, .058), (.03, .063), (.07, .059), (.104, .040), (.122, .005), (.132, -.030), (.150, -.054), (.171, -.056), (.177, -.038)], [.006, .010, .014, .016, .016, .014, .012, .010, .008, .005], .024)
    leaf(p, [(.030, -.060), (.0, -.036), (-.016, .0), (-.030, .040)], [.004, .010, .011, .006], .018)
    leaf(p, [(-.045, -.054), (-.048, -.012), (-.065, .020), (-.095, .032), (-.125, .021), (-.145, -.010), (-.158, -.044), (-.176, -.058)], [.004, .009, .013, .014, .013, .011, .009, .005], .021)
    leaf(p, turn(.052, -.008, .040, .008, 250, -260, 13), np.linspace(.011, .006, 13), .020); leaf(p, turn(-.097, -.020, .030, .007, -70, 400, 11), np.linspace(.009, .005, 11), .017)


def solid(b):
    """What stops a walker: the wall with its rim, the floor of the basin under the water, the bowl; one closed body for the far shadows."""
    n = 14; t = ring(n)[:-1]; at = lambda r, z: np.c_[r * np.cos(t), r * np.sin(t), np.full(n, z)]; V = np.vstack([at(1.51, SOIL - .3), at(1.51, RIM), at(RI, RIM), at(RI, POOL - .2)]); I = []
    for a in range(3): I += [q for j in range(n) for q in ((a * n + j, a * n + (j + 1) % n, (a + 1) * n + (j + 1) % n), (a * n + j, (a + 1) * n + (j + 1) % n, (a + 1) * n + j))]
    b.collide(V, I + [(3 * n, 3 * n + j, 3 * n + j + 1) for j in range(1, n - 1)]); b.collide_box(-.3, .3, -.3, .3, POOL - .2, TOP)
    W = np.vstack([at(1.5, SOIL - .3), at(1.5, RIM)]); b.shadow(W, [q for j in range(n) for q in ((j, (j + 1) % n, n + (j + 1) % n), (j, n + (j + 1) % n, n + j))] + [(n, n + j, n + j + 1) for j in range(1, n - 1)] + [(0, j + 1, j) for j in range(1, n - 1)]); b.shadow_box(-.33, .33, -.33, .33, RIM - .1, TOP)


def build():
    b = Building("village-fountain", "Emory Village, plaza fountain", osm=[], origin=(-125.70, -299.85), angle=155, floors=(SOIL,)); b.services = None
    basin(b); bowl(b); solid(b)
    b.foot_ok(12, "a fountain: there is no door")
    for t in ("Emory Village fountain: the masks and scrolls of the bowl are simplified; the water stands still as in the pictures, one of them (2022 or later) shows traces of a small jet that is left out.",): b.note(t)
    return b


if __name__ == "__main__": build().save(budget=(5500, 600, 150), check="--check" in sys.argv)
