"""Court between Emerson Hall and the Atwood Chemistry Center (2015): two curved seat walls of split granite, the low round stage with its boards and ramp, the granite blocks on the lawn before the gallery.

Frame: that of Emerson Hall (quad_emerson.py): x along the entrance front, y into it, z = height - 280. MEASURED: the plan of walls and stage in three solved photographs (19db4545, fl_22993908646, both
from in front of Emerson's door; Emerson-1 for the blocks) and in the lidar of 2018 (stage: centre and radius 5 cm, top 3 cm; walls 10 to 15 cm). The paving belongs to the ground
(.cache/work/quadfour/atwood-court_terrain.json). GUESSED: the hidden end of the first wall behind the rhododendrons, the back of the stage and the slope of its ramp."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, ".."), HERE]
import numpy as np
from scipy.interpolate import CubicSpline
from kit import *
from kit.mesh import earcut2

ASHLAR, CAP, WOOD, SLAB, DARK, RAMP, BLOCK = "granite_ashlar", "step_granite", ("wood_door", "wood_mahogany"), "paver_pale", "step_granite_dark", "walk_concrete", "step_granite"; CT, FT = 196, 35
C1, R1 = np.array((32.32, -34.24)), 9.19                                                    # first wall: centre and radius of its outer face
a = np.radians(np.linspace(88.3, 152.3, 17)); W1 = np.vstack([C1 + R1 * np.c_[np.cos(a), np.sin(a)], [(23.42, -31.6), (23.05, -33.4), (22.90, -35.6), (22.72, -38.4), (22.5, -41.2)]])
W2 = np.array([(14.78, -22.72), (14.03, -21.90), (13.10, -21.30), (11.41, -20.62), (9.43, -19.92), (7.40, -19.36), (5.20, -18.93), (2.60, -18.62), (0.0, -18.50), (-2.0, -18.55), (-4.0, -18.85), (-5.8, -19.32), (-7.15, -19.80)])   # outer face of the second wall
SC, SR, ST = np.array((10.75, -26.15)), 3.35, -7.53                                         # stage: centre, radius, top


def line(P, step):
    """Smooth line through the points, stations about every `step` metres; with the normals to its right (away from the bed) and the way along it."""
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; f = CubicSpline(s, P); u = np.linspace(0, s[-1], max(2, round(s[-1] / step)) + 1); d = f(u, 1); d /= np.hypot(*d.T)[:, None]; return f(u), np.c_[d[:, 1], -d[:, 0]], u


def seat_wall(b, P, top, foot, back, thick=.46, cap=.13, seed=1, flat=1.0, inner=None):
    """Wall of coursed split granite with a rough cap, seen from the plaza; behind it the soil reaches up to `back`. top: height, or a function of the way along the wall (then `back` lies that much below it).
    flat > 1: lower courses; inner: foot of the coursed face on its other side."""
    rnd = np.random.default_rng(seed); t0 = top; T = top if callable(top) else lambda u: np.full(np.shape(u), float(t0)); drop = back if callable(top) else top - back
    for l, step in (((0,), .32), ((1,), 2.4), (FAR, 5.0)):
        Q, n, u = line(P, step); m = len(Q); top = T(u); back = top - drop                      # the way runs from left to right as seen from the plaza
        put = lambda off, z: np.c_[Q + n * np.reshape(off, (-1, 1)), np.broadcast_to(z, m)]
        zc = top - cap; b.grid(np.stack([put(0, foot), put(0, zc)], 1), ASHLAR, uv=np.dstack([np.repeat(u[:, None], 2, 1), np.c_[np.zeros(m), (zc - foot) * flat]]), lod=l)
        if inner is not None: b.grid(np.stack([put(-thick, zc), put(-thick, inner)], 1), ASHLAR, uv=np.dstack([np.repeat(u[:, None], 2, 1), np.c_[(zc - inner) * flat, np.zeros(m)]]), lod=l)
        # cap: broken face with an uneven edge, sawn-off top sloping a little to the plaza
        w = (lambda s: rnd.normal(0, s, m)) if l == (0,) else (lambda s: np.zeros(m)); e = [w(.007) for _ in range(5)]
        rows = [put(-.02, zc)] + ([put(.020 + e[0], zc + .004), put(.040 + e[1], zc + cap * .33), put(.036 + e[2], zc + cap * .66), put(.018 + e[3], top - .012 + e[4] * .6)] if l == (0,) else [put(.03, zc), put(.03, top - .008)] if l == (1,) else [put(.03, top - .008)]) + [put(-thick * .5, top + .004), put(-thick - .02, top), put(-thick - .03, back)]
        if l == FAR: b.grid(np.stack([put(.03, top - .008), put(-thick - .02, top)], 1), CAP, tint=CT, lod=l)
        else: b.grid(np.stack(rows, 1), CAP, tint=CT, lod=l, sharp_v=[len(rows) - 4, len(rows) - 2])
        for k, sg in ((0, 1), (m - 1, -1)):                                                 # both ends
            f = [Q[k] + n[k] * .0, Q[k] - n[k] * thick]; b.poly([(*f[1], foot), (*f[0], foot), (*f[0], zc[k]), (*f[1], zc[k])][::sg], ASHLAR, lod=l); f = [Q[k] + n[k] * .03, Q[k] - n[k] * (thick + .02)]; b.poly([(*f[1], zc[k]), (*f[0], zc[k]), (*f[0], top[k] - .008), (*f[1], top[k])][::sg], CAP, tint=CT, lod=l)
    Q, n, u = line(P, .32)                                                                  # joints of the cap stones, each 1.0 to 1.7 m long
    s = .9
    while s < u[-1] - .5:
        q, k = np.array([np.interp(s, u, Q[:, i]) for i in (0, 1)]), np.array([np.interp(s, u, n[:, i]) for i in (0, 1)]); t = np.array((-k[1], k[0])) * .003; top = float(T(s))
        b.poly([(*(q + k * .047 - t), top - cap), (*(q + k * .047 + t), top - cap), (*(q + k * .030 + t), top - .004), (*(q + k * .030 - t), top - .004)], "shadow_void", lod=FINE); b.poly([(*(q + k * .03 - t), top + .005), (*(q + k * .03 + t), top + .005), (*(q - k * thick + t), top + .007), (*(q - k * thick - t), top + .007)], "shadow_void", lod=FINE); s += rnd.uniform(1.0, 1.7)
    Q, n, u = line(P, 1.1); I = Q - n * thick; top = T(u)
    for i in range(len(Q) - 1):
        for A, B, z0, z1 in ((Q[i], Q[i + 1], top[i], top[i + 1]), (I[i + 1], I[i], top[i + 1], top[i])): b.collide_quad((*A, foot), (*B, foot), (*B, z1), (*A, z0))
        b.collide_quad((*Q[i], top[i]), (*Q[i + 1], top[i + 1]), (*I[i + 1], top[i + 1]), (*I[i], top[i]))
    k = np.r_[np.arange(0, len(Q) - 1, 2), len(Q) - 1]; k = np.r_[k, k[::-1]]; q = np.r_[Q[k[:len(k) // 2]], I[k[len(k) // 2:]]][::-1]; b.shadow(*prism(q, foot, (top[k] - .01)[::-1], True))
    for A, B, z in ((I[0], Q[0], top[0]), (Q[-1], I[-1], top[-1])): b.collide_quad((*A, foot), (*B, foot), (*B, z), (*A, z))


def stage(b):
    """Round platform: a skirt of three hardwood boards, a floor of pale pavers with darker ones among them, four step lights, and the ramp that climbs round its back."""
    with b.at(*SC) as p:
        for l, n in (((0,), 72), ((1,), 28), (FAR, 14)):
            t = np.linspace(0, 2 * np.pi, n + 1); c = np.c_[np.cos(t), np.sin(t)]; at = lambda r, z: np.c_[c * r, np.full(n + 1, z)]; u = np.repeat((t * SR)[:, None], 2, 1)
            if l == (0,):
                rnd = np.random.default_rng(11)                                             # three rows of boards about 2.4 m long, some browner, some redder
                for k, (z0, z1) in enumerate(((-8.12, -7.832), (-7.826, -7.702), (-7.696, -7.572))):
                    g = rnd.uniform(0, 40)
                    for j in range(9):
                        t0, t1 = np.radians(g + j * 40 + .05), np.radians(g + j * 40 + 39.95); v = np.linspace(t0, t1, 9); d = np.c_[np.cos(v), np.sin(v)] * (SR - .025); red = rnd.random() < .55
                        p.grid(np.stack([np.c_[d, np.full(9, z0)], np.c_[d, np.full(9, z1)]], 1), WOOD[red], uv=np.dstack([np.tile([z0, z1], (9, 1)), np.repeat((v * SR + 3.1 * k + 7 * j)[:, None], 2, 1)]), tint=int(rnd.normal(225 if red else 108, 12)), lod=l)
                p.grid(np.stack([at(SR - .045, -8.12), at(SR - .045, -7.56)], 1), "shadow_void", lod=l); p.grid(np.stack([at(SR - .045, -7.572), at(SR, -7.572), at(SR + .004, -7.545), at(SR - .008, ST)], 1), SLAB, tint=112, lod=l, sharp_v=[1])
            else: p.grid(np.stack([at(SR - .025, -8.12), at(SR - .025, -7.572)], 1), WOOD[0], uv=np.dstack([np.tile([-8.12, -7.572], (n + 1, 1)), u]), tint=70, lod=l); p.grid(np.stack([at(SR, -7.572), at(SR, ST)], 1), SLAB, tint=112, lod=l)
        floor(p)
        for g in (-52, -14, 24, 62):                                                        # step lights in the skirt
            w = np.radians(g)
            with p.at((SR - .025) * np.cos(w), (SR - .025) * np.sin(w), -7.70, rot=g + 90) as q: q.box(-.07, .07, -.012, .0, -.045, .045, "aluminium", skip="B", bevel=0, lod=FINE); q.box(-.055, .055, -.014, -.011, -.03, .0, "lamp_glow", skip="B", bevel=0, lod=FINE)
        t = np.linspace(0, 2 * np.pi, 21)[:-1]; c = np.c_[np.cos(t), np.sin(t)] * SR; p.collide(*prism(c, -8.1, ST)); p.shadow(*prism(c[::2], -8.1, ST - .01, True))
        ramp(p)


def prism(c, z0, z1, closed=False):
    n = len(c); i = np.arange(n); j = (i + 1) % n; return np.r_[np.c_[c, np.full(n, z0)], np.c_[c, np.broadcast_to(z1, n)]], np.vstack([np.c_[i, j, j + n], np.c_[i, j + n, i + n], np.array(earcut2([c])) + n] + ([np.array(earcut2([c]))[:, ::-1]] if closed else []))


def floor(p):
    """Pavers of 0.61 m in straight rows, 40 % of them darker: cut at the round edge."""
    from shapely.geometry import Point, box as rect
    from shapely.geometry.polygon import orient
    disc = Point(0, 0).buffer(SR - .006, quad_segs=18); rnd = np.random.default_rng(7); s = .61; N = 6; g = np.radians(28.0); R = np.array([[np.cos(g), np.sin(g)], [-np.sin(g), np.cos(g)]]); dark = rnd.random((2 * N, 2 * N)) < .38
    for i in range(-N, N):
        for j in range(-N, N):
            q = rect(i * s, j * s, (i + 1) * s, (j + 1) * s).intersection(disc)
            if q.is_empty or q.area < .004: continue
            r = np.array(orient(q).exterior.coords)[:-1]; k = dark[i + N, j + N]; V = np.c_[r @ R, np.full(len(r), ST)]
            p.emit(V, earcut2([r]), np.broadcast_to([0, 0, 1.0], (len(r), 3)), r - [i * s, j * s] + .3 if k else r / s * .6, DARK if k else SLAB, tint=np.full(len(r), int(np.clip(rnd.normal(150 if k else 138, 22 if k else 14), 20, 230))), lod=FINE)
    for l, n in (((1,), 28), (FAR, 14)): t = np.linspace(0, 2 * np.pi, n + 1)[:-1]; r = np.c_[np.cos(t), np.sin(t)] * SR; p.emit(np.c_[r, np.full(n, ST)], earcut2([r]), np.broadcast_to([0, 0, 1.0], (n, 3)), r, SLAB, tint=np.full(n, FT), lod=l)


def ramp(p):
    """Strip of light concrete, 1.3 m wide, from the plaza round the back of the stage up to its floor."""
    z = lambda g: np.interp(g, (46, 60, 140, 205), (-7.90, -7.82, ST - .004, ST - .004)); r0, r1 = SR + .004, SR + 1.32
    for l, n in (((0,), 34), ((1,), 14), (FAR, 7)):
        g = np.linspace(46, 205, n + 1); t = np.radians(g); c = np.c_[np.cos(t), np.sin(t)]; Z = z(g); at = lambda r, h: np.c_[c * r, h]
        p.grid(np.stack([at(r1, Z), at(r0, Z)], 1), RAMP, tint=205, lod=l, uv=np.dstack([np.repeat((t * 4.0)[:, None], 2, 1), np.tile([0, r1 - r0], (n + 1, 1))]))
        p.grid(np.stack([at(r1, np.full(n + 1, -8.1)), at(r1, Z)], 1), RAMP, tint=170, lod=l); a = at(r0, Z)[-1], at(r1, Z)[-1]; p.poly([(*a[1][:2], -8.1), (*a[0][:2], -8.1), a[0], a[1]], RAMP, tint=170, lod=l)
    g = np.linspace(46, 205, 15); t = np.radians(g); c = np.c_[np.cos(t), np.sin(t)]; Z = z(g)
    for i in range(14): p.collide_quad((*(c[i] * r1), Z[i]), (*(c[i + 1] * r1), Z[i + 1]), (*(c[i + 1] * r0), Z[i + 1]), (*(c[i] * r0), Z[i]))


def blocks(b):
    """Four blocks of split granite with sawn tops on the lawn before the gallery, 1.8 x 0.5 m, 0.44 m high, each on every second line of the paving's grid (Emerson-1, 5 to 10 cm for the two nearest)."""
    for k, (x, y) in enumerate(BLOCKS):
        rnd = np.random.default_rng(40 + k); w, d, h = 1.80, .50, .44; f = b.ground(x, y)
        with b.at(x, y, 0, rot=ROT) as p:
            for l, nx, ny in (((0,), 12, 4), ((1,), 1, 1), (FAR, 1, 1)):
                xs, ys = np.linspace(-w / 2, w / 2, nx + 1), np.linspace(-d / 2, d / 2, ny + 1); j = .013 if l == (0,) else 0
                ring = [(x, -d / 2) for x in xs] + [(w / 2, y) for y in ys[1:]] + [(x, d / 2) for x in xs[::-1][1:]] + [(-w / 2, y) for y in ys[::-1][1:]]; ring = np.array(ring); o = ring / np.maximum(np.abs(ring / [w / 2, d / 2]).max(1), 1)[:, None]; u = np.r_[0, np.cumsum(np.hypot(*np.diff(ring, axis=0).T))]
                zs = (f - .3, f + .04, f + .19, f + .33, f + h - .012) if l == (0,) else (f - .3, f + h - .012); G = []
                for i, z in enumerate(zs):
                    e = rnd.normal(.012, j, len(ring)) * (l == (0,)) * (i < len(zs) - 1); e[-1] = e[0]; s = 1 + e[:, None] / np.array([w / 2, d / 2]); G.append(np.c_[o * s, np.full(len(ring), z)])
                G.append(np.c_[o * (1 - .012 / np.array([w / 2, d / 2])), np.full(len(ring), f + h)])
                for a, c, h2 in ((0, nx + ny, nx), (nx + ny, 2 * (nx + ny), nx)): p.grid(np.stack(G, 1)[a:c + 1], BLOCK, tint=200, lod=l, uv=np.dstack([np.repeat((u[a:c + 1] - u[a] + 1.27)[:, None], len(G), 1), np.tile([g[0, 2] for g in G], (c + 1 - a, 1))]), sharp_v=[len(G) - 2], sharp_u=[h2])
                t = (o * (1 - .012 / np.array([w / 2, d / 2])))[:-1]; p.emit(np.c_[t, np.full(len(t), f + h)], earcut2([t]), np.broadcast_to([0, 0, 1.0], (len(t), 3)), t, "step_granite", tint=np.full(len(t), 200), lod=l)
            p.collide_box(-w / 2, w / 2, -d / 2, d / 2, f - .2, f + h); p.shadow_box(-w / 2, w / 2, -d / 2, d / 2, f - .2, f + h - .01)


BLOCKS = [(10.42, -17.0), (4.45, -15.85), (-1.7, -14.7), (-7.8, -13.5)]; ROT = 90.0


def build():
    b = Building("atwood-court", "Court of Atwood and Emerson Hall", osm=[], origin=(-188, 70), angle=-55, floors=(-7.86,)); b.services = None
    seat_wall(b, W1, -7.17, -8.15, -7.31, seed=3, inner=-8.15); seat_wall(b, W2, -7.44, -8.35, -7.58, seed=5, inner=-8.35); stage(b); blocks(b)
    b.foot_ok(12, "seat walls, a stage and granite blocks: there is no door")
    for t in ("Court of Atwood: the end of the first seat wall behind the rhododendrons and the back of the round stage with its ramp are not visible on any photograph; the lidar shows that the ground rises there to the floor of the stage.",): b.note(t)
    return b


RIMS = [('walk_concrete', -199.13, -7.9, -45.54, 1.3)]      # free edges found by tools/buildings/holes.py (material, x, height, z, length): they get a side
if __name__ == "__main__": from _quad_four import skirts; skirts(build(), RIMS).save(budget=(12000, 2500, 900), check="--check" in sys.argv)
