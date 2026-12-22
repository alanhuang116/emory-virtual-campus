"""Mizell Bridge: Mizell Drive over Baker Woodland. Way 41169870. x from the north-west end (Michael C. Carlos Museum) to the south-east, y to the left (north-east).

MEASURED in the lidar: deck height, parapet height 0.95 to 1.0 m, raised walks on both sides, the banks and the creek at x = 17 to 23.
SEEN on photographs of about 1920 of Hornbostel's bridges on the campus (digital collections of the library: 924wh70sjc, 112m63xt3t, 361rfj6qqm; .cache/ref/bridges/dl): five parallel arch ribs, square
columns under every post, brackets with pointed corbels, a two-step cornice, star panels between posts, closed panels and octagonal planters at the ends.
GUESSED: which of the sister bridges the pictures show, the span of the arch, today's state of repair."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _bridges import *

N, S0, S1 = 16, .55, 47.75; B = (S1 - S0) / N               # sixteen panels
L, R = -3.90, 3.50                                             # inner faces of the parapets: exactly where the game stops you
T = .24                                                        # thickness of the parapet
UP = .08                                                       # the walks lie so much above the road (lidar 0.07 to 0.08)
CREAM, CONC, WALL, ROAD, WALK = "concrete_white", "concrete_cast", "concrete_stained", "asphalt", "walk_concrete"
RAIL = dict(h=.96, foot=.24, top=.16, t=T, over=.05)


def closed(g, W):
    """A closed panel, as the first and the last ones are."""
    g.box(0, W, -T / 2, T / 2, 0, .80, CREAM, skip="DLR", lod=(0, 1)); g.box(.24, W - .24, -T / 2 - .012, T / 2 + .012, .30, .70, CREAM, bevel=.01, lod=FINE); g.box(0, W, -T / 2 - .05, T / 2 + .05, .80, .96, CREAM, skip="LR", lod=FINE)
    for x in (0, W - .16): g.box(x, x + .16, -T / 2 - .05, T / 2 + .05, 0, 1.005, CREAM, skip="D", lod=(0, 1))


def build():
    D = Bridge(41169870, "mizell-bridge", "Mizell Bridge", a=7, b=55); b = D.b; h = D.h; z = lambda s: float(h(s))

    # ------------------------------------------------------------ road at the height of the floor of the game, walks raised as in the lidar
    D.street([(L - .02, -3.14, WALK, None, UP), (-3.14, -3.0, "step_concrete", None, UP), (-3.0, 2.6, ROAD, None, 0), (2.6, 2.74, "step_concrete", None, UP), (2.74, R + .02, WALK, None, UP)])
    zw = lambda s: np.interp(s, [-4.6, 0.0], [float(D.ground(-4.6, 1.0)) - .02, z(0)])        # north-east of the road the bank begins 4 m before the deck: the apron in front of it
    D.cover([(.9, 2.74, ROAD, None), (2.74, R + .3, WALK, None)], -4.6, 0.0, prof=zw, dive0=True, floor=True)
    D.top(L - .35, R + .35, "concrete_cast", dz=-.30, down=True, tint=96, s0=1.0, s1=47.4)

    # ------------------------------------------------------------ parapets
    unit = parapet_unit(B, CREAM, h=.96, foot=.24, top=.16, post=.32, n=4, t=T, over=.05, back=.0, tall=.045, out=.05)
    for o, turn in ((L - T / 2, 180), (R + T / 2, 0)):
        for i in range(N):
            s = S0 + i * B; za, zb = z(s), z(s + B); shut = i in (0, N - 1); g = Part() if shut else unit
            if shut: closed(g, B)
            sl = np.degrees(np.arctan2(zb - za, B))
            with b.at(s if turn == 0 else s + B, o, za if turn == 0 else zb, rot=turn) as p:
                with p.at(tilt=(0, -sl if turn == 0 else sl)) as q: q.put(g, col=False)
        for i in range(0, N, 4): s = S0 + i * B; far_rails(b, (s, o, z(s)), (s + 4 * B, o, z(s + 4 * B)), CREAM, **RAIL); b.collide_box(s, s + 4 * B, o - T / 2, o + T / 2, z(s + 2 * B) - .5, max(z(s), z(s + 4 * B)) + 1.0)
    o = R + T / 2                                              # north-east of the road the parapet goes on over the wing wall
    for i in range(2):
        s = -4.4 + i * 2.475; za, zb = [float(zw(v)) if v < 0 else z(v) for v in (s, s + 2.475)]; g = Part(); closed(g, 2.475); far_rails(b, (s, o, za), (s + 2.475, o, zb), CREAM, **RAIL); b.collide_box(s, s + 2.475, o - T / 2, o + T / 2, za - .5, zb + 1.0)
        with b.at(s, o, za, tilt=(0, -np.degrees(np.arctan2(zb - za, 2.475)))) as p: p.put(g, col=False)
    for s, o in ((S0 - .62, L - .42), (-5.02, R + .42), (S1 + .62, L - .42), (S1 + .62, R + .42)):
        g = min(float(D.ground(s, o)), float(D.ground(s, o + np.sign(o) * .9)), z(s) - .3)
        zs = float(zw(s)) if s < -2 else z(s)
        with b.at(s, o, zs) as p: planter(p, r=.66, h=1.18, below=zs - g + .6, seed=int(s + 9 * o) + 60)

    # ------------------------------------------------------------ slab edge: plinth, cornice in two steps, brackets with corbels
    cor = Profile(); cor.p = [(-.10, -.62), (.10, -.62), (.10, -.46), (.18, -.42), (.18, -.26), (.28, -.22), (.28, -.04), (.24, .0), (-.10, .0)]; cor.s = [False] * len(cor.p)
    for o, side in ((L - T, -1), (R + T, 1)): D.edge(cor, CONC, o - side * .02, side, s0=.2, s1=48.1, tol=(0, .05, .3), tint=112)

    # ------------------------------------------------------------ arch over the creek
    ys = [-3.45, -1.82, -.20, 1.42, 3.05]; c = S0 + 7 * B; x0, x1 = c - 10.6, c + 10.6; zb = z(c) - .92; back = ribs(b, x0, x1, -9.75, zb - .48, ys, CONC, w=.44, dc=.46, ds=.72, flare=.55)
    post = [S0 + i * B for i in range(1, N)]
    for y in ys: b.box(1.6, 45.2, y - .17, y + .17, zb, z(c) - .28, "concrete_cast", skip="TLR", bevel=0, lod=MID)
    for s in post:
        b.box(s - .15, s + .15, L - .1, R + .1, z(s) - .74, z(s) - .28, "concrete_cast", skip="TLR", bevel=0, lod=FINE)
        for y0, y1 in ((ys[0] - .2, L - T - .24), (ys[-1] + .2, R + T + .24)): bracket(b, s, y0, y1, z(s) - .60, .62, CONC)
        on = x0 + .4 < s < x1 - .4; zt = float(back_height(back, s)) if on else None
        for i, y in enumerate(ys):
            g = float(b.ground(s, y)); z0 = zt - .1 if on else g - .6
            if zb - z0 > .16 and g < zb - .1: b.box(s - .17, s + .17, y - .17, y + .17, z0, zb, CONC, skip="TD", bevel=None if i in (0, 4) else 0, lod=MID)
            if not on and i in (0, 4) and g < zb - .3: b.box(s - .32, s + .32, y - .32, y + .32, g - .6, g + .16, CONC, skip="D", bevel=0, lod=FINE)
    for x, k in ((x0, 1), (x1, -1)):                           # footings of the arch
        a, e = sorted((x - 1.0 * k, x + .85 * k)); g = max(float(b.ground(x, y)) for y in ys); b.box(a, e, ys[0] - .55, ys[-1] + .55, -11.6, min(g + .10, -8.35), CONC, skip="D")

    # ------------------------------------------------------------ abutments with wing walls, at least 0.6 m into the bank
    for x, k in ((1.75, 1), (45.1, -1)):
        o = np.linspace(L - .15, R + .15, 9); g = np.array([min(float(b.ground(x + q * k, v)) for q in (-.2, .3, .9)) for v in o]) - .6; b.solid(prism_x([(o[0], z(x) - .29), *zip(o, np.minimum(g, z(x) - .8)), (o[-1], z(x) - .29)], x - .25, x + .25), WALL, crease=20); b.collide_box(x - .25, x + .25, L - .15, R + .15, float(g.min()), z(x) - .3)
    for y0, y1 in ((L - T - .02, L + .16), (R - .16, R + T + .02)):
        for s0, s1 in ((-4.4, 1.9), (45.0, 50.2)):
            s = np.linspace(s0, s1, 8); y = y0 if y0 < 0 else y1; g = np.array([min(float(b.ground(u, y + np.sign(y) * q)) for q in (0, .6, 1.2)) for u in s]) - .6; zt = np.array([z(u) - .02 if 0 <= u <= 48.2 else float(zw(u)) - .02 if u < 0 and y0 > 0 else float(b.ground(u, y0 if y0 < 0 else -1.5)) + .06 for u in s])
            if (zt - g).max() > .75: b.solid(prism_y([*zip(s, np.minimum(g, zt - .5)), *zip(s[::-1], zt[::-1])], y0, y1), WALL, crease=25); b.collide_box(s0, s1, y0, y1, float(g.min()), float(zt.max()) - .1)
    for y in (ys[0], ys[-1]):
        for x, k in ((x0, 1), (x1, -1)): a, e = sorted((x - .5 * k, x + 1.2 * k)); b.collide_box(a, e, y - .25, y + .25, -11, -7.2)

    # ------------------------------------------------------------ shadow
    for s0, s1 in ((0, 16), (16, 32), (32, 48.2)):
        zm = z((s0 + s1) / 2); b.shadow_box(s0, s1, L - T, R + T, zm - .85, min(z(s0), z(s1), zm) - .04)
        for o in (L - T / 2, R + T / 2): b.shadow_box(s0, s1, o - .1, o + .1, zm - .8, zm + .9)
    b.shadow_box(-4.0, 1.9, L, R, -13.0, z(1) - .5); b.shadow_box(45.0, 48.6, L, R, -13.0, z(46) - .5)
    for y in (ys[0], ys[2], ys[4]):
        S, E = arch(x0, x1, -9.75, zb - .48, .46, .72, 8); b.shadow(*prism_y(np.vstack([S, E[::-1]]), y - .2, y + .2))

    b.note("Mizell Bridge: arch span 21.2 m, columns and cornice are modelled after photographs of about 1920 of Hornbostel's campus bridges; it is not proven which of the sister bridges they show, and today's underside was not found on any picture")
    b.note("Mizell Bridge: the parapets stand on the edges of the walkable deck; in the lidar both lie 0.15 to 0.6 m further south-west and are turned by 1.1 degrees.")
    b.foot_ok(7, "a bridge: its slab hangs free"); b.foot_ok(12, "a bridge has no door")
    return b


if __name__ == "__main__": build().save(budget=(15000, 3000, 600), check="--check" in sys.argv)
