"""Plaza of the skeleton sculpture ("Dooley Goes on Forever"), between Asbury Circle, the raised walk to the Quadrangle and the Cox Bridge: what stands round its brick paving and is no plant and no furniture.

    big curved wall towards the ravine, 1.0 m high, with one louvred lamp | low wall up to the long hedge | retaining walls under the edges of the ground, hidden behind the hedges | green cabinet on the lower ground
MEASURED  walls (lidar of 2018 to 15 cm; heights, joints, lamp and cabinet on one photograph whose camera is solved).  GUESSED: the retaining walls behind the hedges, the cabinet's doors and sides.
All numbers of the place are in tools/ground/dooley.py.  Local frame: campus metres from (19, 185), z = elevation - 280 m."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from quad_energy_plant import *
from quad_energy_plant import _side
import dooley as D
from shapely.geometry import LineString

O = np.array([19.0, 185.0]); at = lambda p: np.asarray(p, float)[..., :2] - O; floor = lambda p: D.floor(p[:, 0], p[:, 1])


def big_wall(b):
    """Its thickness falls from .95 m in the south to .50 m in the north, its coping rises by 8 cm towards the ravine.  Path of the front: round the end in the north and then southwards, the plaza on the right hand."""
    I, A, low = D.main_wall(4, 1.0); f = floor(I - [.3, 0]); h = D.HIGH; n = len(I)
    q = at(np.vstack([A[-1:], I[::-1]])); z = np.r_[f[-1:] + D.BACK, f[::-1] + h]; z[0] = z[1]; foot = -h - .15; kw = dict(curve=30, tol=(0, 0, 0), min_out=(0, 0, 0), path_tol=(0, .03, .2), caps=False)
    p = Profile(0, foot).to(0, -h + .095).to(-.03, -h + .095).to(-.03, -h + .125).to(0, -h + .125).to(0, -.125).to(-.022, -.125).to(-.022, -.098).to(0, -.098).to(0, 0).to(-.03, 0)
    b.sweep(np.c_[q, z], p, WALL, lod=FINE, **kw); b.sweep(np.c_[q, z], Profile(0, foot).to(0, 0), WALL, lod=COARSE, **kw)
    H = float((f + D.BACK - low).max()) + .5; o = np.c_[at(A), f + D.BACK]                      # outer face, down into the bank
    b.sweep(o, Profile(0, -H).to(0, -.125).to(-.022, -.125).to(-.022, -.098).to(0, -.098).to(0, 0).to(-.03, 0), MOSS, lod=FINE, **kw); b.sweep(o, Profile(0, -H).to(0, 0), MOSS, lod=COARSE, **kw)
    for l, k in ((0, np.arange(n)), (1, np.arange(0, n, 4)), (2, np.arange(0, n, 9))):               # coping
        k = np.unique(np.r_[k, n - 1]); s = _side(I) * (.028 if l == 0 else 0); a, c = at(I)[k] + s[k], at(A)[k] - s[k]; m = (a + c) / 2; g = lambda P, t: np.c_[P, f[k] + h + t]
        b.grid(np.stack([g(c, D.BACK - h), g(m, .045), g(a, .0)] if l == 0 else [g(c, D.BACK - h), g(a, 0)], 1), WALL, tint=168, lod=(l,))
    b.quad((*at(I[-1]), z[1]), (*at(A[-1]), z[1]), (*at(A[-1]), f[-1] + D.BACK), (*at(I[-1]), z[1] + .001), WALL, lod=(0,)); x, y = at(I[0]), at(A[0]); b.quad((*x, -3.4), (*y, -3.4), (*y, f[0] + D.BACK), (*x, f[0] + h), WALL, lod=ALL); b.quad((*x, low[0] - .5), (*y, low[0] - .5), (*y, -3.4), (*x, -3.4), MOSS, lod=ALL)
    e, g = at(D._xy(*D.OUTER_END[-1])), at(A[1]); w = (g - e) / np.hypot(*(g - e)) * .06; zc = float(f[0]) + D.LOW - .06; b.quad((*(e - w), low[0] - .5), (*g, low[0] - .5), (*g, zc), (*(e - w), zc), MOSS, lod=ALL)  # closes the corner between it and the outer wall of the raised walk
    run = at(I[::-1]); L = np.r_[0, np.cumsum(np.hypot(*np.diff(run, axis=0).T))]
    for s in D.JOINTS:
        i = min(np.searchsorted(L, s, "right") - 1, n - 2); t = (run[i + 1] - run[i]) / np.hypot(*(run[i + 1] - run[i])); c = run[i] + t * (s - L[i]) + np.array([t[1], -t[0]]) * .003; zt = float(np.interp(s, L, z[1:])); u, v = c - t * .008, c + t * .008
        b.quad((*u, zt - h + .11), (*v, zt - h + .11), (*v, zt - .11), (*u, zt - .11), LINE, lod=FINE)
    k = np.unique(np.r_[np.arange(0, n, 4), n - 1])
    for i, j in zip(k[:-1], k[1:]): r = ccw(at([I[i], I[j], A[j], A[i]])); g = float(min(low[i], low[j])) - .6; b.collide(*prism_mesh(r, g, float(min(f[i], f[j])) + 1.04))
    for i, j in zip(k[:-1:2], [*k[2::2], n - 1]): r = ccw(at([I[i], I[j], A[j], A[i]])); b.shadow(*prism_mesh(r, float(min(low[i], low[j])) - .3, float(min(f[i], f[j])) + 1.0))
    s = D.LAMP; i = min(np.searchsorted(L, s, "right") - 1, n - 2); t = (run[i + 1] - run[i]) / np.hypot(*(run[i + 1] - run[i])); c = run[i] + t * (s - L[i]); b.put(vent(), *c, float(np.interp(s, L, z[1:])) - h + .55, rot=float(np.degrees(np.arctan2(t[1], t[0]))) + 180)


def vent():
    """Dark louvred box on the big wall, .30 x .29 m (half hidden by the sculpture on the photograph): taken for a lamp like those on the raised walk, but dark."""
    p = Part(); m = "bronze_dark"; p.box(-.15, .15, -.06, 0, .265, .29, m, skip="B", lod=FINE); p.box(-.15, .15, -.06, 0, 0, .02, m, skip="B", lod=FINE); p.box(-.15, -.13, -.06, 0, .02, .265, m, skip="BTD", lod=FINE); p.box(.13, .15, -.06, 0, .02, .265, m, skip="BTD", lod=FINE)
    p.quad((-.13, -.01, .02), (.13, -.01, .02), (.13, -.01, .265), (-.13, -.01, .265), "sign_dark", lod=FINE); p.quad((-.11, -.04, .26), (.11, -.04, .26), (.11, -.012, .26), (-.11, -.012, .26), "lamp_glow", lod=FINE)
    for z in np.linspace(.03, .22, 6): p.quad((-.13, -.056, z), (.13, -.056, z), (.13, -.02, z + .04), (-.13, -.02, z + .04), m, lod=FINE); p.quad((-.13, -.02, z + .038), (.13, -.02, z + .038), (.13, -.056, z - .002), (-.13, -.056, z - .002), m, lod=FINE)
    p.quad((-.15, -.06, 0), (.15, -.06, 0), (.15, -.06, .29), (-.15, -.06, .29), m, lod=(1,)); p.mark("light", 0, -.12, .1, d=(0, -.4, -1), light="spot"); return p


def edges(b):
    """Retaining walls under the edges where the ground breaks off behind the hedges, with a low kerb; the plaza on the left hand of both lines.  Nothing of them is visible on any photograph."""
    east = np.vstack([D.EAST[0] + np.r_[(D.EAST[0] - D.EAST[1])[:2] / np.hypot(*(D.EAST[0] - D.EAST[1])[:2]) * .5, 0], D.EAST])  # begins inside the big wall
    for E, kerb in ((D.WEST, .06), (east, .06)):
        q, f = at(E), floor(E[:, :2] + _side(E) * -.4); L = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; n = -_side(E) * .22
        for i in range(len(q) - 1):
            a, c = q[i], q[i + 1]; z0, z1 = f[i] + kerb, f[i + 1] + kerb; g0, g1 = E[i, 2] - .7, E[i + 1, 2] - .7
            b.quad((*a, g0), (*c, g1), (*c, z1), (*a, z0), MOSS, lod=ALL, uv=[(L[i], g0), (L[i + 1], g1), (L[i + 1], z1), (L[i], z0)]); b.collide_quad((*a, g0), (*c, g1), (*c, z1), (*a, z0))
            b.quad((*a, z0), (*c, z1), (*(c + n[i + 1]), z1), (*(a + n[i]), z0), WALL, lod=MID); b.quad((*(c + n[i + 1]), z1 - .3), (*(a + n[i]), z0 - .3), (*(a + n[i]), z0), (*(c + n[i + 1]), z1), WALL, lod=FINE)
    q = at(D.WEST_WALL); f = floor(np.array(D.WEST_WALL)); wall(b, q, f + D.LOW, D.LOW, t=.30, joint=D.LOW, deep=.35); o = q - _side(q) * .30; skirt(b, o[::-1], f[::-1] - .33)


def hedges(b):
    """The clipped hedges stand in the game's own planting (tools/vegetation/hedges.py); here is only what nobody walks through."""
    for q in D.HEDGES: r = D.hedge_ring(q); c = np.array(r.exterior.coords)[:-1]; f = floor(c); b.collide(*sides(ccw(at(c)), float(f.min()) - .2, float(f.max()) + q["h"] - .1))


