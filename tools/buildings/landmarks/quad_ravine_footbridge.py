"""Concrete footbridge from Tull Plaza to the brick place north-east of the Modern Languages Building, way 171973379. x along its left wall to the south-east, y across it to the right wall.

MEASURED in the lidar of 2018: left wall (within 0.1 m), height of the deck (-4.36 to -3.90), tops of the walls 1.03 above it, edge of the plaza.
SEEN on the photograph film_mc_modernlang_exterior_07 (camera solved by the agent of the energy plant, who found it): concrete walls with a line below the top and a joint above the floor, stains, plain
end faces, grey paving, brick outside, three black iron bollards, a chain from the end of the left wall to a post; from it also the place of the right wall (within 0.5 m).
GUESSED: everything below the floor (slab between the two walls, which carry it; abutment)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _bridges import *

A0, A1 = np.array([-24.02, 125.94]), np.array([-14.91, 113.35])                       # middle of the left wall
Y0, Y1, XR = 5.127, 6.328, 13.244                                                       # inner face of the right wall at x = 0 and at its end
T, TOP, SLAB = .30, 1.03, .38                                                           # walls: thickness, height above the floor; depth of the slab
WALL, FLOOR, BRICK, IRON = "concrete_stained", "walk_concrete", "paver_brick", "paint_black"
z_ = lambda x: np.interp(x, [0, 1, 3, 15.6, 17, 18, 19.5, 21, 22.5], [-4.365, -4.325, -4.255, -3.90, -3.90, -3.95, -4.03, -4.12, -4.17])
yr = lambda x: Y0 + (Y1 - Y0) * np.asarray(x, float) / XR


def build():
    d = A1 - A0; L = float(np.hypot(*d)); b = Building("ravine-footbridge", "Footbridge at Tull Plaza", osm=(), origin=A0, angle=float(np.degrees(np.arctan2(d[1], d[0])))); b.services = None; stand(b)
    yl = T / 2; end = lambda y: L + (XR - L) * (np.asarray(y, float) - yl) / (Y1 - yl)        # the deck ends on the line between the ends of both walls
    P = lambda x, y, z: np.stack(np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float), np.asarray(z, float)), -1)

    # ------------------------------------------------------------ floor: rows of points across the bridge, then the brick place in front of it
    def deck(n, m, dz=0.0, a=0.0, c=1.0): t = np.linspace(a, c, n + 1)[:, None]; v = np.linspace(0, 1, m + 1)[None]; x1 = end(yl + (Y1 - yl) * v); x = t * x1; y = yl + (yr(x) - yl) * v; return P(x, y, z_(x) + dz)
    for l, n in ((0, 8), (1, 3), (2, 1)): b.grid(deck(n, 1), FLOOR, lod=(l,), tint=124); b.grid(deck(n, 1, -SLAB), "concrete_smooth", flip=True, lod=(l,), tint=92)
    # round its end the drawn ground has a trench: from the line XA on the paving goes over it as one even skin and ends flush with the brick walks and the lawn
    XA, XE, yo = (20.6, 19.7), (23.5, 22.75), Y1 + T
    def place(n, m):
        v = np.linspace(0, 1, m + 1)[None]; t = np.linspace(0, 1, n + 1)[:, None]; y = yl + (Y1 + T - yl) * v; x0, x1 = end(np.minimum(y, Y1)), XA[0] + (XA[1] - XA[0]) * v; x = x0 + (x1 - x0) * t; g = b.high(x, y); z = np.maximum(z_(x), g + .014); z[0] = z_(x[0]); return P(x, y, z)
    for l, n, m in ((0, 7, 8), (1, 4, 3), (2, 2, 1)): G = place(n, m); b.grid(G, BRICK, uv=G[..., :2], lod=(l,), tint=122)
    new = lambda step, like=None: lay(b, [(XA[0], yl), (XA[0] + .4, -.8), (XE[0], -.8), (XE[1], yo), (21.3, yo), (XA[1], yo)], "rim rim rim rim wall deck", lambda p: max(float(z_(p[0])), float(b.high(p[0], p[1])) + .014), step, like=like)
    A = new(.72); C1 = new(1.9, A); C2 = new(3.6, A); [K.draw([(BRICK, 122, None)], (l,)) for l, K in enumerate((A, C1, C2))]; C1.collide(); A.edge(BRICK, "rim", tint=110)
    q = place(7, 8)[:, 0]; g = np.min([b.ground(q[:, 0] + u, q[:, 1] + v) for u in (-.15, 0, .15) for v in (-.3, -.15, 0)], 0); b.grid(np.stack([np.c_[q[:, :2], np.minimum(q[:, 2] - .12, g - .1)], q], 1), BRICK, tint=110, lod=FINE)
    print("place: edge over the ground cm", [round(float((A.h[i] * (1 - t) + A.h[j] * t - g).max() * 100), 1) for w, i, j, t, g in A.seam], "worst", A.worst, C1.worst, C2.worst, len(A.T), len(C1.T), len(C2.T))
    G = np.vstack([place(7, 8)[:, -1], A.chain("wall")[::-1][1:]])[:, None]; e = G[:, -1]                                                       # its free edge: a low concrete wall down into the bank
    for l, k in ((0, slice(None)), (1, [0, 3, 7, len(e) - 1]), (2, [0, 7, len(e) - 1])): q = e[k]; f = q.copy(); f[:, 2] = np.minimum(np.asarray(b.ground(q[:, 0], q[:, 1] + .3)) - .4, q[:, 2] - .05); b.grid(np.stack([f, q], 1), "concrete_smooth", flip=True, lod=(l,), tint=104)
    for Q in (deck(4, 1), place(5, 3)):
        for i in range(len(Q) - 1):
            for j in range(Q.shape[1] - 1): b.collide([Q[i, j], Q[i + 1, j], Q[i + 1, j + 1], Q[i, j + 1]], [[0, 1, 2], [0, 2, 3]])

    # ------------------------------------------------------------ the two walls that carry it. ring: (outward, height above the floor), from the slab up the outer side, over the top and down the inner side
    lo = -SLAB - .06; rail = [(T, lo), (T, TOP - .115), (T - .014, TOP - .11), (T - .014, TOP - .095), (T, TOP - .09), (T, TOP), (0, TOP), (0, TOP - .09), (.014, TOP - .095), (.014, TOP - .11), (0, TOP - .115), (0, .05), (.02, .04), (.02, -.02)]
    for side, (p, q) in enumerate(((np.array([0, yl]), np.array([L, yl])), (np.array([0, Y0]), np.array([XR, Y1])))):
        s = 1 if side else -1; t = (q - p) / np.hypot(*(q - p)); n = np.array([-t[1], t[0]]) * s
        for l in ALL:
            r = np.array(rail if l == 0 else [(T, lo), (T, TOP), (0, TOP), (0, -.02)]); X = np.linspace(0, 1, (7, 3, 2)[l])[:, None] * (q - p) + p; W = np.stack([np.c_[X + n * a, z_(X[:, 0]) + h] for a, h in r], 1)
            k = [i for i, q_ in enumerate(r) if q_[1] == TOP]                                 # stains run down from the top edge: v = 0 there
            for u0, u1, m, v in ((0, k[0], WALL, r[:, 1] - TOP), (k[0], k[1], "concrete_smooth", r[:, 0]), (k[1], len(r) - 1, WALL, r[:, 1] - TOP)): j = slice(u0, u1 + 1); s_ = np.hypot(*(X - X[0]).T); b.grid(W[:, j], m, uv=np.dstack(np.broadcast_arrays(s_[:, None] + side * 31, v[j][None])), flip=side > 0, sharp_v=range(1, u1 - u0), lod=(l,), tint=118)
            for k, E in ((0, W[0]), (1, W[-1])): E = np.vstack([E, [*(p, q)[k], z_((p, q)[k][0]) + lo]]); b.poly(E if (k == 0) == (side == 0) else E[::-1], "concrete_smooth", lod=(l,), tint=122)
            low = np.stack([np.c_[X + n * a, z_(X[:, 0]) + lo] for a in (0, T)], 1); b.grid(low, "concrete_smooth", flip=side > 0, lod=(l,), tint=92)
        for z0, z1, put in ((-.3, TOP, b.collide), (lo, TOP, b.shadow)):
            c = np.array([p, q, q + n * T, p + n * T]); c = c if side == 0 else c; c = c if np.cross(c[1] - c[0], c[2] - c[1]) > 0 else c[::-1]; h = z_(c[:, 0]); put(*prism(c, h + z0, h + z1))
    b.shadow(*prism(np.array([(0, yl), (L, yl), (XR, Y1), (0, Y0)]), z_(np.array([0, L, XR, 0])) - SLAB, z_(np.array([0, L, XR, 0]))))

    # ------------------------------------------------------------ abutment in the bank
    a, c = np.array([L - 1.25, -yl]), np.array([XR - 1.25, Y1 + T]); X = a + np.linspace(0, 1, 7)[:, None] * (c - a); g = np.min([b.ground(X[:, 0] - k, X[:, 1]) for k in (0, .5, 1.)], 0) - .6
    b.grid(np.stack([np.c_[X, g], np.c_[X, z_(X[:, 0]) - SLAB + .02]], 1), "concrete_smooth", flip=True, tint=100, lod=MID)

    # ------------------------------------------------------------ iron: bollards, post and chain
    post = Part(); pr = Profile(.18, -.1).to(.18, .10).to(.15, .13).to(.15, .19).curve(-.045, .10, False, 3).to(.115, .29).to(.115, .33).to(.075, .36).to(.066, .80).to(.085, .81).to(.085, .85).to(.066, .86).to(.06, .93).curve(-.06, .07, True, 3); post.revolve(pr, IRON, n=(10, 6, 0), caps=False)
    for x, y in ((15.15, 1.45), (15.0, 2.80), (14.85, 4.15)): b.put(post, x, y, float(z_(x))); b.collide_box(x - .13, x + .13, y - .13, y + .13, float(z_(x)) - .1, float(z_(x)) + 1)
    p, q = np.array([L + .02, 0, z_(L) + .78]), np.array([L + 1.35, .05, 0]); q[2] = float(b.ground(q[0], q[1])) + .74; t = np.linspace(0, 1, 9)[:, None]; C = p + t * (q - p); C[:, 2] -= .30 * (1 - (2 * t[:, 0] - 1) ** 2); b.pipe(C, .014, IRON, n=(5, 0, 0), caps=False, lod=FINE)
    k = Part(); k.revolve(Profile(.03, -.2).to(.026, .74).to(.042, .75).curve(-.042, .07, True, 3), IRON, n=(8, 5, 0), caps=False); b.put(k, q[0], q[1], q[2] - .74)
    b.foot_ok(7, "a bridge: its floor hangs over the ravine"); b.foot_ok(12, "a bridge: walls end over the ravine")
    b.note("Footbridge at Tull Plaza: left wall, floor and height of the walls from the lidar, right wall and all looks from one photograph; slab and abutment are guessed"); return b


from kit.mesh import prism_mesh as prism
if __name__ == "__main__": build().save(budget=(8000, 1600, 400), check="--check" in sys.argv)
