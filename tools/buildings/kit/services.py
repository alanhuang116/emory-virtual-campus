"""Small services every real building has and nobody measures: card readers and cameras at the doors, taps, vents, a conduit at the back.

b.save() places them by itself, by rule, on spots that a ray test finds flat and free, always the same way for the same building. `b.services = None` switches
that off, "house" uses what stands at a dwelling. Whatever you place yourself near a spot (p.camera(), p.hose_bib()...) replaces the automatic one."""
from __future__ import annotations
import zlib
import numpy as np
from .mesh import MAT_KIND, unit

NOTE = "Card readers, cameras, taps, vents and conduits that no photograph shows stand where such things usually are."
_WALL = np.array([MAT_KIND.get(i) == "wall" for i in range(256)])


class _Spots:
    """Finds flat free places on the finished walls."""

    def __init__(self, b):
        from .bake import Rays
        P, _, _, E, I = b.geo[0].arrays(); t = P[I]; self.b = b; self.ok = _WALL[E[I[:, 0], 0]]; self.n = unit(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])); self.R = Rays(t)

    def test(self, p, out, w, h, reach=1.0, tol=.006):
        """How far in front of p (building coordinates, middle of a w x h patch) the wall stands, or None if there is no flat, free wall."""
        o = np.array([out[0], out[1], 0.0]); x = np.array([-out[1], out[0], 0.0]); k = max(2, int(h / .25) + 1); g = np.array([p + x * a + np.array([0, 0, c]) for a in (-w / 2, 0, w / 2) for c in np.linspace(-h / 2, h / 2, k)])
        T, H = self.R.cast(g + o * reach, -o, reach + .3)
        if (H < 0).any() or np.ptp(T) > tol or not self.ok[H].all() or (self.n[H] @ o).min() < .99: return None
        return reach - float(T.mean())

    def on(self, p, out, y): """Frame on the wall there."""; q = np.asarray(p, float) + np.array([out[0], out[1], 0]) * y; return self.b.at(*q, rot=float(np.degrees(np.arctan2(out[0], -out[1]))))


def place(b):
    kind = getattr(b, "services", "campus"); doors = [q for q in b.points if q["kind"] == "door" and abs(q["d"][2]) < .1]; runs = [f for w in b.wall_runs if 0 in w.levels and w.closed and w.collide for f in w.sides if not f.skip and f.L > 3 and np.nanmin(f.ground) > f.z0]
    if not kind or not (doors or runs) or not b.geo[0].n: return
    S = _Spots(b); mine = [(q["name"], np.asarray(q["p"])) for q in b.points if q["kind"] == "thing"]; rnd = lambda *k: zlib.crc32("/".join(map(str, (b.slug,) + k)).encode()) / 2 ** 32; put = 0
    near = lambda name, p, r: any(n == name and np.linalg.norm(q - p) < r for n, q in mine)

    def try_at(name, spots, w, h, r, draw):
        """First free spot out of (point, outward direction)."""
        nonlocal put
        for p, out in spots:
            if near(name, p, r): return False
            y = S.test(p, out, w, h)
            if y is None: continue
            with S.on(p, out, y) as q: draw(q)
            mine.append((name, np.asarray(p, float))); put += 1; return True
        return False

    for i, q in enumerate(doors):
        p = np.asarray(q["p"], float); out = unit(np.asarray(q["d"], float)[:2]); x = np.array([-out[1], out[0], 0.0]); a = q.get("w", 1.2) / 2; first = 1 if rnd("door", i) > .3 else -1; side = [(s, d) for s in (first, -first) for d in (.2, .28, .38, .5, .65, .85, 1.1)]; at = lambda s, d, z: (p + x * s * (a + d) + [0, 0, z], out)
        if q.get("button"): try_at("push_button", [at(-s, d + .12, .95) for s, d in side], .14, .14, .6, lambda t: t.push_button())
        if kind == "house": continue
        if q.get("reader", True): try_at("card_reader", [at(s, d, 1.12) for s, d in side], .08, .16, 1.5, lambda t: t.card_reader())
        if not q.get("glass", True) and not any(v["kind"] == "light" and np.linalg.norm(np.asarray(v["p"]) - p) < 4 for v in b.points): try_at("wall_light", [(p + [0, 0, q.get("h", 2.2) + z], out) for z in (.3, .45, .65)], .34, .24, 3, lambda t: t.wall_light("pack"))
        try_at("camera", [at(s, d, z) for z in (3.1, 3.5, 2.7) for s in (first, -first) for d in (.7, 1.1, 1.6, 2.2, .4)], .14, .16, 9, lambda t: t.camera())

    front = max(runs, key=lambda f: (f.out @ [0, -1.0] > .9, f.L), default=None); total = sum(f.L for f in runs)
    spot = lambda f, u, z: (np.array([*f.point(u), b.ground(*f.point(u, .3)) + z]), f.out)
    order = sorted(runs, key=lambda f: rnd("wall", f.run.name, f.i) + (1.0 if f is front else 0)); back = [f for f in order if f.out @ [0, -1.0] < .5]
    def along(fs, name, n, us, z, w, h, r, draw):
        k = 0
        for f in fs * 2:
            if k >= n: break
            k += try_at(name, [spot(f, u if u >= 0 else f.L + u, z) for u in us(f) if abs(u) < f.L], w, h, r, draw)
    along(order, "hose_bib", int(np.clip(total / 45, 1, 6)), lambda f: (.8, -.8, 1.4, -1.4, 2.2, -2.2, f.L * .5, f.L * .3, f.L * .7), .5, .14, .2, 18, lambda t: t.hose_bib())
    along(back, "vent", int(np.clip(total / 40, 1, 6)), lambda f: tuple(f.L * v for v in (.31, .68, .47, .83, .15, .58)), .42, .42, .3, 9, lambda t: t.vent(.34, .2))
    if kind == "house": along(back, "meter", 1, lambda f: (1.1, -1.1, 1.8, -1.8, 2.6), 1.45, .4, 2.6, 5, lambda t: (t.junction_box(0, 0, .3, .5, .12, "metal_panel_light"), t.conduit([(0, .25), (0, 1.25)], .02, "metal_panel_light", box=False), t.disc(0, -.12, .06, .08, .07, "glass_dark", 10)))
    else: along(back, "conduit", 1 + (total > 150), lambda f: (.45, -.45, .9, -.9, 1.5, -1.5, f.L * .4), 1.35, .16, 2.3, 12, lambda t: t.conduit([(0, -1.2), (0, 1.0)]))
    if put and NOTE not in b.notes: b.notes.append(NOTE)