def cabinet(b):
    """Dark green cabinet of some machine on the lower ground, only its top edge looks over the wall on the photograph."""
    r = ccw(at(ring_of(D.BOX))); g, z = -4.3, -1.70; b.extrude(r, g, z - .09, "paint_green", tint=70, top=False, lod=MID, collide=True); c = r.mean(0); b.extrude(c + (r - c) * 1.03, z - .09, z, "paint_green", tint=150, bottom=True, lod=MID); b.extrude(r, g, z, "paint_green", tint=80, lod=FAR); b.shadow(*prism_mesh(r, g, z - .02))
    for i in range(4):
        a, d = r[i], r[(i + 1) % 4] - r[i]; L = float(np.hypot(*d)); t = d / L; n = np.array([t[1], -t[0]]) * .004; k = max(2, round(L / .8))
        for s in np.linspace(0, L, k + 1)[1:-1]: u, v = a + t * (s - .006) + n, a + t * (s + .006) + n; b.quad((*u, -3.95), (*v, -3.95), (*v, z - .2), (*u, z - .2), "paint_black", lod=FINE)


def edging(b):
    """Black steel strip between the brick and the bed above the ravine, 4 cm high."""
    q = np.array(D.EDGING); b.sweep(np.c_[at(q), floor(q) + .04], Profile(.008, -.2).to(.008, 0).to(-.008, 0).to(-.008, -.2), "paint_black", curve=30, tol=(0, 0, 0), min_out=(0, 0, 0), caps=False, lod=FINE)


def build():
    b = Plaza("dooley-plaza", "Plaza of the skeleton sculpture", osm=[], origin=tuple(O), angle=0.0, floors=(-6.0, -2.75)); b.services = None
    with b.own(): big_wall(b); edges(b); hedges(b); cabinet(b); edging(b)
    b.foot_ok(12, "walls round an open plaza: there is no door")
    for t in ("Plaza of the skeleton sculpture: the retaining walls behind both hedges are hidden on every photograph; the survey only shows that the ground lies 1 to 3 m lower behind them", "the square block of leaves at the north end of the big wall and the long hedges are measured, the piece along the west edge north of the bench is guessed",
              "between the sculpture and Asbury Circle two old oaks hide the ground from the air and no photograph shows it from near: a planted island is assumed, because the laser saw the ground rise there and low plants stand on it", "the louvred box on the big wall is half hidden by the sculpture on the only photograph; it is drawn as a lamp"): b.note(t)
    return b


if __name__ == "__main__": build().save(budget=(9000, 1200, 400), check="--check" in sys.argv)
