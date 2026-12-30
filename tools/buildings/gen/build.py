"""An ordinary building from its description (table.py) and its roofs (masses.py): real kit geometry with a ground floor that makes sense (docs/buildings/GROUND_FLOOR.md).

    from gen.build import Gen;  b = Gen("way/51310163").build();  b.save()

The order matters: shells, doors, porticos and landings first, then the windows that still find room, then plinths, gravel strips, down pipes and the walks to the nearest footpath."""
from __future__ import annotations
import os, re, sys
import numpy as np, shapely
from shapely.geometry import LineString, Polygon, box
_here = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (_here, os.path.dirname(_here)) if p not in sys.path]
import foot, masses as M, table
from kit import *
import house as houses  # "house" is the use of a building in here
import rim; rim.install()  # before anything asks for the ground
from kit import survey
from kit.roofs import offset_ring
from kit.skeleton import _clean_ring
from table import rnd

WHITE = "paint_white"; BRICK = ("brick_red", "brick_brown", "brick_buff", "brick_white")
HERO = {"way/43318134"}  # middle stage with all the depth of the near one, for the few that stand out on a plaza
CLEAR = .62  # metres from the ground outside to the lowest glass


def shifted(ring, d):
    """Plan polygon with every edge i moved outward by d[i]; edge numbers stay."""
    r = np.asarray(ring, float); n = len(r); e = np.roll(r, -1, 0) - r; L = np.hypot(*e.T); t = e / L[:, None]; o = np.c_[t[:, 1], -t[:, 0]]; c = (o * r).sum(1) + np.asarray(d, float); out = []
    for i in range(n):
        A = np.array([o[i - 1], o[i]]); det = np.linalg.det(A); out.append(np.linalg.solve(A, [c[i - 1], c[i]]) if abs(det) > .08 else r[i] + o[i] * d[i])
    return np.array(out)


def heading(v): return float(np.degrees(np.arctan2(v[0], v[1])) % 360)
def turn(a, b): return abs((a - b + 180) % 360 - 180)


class Shell:
    """One piece: its walls, its roof and what is needed to ask how high it is somewhere."""
    def __init__(s, p, wall, roof, ov, name): s.p, s.wall, s.ring, s.ov, s.name = p, wall, roof, ov, name; s.poly = Polygon(wall); s.flat = p["kind"] == "flat"; s.given = p.get("given") or {}; s.para = 0.0; s.w = s.r = s.white = None
    def top(s, P):
        if s.flat: return np.full(len(P), s.p["z"] + s.para)
        return np.maximum(M.height(dict(s.p, ring=s.ring), P), s.p["z"])


class Gen:
    def __init__(self, bid, quiet=True):
        self.id, self.sp, self.quiet = bid, table.spec(bid), quiet; q = self.sp; T = table.table().get(bid, {}); po = q["portico"]; pieces = T.get("pieces"); P = T.get("placed") or {}; q["heading"] = P.get("front", q["heading"]); m = M.masses(bid, q["heading"], fronts=[po] if po and not pieces else (), pieces=pieces, shift=T.get("shift"), tallest=T.get("tallest") or (10.5 if q["use"] == "house" and not pieces else None)); self.m = m
        if q["use"] == "house" and not pieces: self.guess(m["parts"])
        self.fixed = bool(P) and q["use"] != "parking"; self.records = [dict(at=np.array(d[:2], float), z=d[2], head=d[3], w=d[4], kind=d[5], steps=(d + [None, 0])[6] if len(d) > 6 else None, apron=d[7] if len(d) > 7 else 0, ramp=d[8] if len(d) > 8 else 0) for d in P.get("doors", [])]; self.fixed_walks = P.get("walks")  # floor, doors and walks as they stand in the campus: the ground has been made for them (ordinary/placed.json)
        if self.fixed and P.get("z0") is not None: q["z0"] = P["z0"]
        z0 = q["z0"] if q["z0"] is not None else float(np.median(survey.ground_height(*survey.footprint(bid).T)))
        if not m["parts"] or q["use"] != "parking" and not pieces and max(p["z"] + .25 * np.tan(np.radians(p["pitch"])) * min(np.ptp(p["ring"], 0)) for p in m["parts"]) - z0 < 2.3: m["parts"] = self.unseen(m) or m["parts"]
        A = [p["n"] for p in m["parts"]]; self.main = max(m["parts"], key=lambda p: p["n"] * (1.5 if p["kind"] != "flat" or max(A) > 900 else 1)); self.storeys()
        self.b = b = Building(q["slug"], q["name"] or f"Building {bid}", osm=[bid] if "#" not in bid else [], origin=m["origin"], angle=m["angle"], datum=0.0, floors=self.floors); b.services = q["kind"].get("services", "campus"); b.thrift = "far" if bid in HERO else "one" if table.outer(bid) else True; self.S = b.survey; self.k = q["kind"]; self.pads = []; self.walks = []; self.done_doors = []
        self.wmat = q["wall"][-1]["mat"]; self.trim = self.trims(); self.shells = []; self.near = self.neighbours()

    # ------------------------------------------------------------ numbers
    def rnd(self, *k): return rnd(self.id, *k)

    def guess(self, parts):
        """Pieces of a house that the lidar hardly saw (under trees): the roof of the best seen neighbour goes on, no box with a flat top."""
        for p in parts:
            if p["cover"] > .4 or len(parts) < 2: continue
            c = [o for o in parts if o is not p and o["kind"] == "pitched" and o["cover"] > .45]
            if c: o = max(c, key=lambda o: o["cover"] * min(o["n"], 3 * p["n"])); p.update(kind="pitched", z=o["z"], pitch=min(o["pitch"], 35.0), gables=(), deck=None)

    def unseen(self, m):
        """Not in the lidar of 2018: roofs from the facts (read off the photographs of 2024 and 2025)."""
        out = []; S = survey.Survey(m["origin"], m["angle"], reach=2)
        for r in sorted(self.sp["facts"].get("roofs", []), key=lambda r: -Polygon(r["outline"]).area):
            if r.get("plant") or r["form"] == "flat" and (r.get("rms") or 0) > 1.0 and len(self.sp["facts"]["roofs"]) > 1 and r["z"] > 9 + min(v["z"] for v in self.sp["facts"]["roofs"]): continue  # the crown of a tree
            ring = M.square(S.local(np.array(r["outline"], float)))
            if Polygon(ring).area > 12: out.append(dict(kind="flat" if r["form"] == "flat" else "pitched", z=float(r["z"]), pitch=float(np.degrees(np.arctan(r["slope"]))) if r.get("slope") else 25.0, gables=(), deck=r.get("flatTop"), err=float("nan"), ring=ring, n=Polygon(ring).area))
        z = self.sp["z0"] + sum(self.sp["floor"]) if not out else None
        return out or [dict(kind="flat", z=z, pitch=0, gables=(), deck=None, err=float("nan"), ring=m["ring"], n=Polygon(m["ring"]).area)]

    def storeys(self):
        """Heights of the floors: those of the table, or as many usual storeys as fit under the main roof."""
        q = self.sp; g, t = q["floor"][0], q["floor"][1]; z0 = q["z0"]; top = self.main["z"] - (.15 if self.main["kind"] != "flat" else .3)
        if z0 is None: r = survey.footprint(self.id); z0 = float(np.median(survey.ground_height(r[:, 0], r[:, 1]))) + .2; q["z0"] = z0
        n = q["storeys"] or max(1, int(round((top - z0 - g) / t)) + 1)
        if not q["storeys"]:
            have = top - z0; want = g + (n - 1) * t; f = np.clip(have / want, .84, 1.22); g, t = g * f, t * f
        q["storeys"] = n; self.n = n; F = [z0] + [z0 + sum(q["floor"][:k + 1]) if k + 1 < len(q["floor"]) and len(q["floor"]) > 2 else z0 + g + k * t for k in range(n + 6)]; low = [z0 - (t if k == 0 else 0) - k * t for k in range(4)]; self.level = {i: v for i, v in enumerate(F)} | {-1 - i: v for i, v in enumerate(low)}; self.floors = sorted(set(round(v, 3) for v in list(F[:n + 1]) + low[:2])); self.t = t

    def trims(self):
        """Colours of sills, frames, bands: taken from the table, else chosen so that neighbours differ."""
        q = self.sp; brick = self.wmat in BRICK; house = q["use"] == "house"; w = q["window"] or {}; fr = w.get("frame"); f = fr if isinstance(fr, str) else WHITE if fr is not None or house else ("bronze_dark", "aluminium", WHITE)[int(self.rnd("frame") * 3)]
        stone = ("limestone", "concrete_smooth", "precast_panel")[int(self.rnd("stone") * 3)]; tr = w.get("trim"); tr = tr if isinstance(tr, str) and tr in MATERIAL_NAMES else WHITE if house or tr else stone
        return dict(frame=f if f in MATERIAL_NAMES else WHITE, sill=tr if house else stone, stone=stone, band=WHITE if house else stone, soldier=brick and self.rnd("lintel") < (.45 if house else .4))

    def neighbours(self):
        """Other buildings close by, in our frame: [(polygon, top)]."""
        me = Polygon(survey.footprint(self.id)); out = []; F = table.facts()
        for i, b in survey.buildings().items():
            if i == self.id or i in table.TAKEN and i.startswith("lidar/"): continue
            r = np.array(b["footprint"], float)
            if np.abs(r.mean(0) - np.array(me.centroid.coords[0])).max() > 140 or me.distance(Polygon(r).buffer(0)) > 9: continue
            f = F.get(i, {}); top = max([v["z"] for v in f.get("roofs", [])] or [(b.get("roof") or {}).get("p90") or 4]); out.append((Polygon(self.S.local(r)).buffer(0), float(top)))
        return out

    # ------------------------------------------------------------ walls and roofs
    def raise_shells(self):
        q = self.sp; parts = self.m["parts"]; over = (q["roof"] or {}).get("overhang", self.k["overhang"]); ovs = [float((p.get("given") or {}).get("overhang", 0.0 if p["kind"] == "flat" else over)) for p in parts]; polys = [Polygon(p["ring"]) for p in parts]; Z = [p["z"] for p in parts]
        for i, p in enumerate(parts):
            r = p["ring"]; n = len(r); e = np.roll(r, -1, 0) - r; L = np.hypot(*e.T); o = np.c_[e[:, 1], -e[:, 0]] / L[:, None]; dw, dr = np.full(n, -ovs[i]), np.zeros(n); p["inner"], p["shared"] = [], []
            for k in range(n):
                t = np.linspace(.06, .94, 15)[:, None]; Q = r[k] + e[k] * t; hit = [(j, shapely.contains_xy(polys[j], *(Q + o[k] * .3).T).mean()) for j in range(len(parts)) if j != i]; hit = [(j, h) for j, h in hit if h > .1]
                if not hit: continue
                j = max(hit, key=lambda h: h[1])[0]; cov = sum(h for _, h in hit)
                if p["kind"] == "pitched" and k in p["gables"]:  # the top edge of a lean-to: wall and roof end there
                    if (p.get("given") or {}).get("stand"): p["inner"].append(k); dw[k] = dr[k] = 0.0; continue  # its gable wall stands above the lower roof beside it
                    up = M.reach(r, p["gables"], Q - o[k] * .02)
                    if up is not None and up.min() > .93 * up.max() and up.max() > .9 * np.abs((r - r[k]) @ o[k]).max(): p["inner"].append(k); dw[k] = dr[k] = 0.0; continue
                    if up is not None and parts[j]["kind"] == "pitched" and up.max() > .8:  # two halves back to back: both slopes fall away from the same ridge
                        me, he, on = (M.height(P_, Q + o[k] * d) for P_, d in ((p, -.02), (parts[j], .02), (parts[j], .5))); t_ = int(np.argmax(np.minimum(me, he)))
                        if me[t_] > me.max() - .2 and abs(me[t_] - he[t_]) < .2 and on[t_] < he[t_] - .05: p["inner"].append(k); dw[k] = dr[k] = 0.0; continue
                    if up is not None and parts[j]["kind"] == "flat" and Z[i] <= Z[j] + .25 and M.height(p, Q - o[k] * .02).max() > Z[j] + .4: p["inner"].append(k); dw[k] = dr[k] = 0.0; continue  # half a gable over a flat roof that lies higher than the eave
                if cov < .8 or Z[i] > Z[j] + .25 and parts[j]["kind"] != "pitched": p["shared"].append((k, j)); continue
                under = Z[i] > Z[j] + .25 and p["kind"] == "pitched" and k in p["gables"] and M.ridge(p) < M.ridge(parts[j]) + .3  # higher eaves but no higher ridge: it still runs into the neighbour's slope
                if Z[i] > Z[j] + .25 and not under: p["shared"].append((k, j)); continue
                D = max(ovs[j] + .35, (Z[i] - Z[j]) / max(np.tan(np.radians(parts[j]["pitch"])), .1) + .25 if under else 0); rise = 0.0  # into the neighbour, at least behind its wall
                if p["kind"] == "pitched" and k in p["gables"]:  # the ridge runs on until the neighbour's slope is as high
                    s = np.arange(.1, 9, .15); mid = M.reach(r, p["gables"], Q); top = p["z"] + np.tan(np.radians(p["pitch"])) * (mid.max() if mid is not None else 0); c = Q[int(np.argmax(mid))] if mid is not None else Q[7]; X = c + o[k] * s[:, None]; ins = shapely.contains_xy(polys[j], *X.T); H = np.where(ins, M.height(parts[j], X), -1e9); ok = np.flatnonzero(H > top - .03); lim = s[ins].max() if ins.any() else 0; rise = float(s[ok[0]] + .15) if len(ok) else (min(D, lim) if not ins.any() or H.max() < p["z"] else float(s[int(np.argmax(H))]))
                    low = np.flatnonzero(H > p["z"] + .12)
                    if not len(ok) and len(low) and H.max() < top - .2 and H[ins][0] < H.max() - .3: p["gables"] = tuple(v for v in p["gables"] if v != k); rise = float(s[low[0]]) + .1; os.environ.get("EMORY_SAY") and print(self.id, "hip into the neighbour", p.get("given", {}) and p["given"].get("name"), i, k, round(top - float(H.max()), 2), "neighbour", np.round(H[ins][::6], 2).tolist(), "eave", round(p["z"], 2))  # it never is: the ridge ends in a hip that comes down on that slope
                dw[k] = D; dr[k] = max(D, rise); p["inner"].append(k)
            wall, roof = shifted(r, dw), shifted(r, dr); name = (p.get("given") or {}).get("name", f"part{i}"); s = Shell(p, wall, roof, ovs[i], name)
            if not s.poly.is_valid or s.poly.area < 3:
                if p["n"] > 9: print(self.id, f"piece {name} of {p['n']:.0f} m2 left out: its walls do not close")
                continue
            s.para = float(s.given.get("parapet", (q["roof"] or {}).get("parapet", self.k["parapet"]))) if s.flat else 0.0; self.shells.append(s)
        for s in self.shells:  # a portico that runs along the whole front stands under the main roof: the wall steps back
            s.cut = None
        po = q["portico"]
        if po and self.m.get("bumps") in ([None], None, []) and not self.piece_front(po):
            c = self.place(po); a, d = float(po["w"]), float(po["d"])
            for s in self.shells:
                r = s.wall; k = [i for i in range(len(r)) if abs(r[i][1] - r[(i + 1) % len(r)][1]) < .05 and r[(i + 1) % len(r)][0] > r[i][0] and r[i][1] < c[1] + 1.6 and min(r[(i + 1) % len(r)][0], c[0] + a / 2) - max(r[i][0], c[0] - a / 2) > .5 * a]
                if k: y = r[k[0]][1] - s.ov + d; g = s.poly.difference(box(c[0] - a / 2 - 1, -1e3, c[0] + a / 2 + 1, y)); g = max(getattr(g, "geoms", [g]), key=lambda h: h.area); s.wall = M.tidy(np.array(g.exterior.coords), .1); s.poly = Polygon(s.wall); s.cut = True
        if po and po.get("wall"):  # the painted wall behind a portico is a side of its own
            c = self.place(po); a = float(po.get("wall_w", po["w"])) / 2
            for s in self.shells:
                r = s.wall; k = [i for i in range(len(r)) if abs(r[i][1] - r[(i + 1) % len(r)][1]) < .05 and r[i][0] + .3 < c[0] - a and r[(i + 1) % len(r)][0] - .3 > c[0] + a and abs(r[i][1] - c[1] - po["d"]) < 1.6]
                if k: s.white = k[0] + 1; s.wall = np.insert(r, s.white, [[c[0] - a, r[k[0]][1]], [c[0] + a, r[k[0]][1]]], 0)
        b = self.b
        for s in self.shells:
            gmin = [self.foot(s.wall[i], s.wall[(i + 1) % len(s.wall)]) - .5 for i in range(len(s.wall))]; soff = s.p["z"] - .13 if not s.flat else s.p["z"] + s.para; s.w = b.walls(s.wall, z1=soff, z0=gmin, mat=q["wall"][0]["mat"], tint=q["wall"][0]["tint"], name=s.name); wl = s.given.get("wall"); self.layers(s.w, wl)
            if s.white is not None: s.w[s.white].zone(-99.0, 999.0, po["wall"], 128)
            if s.given.get("gable"): s.w.zone(s.p["z"] - .13, 999.0, s.given["gable"], 128)
            for f in s.w: self.look(s, f)

    def foot(self, a, e):
        """Lowest ground along a wall and half a metre in front of it."""
        d = (e - a) / max(np.hypot(*(e - a)), 1e-9); o = np.array([d[1], -d[0]]) * .5; c = self.b.campus(np.array([a, e])); return float(min(self.b.ground_along(a, e).min(), self.b.ground_along(a + o, e + o).min())) - (rim.LOOSE if rim.beyond(*c.T).any() else 0)

    def shell(self, name): return next(s for s in self.shells if s.name == name)

    def piece_front(self, po):
        """Is there room in front of the pieces for this portico?"""
        if not table.table().get(self.id, {}).get("pieces"): return False
        c = self.place(po); front = min((float(s.p["ring"][:, 1].min()) for s in self.shells if s.p["ring"][:, 0].min() < c[0] < s.p["ring"][:, 0].max()), default=0); return front - c[1] > .3 * po["d"] or bool(po.get("free"))

    def layers(self, w, given=None):
        """Wall materials from the foot up."""
        L = [dict(v) for v in (given or self.sp["wall"])]; z = -99.0
        for v in L: v.setdefault("tint", table.tint(v["mat"], v.get("rgb"), self.rnd("wall", v["mat"])))
        if given or len(L) > 1:
            for v in L: w.zone(z, v.get("to", 999.0), v["mat"], v["tint"]); z = v.get("to", 999.0)

    def look(self, s, f):
        """What stands and lies in front of a wall, every 20 cm: height of things built against it (cover), of the ground, and whether that is paved."""
        r = s.ring; e = np.roll(r, -1, 0) - r; L = np.hypot(*e.T); t = e / L[:, None]; m = f.point(f.L / 2) - r; x = (m * t).sum(1); f.eave = int(np.argmin(np.where(t @ f.dir > .98, 0, 99) + np.abs(m[:, 0] * t[:, 1] - m[:, 1] * t[:, 0] + s.ov) + np.maximum(0, np.maximum(-x, x - L))))  # edge of the roof above it
        n = max(2, int(f.L / .2) + 1); f.shell = s; f.us = np.linspace(0, f.L, n); f.res = []; P = f.a + f.dir * f.us[:, None]; cov = np.full(n, -1e9)
        for d in (.12, .5):
            X = P + f.out * d
            for t in self.shells:
                if t is s: continue
                k = shapely.contains_xy(t.poly.buffer(.02), X[:, 0], X[:, 1])
                if k.any(): cov[k] = np.maximum(cov[k], t.top(X[k]))
            for g, top in self.near:
                k = shapely.contains_xy(g, X[:, 0], X[:, 1]); cov[k] = np.maximum(cov[k], top)
        f.cover = cov; G = np.max([self.b.ground(*(P + f.out * d).T) for d in (.15, .45, .8)], 0); f.gr = np.maximum.reduce([np.roll(G, 1), G, np.roll(G, -1)]) if n > 3 else G; f.gr[0], f.gr[-1] = max(G[0], G[min(1, n - 1)]), max(G[-1], G[-2]); W = foot.world(); c = self.b.campus(P + f.out * .7); f.paved = W.paved(c[:, 0], c[:, 1]); f.head = heading(self.b.R.T @ f.out); f.top = f.z1 if hasattr(f, "z1") and f.z1 else (s.p["z"] - .13 if not s.flat else s.p["z"]); f.top = s.p["z"] - (.13 if not s.flat else .15)

    def over(self, f, u0, u1): k = (f.us >= u0 - .11) & (f.us <= u1 + .11); return k if k.any() else np.array([np.argmin(np.abs(f.us - (u0 + u1) / 2)) == i for i in range(len(f.us))])
    def open(self, f, u0, u1, z): """Nothing built in front of the wall between u0 and u1 above height z."""; return bool((f.cover[self.over(f, u0, u1)] < z).all())
    def free(self, f, u0, u1, z0, z1, gap=.12): return all(u1 + gap <= a or u0 - gap >= c or z1 + gap <= d or z0 - gap >= e for a, c, d, e in f.res)
    def reserve(self, f, u0, u1, z0, z1): f.res.append((u0, u1, z0, z1))
    def sides(self): return [f for s in self.shells for f in s.w]
    def seen(self, f, z=None): z = f.top - 1.2 if z is None else z; return float((f.cover < z).mean()) * f.L

    # ------------------------------------------------------------ doors
    def place(self, d):
        """Where the table puts something, in the frame of the building: campus metres `at`, or `xy` in that frame."""
        return np.array(d["xy"], float) if d.get("xy") is not None else self.S.local(np.array(d["at"], float)) if d.get("at") is not None else None

    def spot(self, d):
        """Wall and place of a door: the nearest wall that looks the right way."""
        F = [f for f in self.sides() if f.L > 1.3]; side = d.get("side"); main = d["kind"] in ("main", "garage"); p = self.place(d)
        if p is not None:
            best = None
            for f in F:
                a = turn(f.head, side) if side is not None else 0
                if a > 40: continue
                u = float(np.clip(f.u_of(*p), .75, max(.75, f.L - .75))); q = f.point(u); z = d.get("z", self.sp["z0"]); c = np.hypot(*(q - p)) + a * .03 + (0 if self.open(f, u - .5, u + .5, z + 1.9) else 30)
                if best is None or c < best[0]: best = (c, f, u)
            if best and best[0] < 25: return best[1], best[2]
        C = [f for f in F if side is None or turn(f.head, side) < 40]
        if not C: return None
        f = max(C, key=lambda f: self.seen(f, self.sp["z0"] + 2.2) - .01 * f.shell.p["ring"][:, 1].min() - (5 if f.shell.p is not self.main and main else 0)); ok = [u for u in np.arange(.9, f.L - .85, .25) if self.open(f, u - .7, u + .7, self.sp["z0"] + 1.9) and self.free(f, u - .9, u + .9, -99, self.sp["z0"] + 2.4)]
        if not ok: return None
        want = f.L / 2 if main else f.L * (.82 if self.rnd("exit", round(f.head)) > .5 else .18); return f, float(min(ok, key=lambda u: abs(u - want)))

    def recorded(self, d, f=None, u=None, w=None):
        """The door of the model in the campus that this one is (ordinary/placed.json): dict(at, z, head, w) or None. Each serves once."""
        kind = "exit" if d["kind"] in ("service", "dock", "garage") else "door"; C = []
        for r in self.records:
            if r.get("used") or r["kind"] != kind or w and r["w"] and abs(r["w"] - w) > .35: continue
            if f is None: C.append((-(r["w"] or 0), id(r), r)); continue
            q = self.S.local(r["at"]); far = np.hypot(f.u_of(*q) - u, 0); off = abs(float(f.out @ (q - f.a)))
            if turn(r["head"], f.head) < 25 and far < 16 and off < 5: C.append((far + 2 * off, id(r), r))
        if not C: return None
        r = min(C)[2]; r["used"] = True; return r

    def wall_of(self, r):
        """Wall and place of a recorded door: the wall in front of it that looks the same way."""
        q = self.S.local(r["at"]); C = []
        for f in self.sides():
            u = f.u_of(*q); off = float(f.out @ (q - f.a))
            if turn(f.head, r["head"]) < 8 and -.02 < u < f.L + .02: C.append((abs(off) + (.6 if off > .05 else 0), id(f), f, float(u)))
        return min(C)[2:] if C else None

    def leaf(self, d, w, h):
        """Door by kind: (opening, width, height)."""
        q = self.sp; k = d["kind"]; house = q["use"] == "house"; note = (d.get("note") or "").lower(); mat = d.get("mat"); rgb = d.get("rgb"); wall = self.wmat
        if k in ("service", "dock", "garage"):
            if k == "service": return Door(w or 1.0, h or 2.15, leaves=d.get("leaves", 2 if (w or 1) > 1.4 else 1), leaf=Leaf("p", (), handle="lever", kick=.0), mat=mat or ("metal_panel_dark" if self.rnd("sd") < .5 else "metal_panel_light"), frame=.05, depth=.1, kind="service")
            return Door(w or 3.2, h or 3.2, leaves=1, leaf=Leaf("p" * 9, tuple((i + 1) / 9 for i in range(8)), handle=None, hardware=False, stile=.04, kick=.0), mat=mat or "metal_panel_light", frame=.08, depth=.18, kind="service", reader=False)
        if k == "exit" or k == "side" and not house and not d.get("glazed"): return Door(w or 1.0, h or 2.15, leaves=d.get("leaves", 1), leaf=Leaf("gp" if k == "side" or self.rnd("ex") < .4 else "p", (.55,) if k == "side" or self.rnd("ex") < .4 else (), handle="lever"), mat=mat if mat in MATERIAL_NAMES else self.trim["frame"] if k == "side" else "metal_panel_dark", frame=.05, depth=.12)
        if house or k == "main" and (d.get("leaves") == 1 and not d.get("glazed")):
            dark = rgb is not None and table.luminance(rgb) < 75 and max(rgb) - min(rgb) < 40; m = WHITE if mat == WHITE else mat if mat in MATERIAL_NAMES and mat != "wood_door" else "paint_black" if dark else "wood_door"; n = d.get("leaves", 1); w = w or (1.0 if n == 1 else 1.8); h = h or 2.2; tr = .38 if d.get("transom") else 0.0; glazed = d.get("glazed") or "panes" in note; lf = Leaf("g", (), muntins=(3, 5)) if glazed else Leaf("gp" if self.rnd("dl") < .25 and k != "main" else "ppp", (.55,) if self.rnd("dl") < .25 and k != "main" else (.3, .72), handle="knob")
            hood = dict(kind="tri", mat=WHITE, h=.3, out=.16) if "pediment" in note else dict(kind="flat", mat=WHITE, h=.24, out=.2, ext=.06, lift=.2) if d.get("case") else None; sur = None if k != "main" else (P.architrave(.2 if hood else .16, .05), WHITE); return Door(w, h + tr, leaves=n, leaf=lf, transom=tr, transom_cols=3 if n == 1 else 6, mat=m, depth=.12, surround=sur, hood=hood, side=float(d.get("lights", 0) or 0), number=d.get("number"))
        n = d.get("leaves", 2); w = w or (1.9 if n == 2 else 1.05); h = h or (2.3 if not d.get("plain") else 2.1); side = .55 if k == "main" and n == 2 and d.get("cover") != "recess" and not d.get("plain") else 0.0; tr = .55 if k == "main" and not d.get("plain") else .0; alu = self.trim["frame"] if self.trim["frame"] != WHITE else "bronze_dark"
        return Door(w + 2 * side, h + tr, leaves=n, leaf=Leaf("g", (), handle="long" if self.rnd("handle") < .5 else "pull", stile=.07), side=side, transom=tr, transom_cols=2, mat=alu, frame=.055, depth=.16, button=k == "main", use="lobby")

    def doors(self):
        """All doors: main ones with their steps, landing and roof, then the others at the height of the ground."""
        q = self.sp; D = sorted(q["doors"], key=lambda d: dict(main=0, garage=1).get(d["kind"], 2))
        for d in D:
            if d["kind"] == "main" and d.get("auto"): continue
            self.entrance(dict(d))
        if q["entrance"] and (not self.done_doors and q["use"] == "plant" and Polygon(self.m["ring"]).area < 90 or not any(r["d"]["kind"] in ("main", "garage") for r in self.done_doors)): self.front_door(next((d for d in D if d["kind"] == "main"), None))
        for f in sorted(self.sides(), key=lambda f: -f.L):  # an emergency exit on every long side that has none
            if q["use"] in ("house", "parking") or not q["exits"] or f.L < 40 or self.seen(f, q["z0"] + 2.5) < 32 or any(e["f"] is f for e in self.done_doors): continue
            self.entrance(dict(kind="exit", side=f.head, at=self.b.campus(f.point(f.L * (.86 if self.rnd("x", f.i) > .5 else .14))).tolist()))
        from special import SPECIAL
        for r in self.records if self.fixed and self.id not in SPECIAL else ():  # doors that the packer has forgotten since
            if r.get("used"): continue
            w = self.wall_of(r)
            if w: r["used"] = True; self.entrance(dict(kind=("garage" if (r["w"] or 0) > 2.6 else "service") if r["kind"] == "exit" else "exit" if q["use"] != "house" else "side", side=w[0].head, at=r["at"].tolist(), z=r["z"], w=r["w"], exact=True, record=r))

    def paths(self):
        """Nearest paving of the map from points in our frame: a search tree over every square metre round the house."""
        if not hasattr(self, "_paths"):
            from scipy.spatial import cKDTree
            r = self.b.campus(self.m["ring"]); lo, hi = r.min(0) - 36, r.max(0) + 36; X, Y = np.meshgrid(np.arange(lo[0], hi[0], 1.0), np.arange(lo[1], hi[1], 1.0)); k = foot.world().paved(X, Y); P = self.b.local(np.c_[X[k], Y[k]]); s = shapely.union_all([s.poly for s in self.shells]).buffer(.3); P = P[~shapely.contains_xy(s, P[:, 0], P[:, 1])] if len(P) else P; self._paths = cKDTree(P) if len(P) else None
        return self._paths

    def front_door(self, hint=None):
        """The main entrance where nobody has read one off a photograph: where a path is near, the way up is short and the wall has room. hint: the place the packer guessed."""
        q = self.sp; z0 = q["z0"]; small = q["use"] == "plant" and Polygon(self.m["ring"]).area < 90
        if self.fixed:
            r = self.recorded(dict(kind="service" if small else "main")); w = self.wall_of(r) if r else None
            if w: kind = "service" if small else "main"; plain = abs(self.leaf(dict(kind=kind, plain=True), None, None).w - (r["w"] or 0)) < abs(self.leaf(dict(kind=kind, plain=False), None, None).w - (r["w"] or 0)); self.entrance(dict(kind=kind, plain=plain, side=w[0].head, at=r["at"].tolist(), z=r["z"], exact=True, record=r, **({k: hint[k] for k in ("cover",) if hint and k in hint})))
            return
        T = self.paths(); best = None; at = self.place(hint) if hint else None; Fmax = max((f.L for f in self.sides()), default=1); kind = "service" if small else "main"
        for f, plain in [(f, v) for v in (False, True) for f in self.sides()]:
            if plain and best is not None: break
            op = self.leaf(dict(kind=kind, plain=plain), None, None); w, h = op.bounds()[1] - op.bounds()[0], op.h
            if f.L < w + 1.0: continue
            for u in np.arange(w / 2 + .45, f.L - w / 2 - .4, .5):
                gd = [self.ground(f, u, o) for o in (.4, 1.4, 2.4)]; side = [self.ground(f, u + k * w, o) for k in (-.5, .5) for o in (.2, .8, 1.3)]; gm = max(gd[:2] + side)
                for z in ((z0, gm + .015) if gm < z0 + .02 and z0 - gd[1] < 2.7 else (gm + .015,)):
                    if z + h + (.35 if not plain else .1) > f.top - .1 or not self.open(f, u - w / 2 - .2, u + w / 2 + .2, z + .4) or not self.free(f, u - w / 2, u + w / 2, z - .1, z + h): continue
                    p = f.point(u, 1.6); way = min(float(T.query(p)[0]), 34.0) if T else 20.0; c = way * .55 + max(0.0, z - gd[1]) * 3.2 + abs(z - z0) * 1.6 + abs(gd[2] - gd[0]) * 1.5 + (gm - min(side)) * 3 + (0 if f.shell.p is self.main else 2.0) + (np.hypot(*(p - at)) * .12 if at is not None else 0) + abs(u - f.L / 2) / f.L * 2.0 - 3.0 * f.L / Fmax
                    if best is None or c < best[0]: best = (c, f, u, z, plain)
        if best is None: return
        _, f, u, z, plain = best
        if abs(u - f.L / 2) < 1.6: u = f.L / 2
        self.entrance(dict(kind=kind, plain=plain, side=f.head, at=self.b.campus(f.point(u)).tolist(), z=z, exact=True, **({k: hint[k] for k in ("cover",) if hint and k in hint})))

    def ground(self, f, u, out): return float(self.b.ground(*f.point(u, out)))

    def entrance(self, d):
        q = self.sp; w0 = d.get("w") if not d.get("auto") else None; s = self.spot(d); main = d["kind"] == "main"
        if s is None: return
        f, u = s
        if self.fixed and not d.get("record"):
            r = self.recorded(d, f, u, self.leaf(d, w0, d.get("h")).w); w = self.wall_of(r) if r else None
            if w is None: return
            f, u = w; d = dict(d, z=r["z"], exact=True, record=r)
        op = self.leaf(d, w0, d.get("h")); x0, x1, v0, v1 = op.bounds(); half = max(-x0, x1); z0 = q["z0"]; po = q["portico"]; tall = op.h; own = d.get("z")
        if u - half < .15 or u + half > f.L - .15:
            if 2 * half + .35 > f.L: return
            u = float(np.clip(u, half + .16, f.L - half - .16))
        gm = max(self.ground(f, u + k * op.w, o) for k in (-.5, 0, .5) for o in (.2, .8, 1.3))
        if d.get("exact"): z = own
        elif main and own is None or main and abs(own - z0) < 1.0: z = z0
        elif own is not None and abs(own - gm) < 1.2: z = max(own, gm + .015)
        else: z = gm + .015
        if d.get("steps") is not None and not main: z = max(z, min(gm + .16 * d["steps"], z0 + .02)) if d["steps"] else gm + .015
        if main and z < gm + .012: z = gm + .015
        if d.get("record"): z = own
        if main and not d.get("exact") and z - self.ground(f, u, 2.0) > 1.35 and not d.get("steps") and not po:  # too many steps for a front door: go along the wall to where the ground comes up, or enter the lower storey
            C = [(abs(v - u) * .12 + max(0.0, z - self.ground(f, v, 2.0)) * 2, v) for v in np.arange(half + .3, f.L - half - .3, .5) if abs(v - u) < 15 and self.ground(f, v, .8) < z and self.open(f, v - half, v + half, z + .3) and self.free(f, v - half, v + half, z - .1, z + op.h)]
            if C: u = float(min(C)[1])
        if not main and abs(z - z0) < .35 and z0 >= gm and not d.get("record"): z = z0
        if z + op.h > f.top - .1 or not self.open(f, u - half, u + half, z + .3) or not self.free(f, u - half, u + half, z - .1, z + op.h):
            ok = [v for v in np.arange(half + .2, f.L - half - .2, .2) if self.open(f, v - half, v + half, z + .3) and self.free(f, v - half, v + half, z - .1, z + op.h)]
            if not ok or z + op.h > f.top - .1: return
            u = float(min(ok, key=lambda v: abs(v - u)))
        rec = dict(d=d, f=f, u=u, z=z, op=op, w=op.w); self.done_doors.append(rec); mine = main and po and turn(f.head, po["side"]) < 30 and abs(self.place(po)[0] - f.point(u)[0]) < po["w"] / 2 + .5
        if mine and not getattr(self, "portico_done", False): self.portico_done = True; self.portico(rec, po)
        else:
            if d.get("cover") == "recess" and f.L > op.w + 3 and q["use"] != "house": self.recess(rec)
            else: f.put(op, u, z)
            self.reserve(f, u - half - .12, u + half + .12, z - .3, z + op.h + (.35 if main else .12)); self.landing(rec)
        self.lamps(rec)

    def recess(self, rec):
        """Door at the back of a deep opening."""
        f, u, z, op = rec["f"], rec["u"], rec["z"], rec["op"]; w, h = min(op.w + 1.4, f.L - .8), min(op.h + .5, f.top - z - .15); u = rec["u"] = float(np.clip(u, w / 2 + .3, f.L - w / 2 - .3)); dp = 1.3; back = f.recess(Void(w, h, depth=dp), u, z); back.put(op, back.L / 2, z); rec["deep"] = dp
        with f.on(u, z) as p: p.quad((-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, dp + .1, 0), (-w / 2, dp + .1, 0), "step_stone"); p.collide_quad((-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, dp + .1, 0), (-w / 2, dp + .1, 0))

    def flight(self, f, u, w, z, d, mat, *, rise=.165, run=.32, wide=None):
        """How many steps lead from a landing d deep at height z down to the ground: (risers, height of a riser, distance of the foot from the wall). As many as in the campus, where the door stands there already."""
        pin = getattr(self, "pin", None)
        for n in range(0, 36):
            o = d + max(n - 1, 0) * run; g = np.median([self.ground(f, u + k * w, o + .12) for k in (-.45, -.2, 0, .2, .45)]); h = (z - g) / n if n else z - g
            if pin is not None and n < 2 and not pin["steps"] and (n or h <= .06): return n, float(h), o
            if pin is not None and pin["steps"]:
                if n >= pin["steps"] and .02 < h < .2: return n, float(h), o
            elif n == 0 and h <= .06 or n and h <= rise + .008: return n, float(h), o
        return n, float(h), o

    def landing(self, rec):
        """Level ground in front of a door, steps and rails down to the terrain, a ramp where a building of the university needs one, and a roof over it."""
        d, f, u, z, op = (rec[k] for k in ("d", "f", "u", "z", "op")); q = self.sp; main = d["kind"] == "main"; house = q["use"] == "house"; dock = d["kind"] in ("dock", "garage"); w = op.w + (1.2 if main and not house else .7 if not dock else .4); dp = 2.0 if main and not house else 1.5 if main else 1.35; w = min(w, 2 * min(u, f.L - u) - .1) if not main else w
        mat = "brick_red" if house and self.wmat in BRICK else "step_concrete"; top = "paver_brick" if house and self.wmat in BRICK else "step_stone" if main and self.rnd("land") < .5 else "step_concrete"; self.pin = pin = d.get("record"); n, h, o = self.flight(f, u, w, z, dp, mat); self.pin = None; b = self.b
        with f.on(u, z) as p:
            if n == 0:
                p.extrude([(-w / 2, -dp), (w / 2, -dp), (w / 2, 0), (-w / 2, 0)], -.6, 0, mat, cap_mat=top, collide=True)
            else:
                ch = dict(w=.28, h=.06, mat=mat if mat in BRICK else "step_concrete", cap=.06) if n >= 3 else None; p.steps(w, n, h, .32, top if top != "paver_brick" else "brick_red", landing=dp, cheeks=ch, side_mat=mat, below=.7)
                if n >= 3: [p.handrail([(s * (w / 2 - .06), -.25, 0), (s * (w / 2 - .06), -dp, 0), (s * (w / 2 - .06), -o, -(n - 1) * h)], end=.28, rails=1 if house else 2, post=1.6) for s in (-1, 1)]
        if pin["apron"] if pin else n == 0 and h > .03: self.apron(f, u, w, z, dp, pin["apron"] - dp if pin else None)
        self.pad(f, u - w / 2 - .3, u + w / 2 + .3, o + .05); self.reserve(f, u - w / 2 - .15, u + w / 2 + .15, -99, z + .05); rec.update(out=o + .15, wide=w, n=n); self.walks.append(dict(f=f, u=u, out=o + .1, w=min(w, 1.5 if house else 2.4 if main else 1.5), z=z - n * h, main=main, house=house))
        cov = d.get("cover") or ("porch" if house and main else "canopy" if main else "none"); hd = z + op.h + .28
        if n and main and not house and z - n * h < z - .1: self.ramp(rec, w, dp, n * h)
        if main and houses.shaded(self, f, u): pass  # the canopy or awning of the photograph hangs there
        elif cov in ("canopy",) and hd + .4 < f.top or main and not house and cov in ("porch", "portico") and hd + .4 < f.top:
            cw = min(w + .8, 2 * min(u, f.L - u) - .3); m = ("bronze_dark", "metal_panel_dark", "aluminium")[int(self.rnd("canopy") * 3)]
            with f.on(u, hd) as p: p.canopy(cw, dp - .1, .16, m, rods=2 if self.rnd("rods") < .6 and hd + 1.4 < f.top else 0, rise=.95, glass=self.rnd("cg") < .3)
            self.reserve(f, u - cw / 2 - .1, u + cw / 2 + .1, hd - .1, hd + (1.25 if self.rnd("rods") < .6 else .3))
        elif cov in ("porch", "portico") and house and main: self.porch(rec, w, dp, hd)
        elif not main and house is False and d["kind"] == "exit" and self.rnd("xh", f.i) < .5:
            with f.on(u, z + op.h + .22) as p: p.canopy(op.w + .5, .8, .08, "metal_panel_dark", rods=0, lights=False)
            self.reserve(f, u - op.w / 2 - .3, u + op.w / 2 + .3, z + op.h, z + op.h + .35)

    def apron(self, f, u, w, z, dp, L=None):
        """A gentle slope from a low edge to the ground instead of a stumbling block."""
        L = max(.4, L if L else (z - self.ground(f, u, dp + .6)) * 12); y0, y1 = -dp, -dp - L
        with f.on(u, 0) as p: a = [self.ground(f, u + s * w / 2, dp + L) + .012 for s in (-1, 1)]; p.quad((-w / 2, y1, a[0]), (w / 2, y1, a[1]), (w / 2, y0, z), (-w / 2, y0, z), "step_concrete")

    def ramp(self, rec, w, dp, drop):
        """Ramp 1:12 along the wall beside the landing, on the side with more room."""
        f, u, z = rec["f"], rec["u"], rec["z"]; best = None
        if drop > 1.25: return
        for s in (-1, 1):
            room = (f.L - u if s > 0 else u) - w / 2; L = drop * 12.3
            for _ in range(4): L = float(np.clip((z - self.ground(f, np.clip(u + s * (w / 2 + L), 0, f.L), .95)) * 12.3, .6, 30))
            if L + .8 < room and self.open(f, *sorted((u + s * w / 2, u + s * (w / 2 + L))), -50) and (best is None or L < best[0]): best = (L, s)
        pin = rec["d"].get("record")
        if pin and not pin["ramp"]: return
        if pin: best = (abs(pin["ramp"]), 1 if pin["ramp"] > 0 else -1)
        if best is None: self.b.note("The main entrance has steps and no ramp: there is no room for one along the wall."); return
        L, s = best; g = self.ground(f, u + s * (w / 2 + L), .95)
        with f.on(u, z) as p: p.ramp((s * w / 2, -.95, 0), (s * (w / 2 + L), -.95, g + .02 - z), 1.3, "step_concrete", rail=dict(h=.9, rails=2, post=1.8) if L > 1.6 else None)
        a, c = sorted((u + s * w / 2, u + s * (w / 2 + L + .8))); self.pad(f, a, c, 1.75); self.reserve(f, a, c, -99, z + .1); self.walks.append(dict(f=f, u=u + s * (w / 2 + L + .2), out=.95, w=1.3, z=g, main=False, house=False, along=s))

    def pad(self, f, u0, u1, out): self.pads.append(Polygon([f.point(u0), f.point(u0, out), f.point(u1, out), f.point(u1)]))

    def lamps(self, rec):
        d, f, u, z, op = (rec[k] for k in ("d", "f", "u", "z", "op")); q = self.sp; n = d.get("lamps"); main = d["kind"] == "main"
        if n is False or n == 0 or d["kind"] in ("dock",): return
        n = 2 if n is None or n is True else int(n); g = rec.get("wall") or f; uu = rec.get("wu", u)
        if main or q["use"] == "house":
            for s in ((-1, 1) if n > 1 and main else (1,)):
                x = uu + s * (op.w / 2 + (.42 if main else .3))
                if not .15 < x < g.L - .15 or any(a - .2 < x < c + .2 and a_ < z + 2.4 and c_ > z + 1.5 for a, c, a_, c_ in self.shopwindows(g)): continue
                with g.on(x, z + (1.95 if q["use"] == "house" else 2.25)) as p: p.wall_lantern(w=.1, h=.4) if q["use"] == "house" else p.wall_light("sconce")
                self.reserve(g, x - .16, x + .16, z + 1.4, z + 2.5)

    def shopwindows(self, f):
        """Fields of glass that the table puts on a wall: [(from, to, low, high)] along it."""
        return [(self.left(f) + q["from"] - float(f.a @ f.dir), self.left(f) + q["to"] - float(f.a @ f.dir), *q["z"]) for q in self.sp["glass"] if turn(f.head, q["side"]) < 30]

    # ------------------------------------------------------------ porches and porticos
    def porch(self, rec, w, dp, hd):
        """Small roof on posts over the door of a house."""
        f, u, z = rec["f"], rec["u"], rec["z"]; w = min(max(w, 2.0), 2 * min(u, f.L - u) - .1); top = min(hd, f.top - .5); gable = self.rnd("porch") < .55; r = .08
        with f.on(u, 0) as p:
            for s in (-1, 1):
                x = s * (w / 2 - .14)
                with p.at(x, -dp + .16, z) as c: c.box(-r, r, -r, r, 0, top - z, WHITE, skip="TD", collide=True); c.box(-r * 1.4, r * 1.4, -r * 1.4, r * 1.4, 0, .1, WHITE, skip="D", lod=MID); c.box(-r * 1.4, r * 1.4, -r * 1.4, r * 1.4, top - z - .1, top - z, WHITE, skip="T", lod=MID)
            p.deck([(-w / 2, -dp), (w / 2, -dp), (w / 2, 0), (-w / 2, 0)], top, top + .24, WHITE, collide=False); rm, rt = self.roofmat(), self.rooftint()
            if gable:
                rise = w / 2 * .55; a, o = w / 2 + .14, .16
                p.poly([(-w / 2, -dp, top + .24), (w / 2, -dp, top + .24), (0, -dp, top + .24 + rise)], WHITE)
                for s in (-1, 1): t = rise / (w / 2); q = [(s * a, -dp - o, top + .24 - .14 * t), (0, -dp - o, top + .27 + rise), (0, .1, top + .27 + rise), (s * a, .1, top + .24 - .14 * t)]; p.poly(q if s < 0 else q[::-1], rm, tint=rt); p.poly([(x, y, v - .06) for x, y, v in (q[::-1] if s < 0 else q)], WHITE, lod=MID); e = [(s * a, -dp - o, top + .18 - .14 * t), (s * a, -dp - o, top + .24 - .14 * t), (0, -dp - o, top + .27 + rise), (0, -dp - o, top + .15 + rise)]; p.poly(e if s > 0 else e[::-1], WHITE); v = top + .24 - .14 * t; e = [(s * a, -dp - o, v - .06), (s * a, .1, v - .06), (s * a, .1, v), (s * a, -dp - o, v)]; p.poly(e if s > 0 else e[::-1], WHITE, lod=MID)
            else: p.quad((-w / 2 - .1, -dp - .1, top + .24), (w / 2 + .1, -dp - .1, top + .24), (w / 2 + .1, 0, top + .52), (-w / 2 - .1, 0, top + .52), rm, tint=rt); p.sweep([(-w / 2, 0), (-w / 2, -dp), (w / 2, -dp), (w / 2, 0)], P.cornice(.14, .1), WHITE, z=top + .1)
        self.reserve(f, u - w / 2 - .1, u + w / 2 + .1, top - .1, top + (.45 + w / 2 * .55 if gable else .6))

    def portico(self, rec, po):
        """Columns, entablature, pediment or flat roof, floor and steps in front of the main door."""
        q = self.sp; b = self.b; f, z, d = rec["f"], rec["z"], rec["d"]; c = self.place(po); shape = (po.get("shape") or "").lower(); mat = po.get("mat", WHITE); giant = po.get("giant", True); bump = (self.m.get("bumps") or [None])[0]; W, D = float(po["w"]), float(po["d"])
        u0 = f.u_of(*c); y0 = float(f.out @ (np.array([c[0], c[1]]) - f.a))
        if bump and not po.get("free"): u0 = f.u_of((bump[0] + bump[2]) / 2, 0); W = min(W, bump[2] - bump[0] - .3); D = float(np.clip(-f.a[1] - bump[1] * 1.0 if False else (f.a[1] - bump[1]) - .3, 1.6, D + 1.5))
        elif f.shell.cut or not bump: D = D if not f.shell.cut else float(f.a[1] - (f.shell.ring[:, 1].min() + f.shell.ov))
        th = re.search(r"([\d.]+)\s*(?:thick|at the foot)", shape); r = float(po.get("r") or (float(th[1]) / 2 if th else .34 if giant else .16)); n = int(po["cols"]); square = "square" in shape and "round" not in shape; ent = float(po.get("entablature", .8)); zc = min(z + float(po["h"]), f.top + (0 if f.shell.cut else 1.2) - .1); under = bool(f.shell.cut); zt = zc + ent if not under else f.shell.p["z"] - .13
        if under: zc = min(zc, zt - .25); ent = zt - zc
        X = W / 2 - r * 1.3; pairs = "pair" in shape; mid = float(po.get("middle", 1.0)); xs = np.linspace(-X, X, n)
        if n == 4 and mid != 1: g = 2 * X / (2 + mid); xs = np.array([-X, -X + g, X - g, X])
        if pairs and n > 4: k = np.linspace(-X + .16, X - .16, n // 2); xs = np.sort(np.r_[k - .16, k + .16])
        if pairs and n == 4: xs = np.array([-X, -X + max(3.2 * r, .5), X - max(3.2 * r, .5), X])
        order = "ionic" if "ionic" in shape else "doric" if "doric" in shape else "tuscan"; fl = 20 if "fluted" in shape else 0; base = "brick_red" if self.wmat in BRICK and self.wmat != "brick_white" else "step_stone"; base = po.get("base", self.wmat if self.wmat in BRICK else base); yf = -D
        back = f; dr = po.get("recess"); k = self.over(f, u0 - W / 2, u0 + W / 2); f.gr[k] = np.minimum(f.gr[k], z - .02); f.paved[k] = True
        if dr: back = f.recess(Void(dr["w"], dr["h"], depth=dr["d"]), u0, z); self.adopt(back, f, u0 - back.L / 2, dr["d"]); self.reserve(f, u0 - dr["w"] / 2, u0 + dr["w"] / 2, -99, z + dr["h"])
        shift = u0 - back.L / 2 if back is not f else 0.0; ud = rec["u"] - shift; op = rec["op"]; back.put(op, ud, z); x0, x1, *_ = op.bounds(); self.reserve(back, ud + x0 - .15, ud + x1 + .15, z - .4, z + op.h + .45); rec.update(wall=back, wu=ud, front=True)
        self.pin = d.get("record"); n1, h1, o1 = self.flight(f, u0, W, z, D + .02, "step_stone"); sw = float(po.get("steps_w", W - 4 * r if n1 > 1 else W)); fz = z - .02; full = [(-W / 2 - .05, yf - .05), (W / 2 + .05, yf - .05), (W / 2 + .05, 0), (-W / 2 - .05, 0)]
        with f.on(u0, 0) as p:
            floor = po.get("floor", "paver_brick" if base in BRICK else "step_stone"); a = back.L / 2
            if dr: p.quad((-a, -.02, fz), (a, -.02, fz), (a, dr["d"] + .02, fz), (-a, dr["d"] + .02, fz), floor); p.collide_quad((-a, -.02, fz), (a, -.02, fz), (a, dr["d"] + .02, fz), (-a, dr["d"] + .02, fz)); p.quad((-.5, dr["d"] * .5 - .09, z + dr["h"] - .02), (-.5, dr["d"] * .5 + .09, z + dr["h"] - .02), (.5, dr["d"] * .5 + .09, z + dr["h"] - .02), (.5, dr["d"] * .5 - .09, z + dr["h"] - .02), "lamp_glow", lod=MID); p.mark("light", 0, dr["d"] * .5, z + dr["h"] - .1, light="ceiling")
            p.extrude(full, min(self.ground(f, u0 + k * W, D) for k in (-.5, 0, .5)) - .5, fz, base, cap_mat=floor, collide=True)
            if n1:
                n1, h1, o1 = self.flight(f, u0, sw, z - .02, D + .05, base)
                with p.at(0, yf - .05, fz) as s: s.steps(sw, max(n1, 1), h1 if n1 else .1, .32, "brick_red" if base in BRICK and base != "brick_white" else base if base not in BRICK else "step_stone", landing=0, side_mat=base, below=.6, cheeks=None)
                self.pin = None
                if n1 >= 3 or po.get("rails"):
                    for s in ((-1, 1) if sw > 3 else (-1, 1)): xx = s * min(sw / 2 - .2, 1.55); p.handrail([(xx, yf - .1, fz), (xx, yf - .05 - (n1 - 1) * .32, fz - (n1 - 1) * h1)], end=.25, rails=1, mat="bronze_dark")
            for x in xs:
                with p.at(float(x), yf + r * 1.35, fz) as s: self.support(s, r, zc - fz, order, mat, square, fl, "taper" in shape)
            for sx in (-1, 1):  # pilasters on the wall
                with p.at(float(np.clip(u0 + sx * X, r, f.L - r) - u0) if 2 * r < f.L else float(sx * X), 0, fz) as s: s.pilaster(1.7 * r, zc - fz, .1 + (.03 if back is not f else 0), mat, lod=MID)
            bw = 2 * r * .92; yb = yf + r * 1.35 + bw / 2; a = W / 2; ob = min(.32, ent * .4)
            T = "" if under else "T"; p.box(-a, a, yb - bw, yb, zc, zt, mat, skip=T); p.box(-a, -a + bw, yb, 0, zc, zt, mat, skip=T + "F"); p.box(a - bw, a, yb, 0, zc, zt, mat, skip=T + "F"); p.quad((-a + bw, 0, zc + ob), (a - bw, 0, zc + ob), (a - bw, yb, zc + ob), (-a + bw, yb, zc + ob), mat)
            line = [(-a, 0), (-a, yb - bw), (a, yb - bw), (a, 0)]; p.sweep(line, Profile(0, 0).to(.035, .0).to(.035, .05).to(0, .06), mat, z=zc + ent * .38, lod=MID)
            if ent > 1.3 and "wreath" in (po.get("note") or ""): self.wreaths(p, W, yb - bw, zc + ent * .62)
            if not under: self.portico_roof(p, po, f, u0, a, yb - bw, zt, mat)
            if po.get("balcony") or "balcony" in (po.get("note") or ""): self.balcony(p, po, D, xs, r)
            if not under and po.get("round_window") is None and False: pass
        rec["u_front"] = u0; self.pad(f, u0 - W / 2 - .1, u0 + W / 2 + .1, o1 + .1); self.reserve(f, u0 - W / 2 - .12, u0 + W / 2 + .12, -99, z - .04); self.walks.append(dict(f=f, u=u0, out=o1 + .1, w=1.6, z=z - n1 * h1, main=True, house=True)); rec.update(out=o1 + .15, wide=W); self.behind(back, po, rec, W, z, zc, shift)

    def support(self, p, r, h, order, mat, square, flutes, taper):
        """One column or pillar with its foot in the origin."""
        if taper:
            p.box(-r * 1.25, r * 1.25, -r * 1.25, r * 1.25, 0, .22, mat, skip="D", lod=MID); q = lambda a, zz: np.array([(-a, -a, zz), (a, -a, zz), (a, a, zz), (-a, a, zz)]); p.loft([q(r, 0), q(r * .72, h - .16)], mat, smooth_u=False); p.box(-r, r, -r, r, h - .16, h, mat); p.collide_box(-r, r, -r, r, 0, 2.5)
        elif square:
            a = r * .92; p.box(-a, a, -a, a, 0, h, mat, skip="TD", collide=True); ring = [(-a, -a), (a, -a), (a, a), (-a, a)]; p.sweep(ring, Profile(0, 0).to(.05, 0).to(.05, .18).to(.02, .24).to(0, .24), mat, z=0, closed=True, lod=MID); p.sweep(ring, P.cap(min(.26, h * .06), .06), mat, z=h - min(.26, h * .06), closed=True, lod=MID)
        else: p.column(r, h, order, mat, flutes=flutes, n=(18, 9, 5))

    def portico_roof(self, p, po, f, u0, a, yf, zt, mat):
        """Pediment with its own roof that runs back into the main slope, or a flat roof behind a low blocking course."""
        main = f.shell; k = min(.34, float(po.get("entablature", .8)) * .45); pr = P.cornice(k, k * .95); sl = np.tan(np.radians(main.p["pitch"])) if not main.flat else 0; ze = main.p["z"]
        if po.get("pediment"):
            pitch = float(po.get("pitch", np.clip(main.p["pitch"] or 24, 20, 30))); t = np.tan(np.radians(pitch)); rise = a * t; o = pr.depth
            p.sweep([(-a, .3), (-a, yf), (a, yf), (a, .3)], pr, mat, z=zt)
            with p.at(0, yf, zt) as q:
                q.pediment(2 * a, rise, mat, profile=pr, base=False)
                q.poly([(-a, -.002, 0), (a, -.002, 0), (a, -.002, k + .02), (-a, -.002, k + .02)], mat); z1 = k; q.poly([(-a, 0, z1), (a, 0, z1), (0, 0, z1 + rise)], mat)
                if po.get("round_window", True):
                    with q.at(0, 0, z1 + rise * .42, tilt=(90, 0)) as s: self.oculus(s, float(po.get("oculus", min(.42, rise * .22))), mat)
            top = zt + k + rise + .05; back = (top - ze) / sl - main.ov + .25 if sl else .3; lift = pr.height * .35; w = a + o + .05; e = zt + k - o * t + .04 + lift * 0; q = [(-w, yf - o - .05, e - .05 * t), (0, yf - o - .05, top + .02), (0, max(back, .3), top + .02), (-w, max(back, .3), e - .05 * t)]
            for s in (1, -1): r = [(s * x, y, v) for x, y, v in q]; p.poly(r if s > 0 else r[::-1], self.roofmat(), tint=self.rooftint())
            for s in (1, -1): r = [(s * x, y, v - .05) for x, y, v in q]; p.poly(r[::-1] if s > 0 else r, mat, lod=MID)
            y0 = yf - o - .05; p.poly([(-w, y0, e - .05 * t - .05), (0, y0, top - .03), (0, y0, top + .02), (-w, y0, e - .05 * t)], mat); p.poly([(0, y0, top - .03), (w, y0, e - .05 * t - .05), (w, y0, e - .05 * t), (0, y0, top + .02)], mat)
            for s in (1, -1): x0 = s * w; r = [(x0, yf - o - .05, e - .05 * t - .09), (x0, max(back, .3), e - .05 * t - .09), (x0, max(back, .3), e - .05 * t), (x0, yf - o - .05, e - .05 * t)]; p.poly(r if s > 0 else r[::-1], mat, lod=MID)
            self.gable_top = top
        else:
            h = float(po.get("parapet", .45)); p.sweep([(-a, .3), (-a, yf), (a, yf), (a, .3)], pr, mat, z=zt); z1 = zt + k; line = [(-a + .1, .3), (-a + .1, yf + .1), (a - .1, yf + .1), (a - .1, .3)]
            p.poly([(-a, yf, z1), (a, yf, z1), (a, .4, z1), (-a, .4, z1)], "roof_membrane")
            if po.get("rail"): p.handrail([(-a + .15, .2), (-a + .15, yf + .15), (a - .15, yf + .15), (a - .15, .2)], h=.85, kind="pickets", mat=mat, z=z1)
            else: p.sweep(line, Profile(0, 0).to(0, h - .08).to(.05, h - .08).to(.05, h).to(-.2, h).to(-.2, 0), mat, z=z1)

    def oculus(self, p, R, mat):
        """Round window in a pediment, drawn on the wall: moulded ring with four key blocks, glass and a wheel of bars. Local z points out of the wall."""
        if R < 0 or self.sp["portico"].get("fan"):  # half-round fan light
            R = abs(R); t = np.linspace(0, np.pi, 13); arc = lambda r, h: np.c_[np.cos(t) * r, np.sin(t) * r - R * .4, np.full(13, h)]
            p.poly(arc(R, .02), "glass_window", lod=MID); p.grid(np.stack([arc(R + .11, .0), arc(R + .11, .05), arc(R, .05), arc(R, .02)], 0), mat, flip=True, lod=MID); p.box(-R - .11, R + .11, -R * .4 - .09, -R * .4, 0, .06, mat, skip="D", lod=MID)
            for k in (45, 90, 135): c, s = np.cos(np.radians(k)), np.sin(np.radians(k)); a = np.array([c * R * .2, s * R * .2 - R * .4]); e = np.array([c * R, s * R - R * .4]); o = np.array([-s, c]) * .012; p.poly([(*(a - o), .04), (*(e - o), .04), (*(e + o), .04), (*(a + o), .04)], mat, lod=FINE)
            return
        p.revolve(Profile(R + .15, 0).to(R + .15, .035).to(R + .11, .07).to(R + .04, .07).to(R, .02), mat, n=(24, 12, 0), caps=False); t = np.linspace(0, 2 * np.pi, 25)[:-1]; p.poly(np.c_[np.cos(t) * R, np.sin(t) * R, np.full(24, .022)], "glass_window", lod=MID)
        for k in range(4):
            c, s = np.cos(k * np.pi / 2), np.sin(k * np.pi / 2); x, y = c * (R + .1), s * (R + .1); a, b = (.13, .075) if c * c > .5 else (.075, .13); p.box(x - a, x + a, y - b, y + b, 0, .095, mat, skip="D", lod=FINE)
            with p.at(0, 0, 0, rot=45 * k) as q: q.box(-R, R, -.011, .011, .022, .042, mat, skip="DLR", lod=FINE)
        p.revolve(Profile(R * .3, .02).to(R * .3, .045).to(R * .3 - .022, .045).to(R * .3 - .022, .02), mat, n=(14, 0, 0), caps=False)

    def wreaths(self, p, W, y, z):
        """Rings of leaves in the frieze."""
        n = int(W / 1.16); R = .27; t = np.linspace(0, 2 * np.pi, 15)[:-1]
        for x in (np.arange(n) - (n - 1) / 2) * W / n: p.pipe(np.c_[x + np.cos(t) * R, np.full(14, y - .03), z + np.sin(t) * R], .055, "paint_cream", n=(6, 0, 0), closed=True, lod=FINE)

    def balcony(self, p, po, D, xs, r):
        """Iron balcony over the door, or a gallery between the columns."""
        z1 = self.level[1]; g = po.get("balcony") is True; w, d = (float(xs[-1] - xs[0]) + 2 * r, D - r * 2.2) if g else (float(po.get("balcony_w", 2.6)), .95); a = w / 2
        p.deck([(-a, -d), (a, -d), (a, 0), (-a, 0)], z1 - (.22 if g else .14), z1 - .04, WHITE, collide=False); m = WHITE if "white" in (po.get("note") or "") and "iron" not in (po.get("note") or "") else "bronze_dark"; p.handrail([(-a + .05, 0), (-a + .05, -d + .06), (a - .05, -d + .06), (a - .05, 0)], h=.95, kind="pickets", mat=m, z=z1 - .04, spacing=.13)
        if not g: [p.at(s * (a - .35), 0, z1 - .22).__enter__().bracket(.14, .6, .5, WHITE, kind="scroll") for s in ()]

    def behind(self, back, po, rec, W, z, zc, shift):
        """Windows of the wall behind the columns: beside the door and on the upper floor."""
        side = back is not rec["f"]; mid = back.L / 2 if side else rec["wu"]
        if po.get("balcony") or "balcony" in (po.get("note") or "") or po.get("upper_door"):
            if po.get("rows") is None: self.window_at(back, mid, 1, {**self.sp["window"], "sill": .12, "h": 2.2, "kind": "casement", "panes": "2x4", **(po.get("window") or {}), **(po.get("upper_door") or {})}, room=13)
        if po.get("rows") is not None:  # read off a photograph: dict(storey, us from the middle of the portico, w, h, sill ...)
            for w in po["rows"]: [self.window_at(back, (back.L / 2 if side else rec["u_front"]) + x, w["storey"], {**self.sp["window"], **{k: v for k, v in w.items() if k not in ("us", "storey")}}, room=w["storey"] * 10 + 3 + i) for i, x in enumerate(w["us"])]
            return
        g = po.get("axes") or []; q = {**self.sp["window"], **(po.get("window") or {})}  # without numbers from a photograph the usual axes of the wall go on behind the columns
        for st in (0, 1):
            if st == 1 and not po.get("giant", True): break
            for x in [s * v for v in g for s in (-1, 1)]: self.window_at(back, mid + x, st, dict(q), room=st * 10 + 3)

    def adopt(self, g, f, u0, out):
        """A pier front gets the surroundings of the wall it stands on."""
        g.shell = f.shell; n = max(2, int(g.L / .2) + 1); g.us = np.linspace(0, g.L, n); g.res = []; j = np.clip(np.searchsorted(f.us, g.us + u0), 0, len(f.us) - 1); g.cover, g.gr, g.paved = f.cover[j], np.full(n, -99.0), np.ones(n, bool); g.head, g.top = f.head, f.top; g.platform = True

    # ------------------------------------------------------------ windows
    def pane(self, q):
        """Filling and transom of a window line."""
        s = str(q.get("panes") or "").lower().replace(" ", ""); k = q.get("kind", "sash"); w, h = q["w"], q["h"]; m = re.match(r"(\d+)/(\d+)", s); lv = re.search(r"(\d)(?:leaves|lights)", s); g = re.findall(r"(\d+)x(\d+)", s)
        if k == "sash":
            a, c = (int(m[1]), int(m[2])) if m else (1, 1); cols = {1: 1, 2: 2, 3: 3, 4: 2, 6: 3, 8: 4, 9: 3, 12: 4}.get(a, 1); return Sash(cols, max(1, a // cols), max(1, c // cols)), {}
        if k == "casement":
            n = int(lv[1]) if lv else (2 if w > .85 else 1); c, r = (int(g[0][0]), int(g[0][1])) if g else (1, 3); over = "light" in s and "over" in s or h > 2.55 and q.get("sill", 1) < .3; kw = {}
            if over: t = h - min(.62, h * .24); kw = dict(div_z=[t], lights={(0, 1): Fixed(int(g[-1][0]) if len(g) > 1 else n * c, int(g[-1][1]) if len(g) > 1 else 1)})
            return Casement(n, min(c, 3), min(r, 5)), kw
        if k == "glassblock" or "block" in s: return Fixed(max(2, int(w / .3)), max(2, int(h / .3)), stile=.02), {}
        c, r = (int(g[0][0]), int(g[0][1])) if g else (1, 1); return Fixed(min(c, 6), min(r, 8)), {}

    def window(self, q):
        """Window from a line of the table; the same line gives the same object."""
        key = tuple(sorted((k, str(v)) for k, v in q.items() if k not in ("note", "side", "storey", "axis", "step"))); C = self.__dict__.setdefault("cache", {})
        if key in C: return C[key]
        t = self.trim; house = self.sp["use"] in ("house", "residence"); light, kw = self.pane(q); w, h = float(q["w"]), float(q["h"]); note = (q.get("note") or "").lower(); door = q.get("sill", 1) < .3; wall = self.wmat; k = dict(depth=float(q.get("depth", .1)), mat=t["frame"], frame=.055 if house else .05, **kw)
        if wall.startswith("siding") or q.get("casing"): k["surround"] = (P.flat(.11, .025), t["band"]); k["sill"] = None if door else dict(h=.05, out=.05, ext=.12, mat=t["band"])
        else:
            if not door: k["sill"] = dict(h=.08 if house else .1, out=.045, ext=.05, mat=t["sill"])
            if q.get("lintel") is False: pass
            elif "lintel" in note or q.get("lintel"): k["lintel"] = dict(h=.24, ext=.12, out=.015, mat=t["band"], splay=.08); k["key"] = dict(w=.17, h=.32, out=.04, mat=t["band"]) if "key" in note else None
            elif wall in BRICK and t["soldier"]: k["lintel"] = dict(h=.2032, soldier=True, mat=wall)
            elif wall in BRICK and not house and self.rnd("lt") < .6: k["lintel"] = dict(h=.2, ext=.1, out=.01, mat=t["stone"])
        sh = q.get("shutters")
        if sh and w < 1.35 and not door: k["shutters"] = dict(w=w * .5, mat="paint_black")
        if q.get("shape"): k["shape"] = q["shape"]; k["rise"] = q.get("rise")
        C[key] = Window(w, h, light, **k); return C[key]

    def window_line(self, f, storey, axis, n):
        """What the table says about the window at one place."""
        q = dict(self.sp["window"]); q.pop("step", None)
        if storey > 0 and q["h"] > self.t - q["sill"] - .35: q["h"] = max(.6, self.t - q["sill"] - .35)
        for w in self.sp["windows"]:
            if "us" in w or "xs" in w or not any(k in w for k in ("w", "h", "sill", "kind", "none", "niche", "shape")): continue
            if w.get("side") is not None and turn(f.head, w["side"]) > 25 or w.get("storey") is not None and storey != w["storey"] or w.get("axis") is not None and (axis + 1 not in np.atleast_1d(w["axis"]).tolist() or n is None) or w.get("part") and w["part"] != f.shell.name: continue
            q.update({k: v for k, v in w.items() if k not in ("side", "storey", "axis", "part")})
        return q

    def window_at(self, f, u, storey, q, room=None, check=True):
        """Put a window if the rules allow it: not in the ground, not behind another roof, not in a corner or a door."""
        if q is None or q.get("none"): return False
        z = self.level[storey] + q["sill"]; top = f.top - (.18 if not f.shell.flat else .25)
        if z + q["h"] > top:
            if top - z < .72 * q["h"]: return False
            q = dict(q, h=round(top - z, 2))
        op = self.window(q); x0, x1, v0, v1 = op.bounds(); ext = .5 * q["w"] + .06 if q.get("shutters") and q["w"] < 1.35 and q["sill"] > .3 else 0.0; a, c = u + x0, u + x1
        if a < .28 or c > f.L - .28: return False
        if check:
            if not self.free(f, a, c, z + v0, z + v1, .14) or not self.open(f, a - .15, c + .15, z - .25): return False
            k = self.over(f, a, c); need = q.get("clear", CLEAR if q["sill"] > .3 else -.03)
            if "clear" in q and self.use: self.b.foot_ok(4, q.get("why", "a photograph shows windows that reach down to the shrubs in front"), *[float(v) for v in f.point(u)], r=1.5)
            if (f.gr[k].max() + need > z) and not getattr(f, "platform", False):
                if need > 0 or not f.paved[k].all() or f.gr[k].max() - .02 > z: return False
            if storey < 0 and self.level[0] - f.gr[k].max() < 2.35: return False
        if ext and (a - ext < .1 or c + ext > f.L - .1 or not self.free(f, a - ext, c + ext, z, z + q["h"], .04)): op = self.window({k: v for k, v in q.items() if k != "shutters"})
        use = self.use(storey, f); room = None if room is None else int(rnd(self.id, f.i, storey, room) * 255); nc = q.get("niche"); put = lambda g, x: g.put(op, x, z, use=use, floor=self.level[storey], room=room)
        if nc and self.free(f, u - nc["w"] / 2, u + nc["w"] / 2, z + v0, self.level[storey] + nc["h"], .05): back = f.recess(Void(nc["w"], nc["h"], depth=nc.get("d", .12), shape=nc.get("shape", "round"), passage=False), u, self.level[storey] + nc.get("z", 0)); put(back, back.L / 2); self.reserve(f, u - nc["w"] / 2, u + nc["w"] / 2, self.level[storey], self.level[storey] + nc["h"])
        else: put(f, u)
        self.reserve(f, a - ext, c + ext, z + v0, z + v1); return True

    def high(self, f, u, q, room):
        """Where the ground stands too high for the usual window of the ground floor: a low one under the same lintel, no blank wall."""
        if q is None or q.get("none") or q["sill"] <= .3: return False
        k = self.over(f, u - q["w"] / 2, u + q["w"] / 2); s = float(f.gr[k].max()) + CLEAR + .03 - self.level[0]; h = q["sill"] + q["h"] - s
        return q["sill"] < s and h > .48 and self.window_at(f, u, 0, {**q, **({} if h > .7 * q["h"] and q.get("kind") != "sash" else {"kind": "fixed", "panes": "2x1" if h < .9 else "2x2"}), "sill": round(s, 2), "h": round(h, 2), "shutters": None}, room=room)

    def use(self, storey, f):
        u = self.sp["use"]
        if u == "house": return "bedroom" if storey > 0 else "hall" if rnd(self.id, "g", f.i) < .4 else "library"
        if u == "residence": return "bedroom" if storey > 0 else "lobby"
        return dict(lab="lab", library="library", classroom="classroom", church="hall", shop="lobby").get(u, "office")

    def axes(self, f):
        """Centres of the window bays of a wall: (list of u, list of the axis numbers)."""
        q = self.sp
        for a in q["axes"]:
            if turn(f.head, a.get("side", f.head)) > 25 or a.get("part") and a["part"] != f.shell.name: continue
            left = self.left(f); at = a["xs"] if "xs" in a else [left + v for v in a["us"]] if "us" in a else [left + a["first"] + k * a["step"] for k in range(a["n"])]; u = [v - float(f.a @ f.dir) for v in at]; ok = [(v, k) for k, v in enumerate(u) if .5 < v < f.L - .5]; return [v for v, _ in ok], [k for _, k in ok]
        st = float((q["window"] or {}).get("step") or 3.2); D = [e["u"] for e in self.done_doors if e["f"] is f and e["d"]["kind"] in ("main", "side")]; n = max(1, int(round(f.L / st)))
        if f.L < 2.2: return ([f.L / 2], [0]) if f.L > 1.7 else ([], [])
        if D and abs(D[0] - f.L / 2) < .9 and n % 2 == 0: n = n + 1 if f.L / (n + 1) > .82 * st else n - 1
        s = f.L / n; us = (np.arange(n) + .5) * s
        if D: k = int(np.argmin(np.abs(us - D[0]))); us = us + (D[0] - us[k]) if n > 2 else us
        return [float(v) for v in us if .6 < v < f.L - .6], list(range(n))

    def left(self, f): """Coordinate, along a wall, of the left end of the whole front it belongs to."""; return min(float(g.a @ f.dir) for g in self.sides() if turn(g.head, f.head) < 25)

    def places(self, f, w): """Where on a wall the table puts something: `xs` in the frame of the building, along the wall; `us` from the left end of that front."""; o = float(f.a @ f.dir); return [v - o for v in w["xs"]] if "xs" in w else [self.left(f) + v - o for v in w["us"]]

    def windows(self):
        q = self.sp
        if q["window"] is None: return
        for w in q["windows"]:  # at places read off a photograph
            if "us" not in w and "xs" not in w: continue
            for f in self.sides():
                if w.get("side") is not None and turn(f.head, w["side"]) > 25 or w.get("part") and w["part"] != f.shell.name: continue
                for i, u in enumerate(self.places(f, w)):
                    if .3 < u < f.L - .3: self.window_at(f, u, w.get("storey", 0), {**{k: v for k, v in q["window"].items() if k != "step"}, **{k: v for k, v in w.items() if k not in ("side", "storey", "us", "xs", "part")}}, room=i + 40)
        for f in self.sides():
            if f.L < 1.7 or any(turn(f.head, s) < 25 for s in q["blank"]) or f.shell.given.get("blank") or getattr(f, "bare", False) == "all": continue
            us, no = self.axes(f); n = f.shell.given.get("storeys") or 40; shed = f.shell.given.get("windows");
            if shed == 0: continue
            for st in range(-3, max(self.n + 2, 1)):
                if st >= n or st not in self.level: continue
                for u, k in zip(us, no):
                    w = self.window_line(f, st, k, len(us))
                    if not self.window_at(f, u, st, w, room=k // 2) and st == 0: self.high(f, u, w, k // 2)

    # ------------------------------------------------------------ foot of the walls
    def plinths(self):
        """Proud base with a level top edge; on a slope it goes down or up in jumps between the bays, never slanting."""
        q = self.sp; k = q["plinth"]; house = q["use"] == "house"; mat = k.get("mat") or (self.wmat if house and self.wmat in BRICK else "stucco_grey" if house else ("concrete_smooth", "granite", "limestone")[int(self.rnd("pl") * 3)]); mat = "brick_red" if mat == "brick_white" and False else mat; base = q["z0"] + (self.k["plinth"] if not k.get("top") else k["top"]); out = .035 if house else .05
        for f in self.sides():
            free = f.cover < q["z0"] + .3
            if free.sum() * .2 < .6 or getattr(f, "bare", False): continue
            low = [r for r in f.ops if r["v"] < self.level[0] - 1.2]; need = f.gr + .16; top = np.full(len(f.us), np.nan); st = [z for z in (base - 3 * self.t, base - 2 * self.t, base - self.t) if any(r["v"] < z + self.t - .3 for r in low)]
            for i, u in enumerate(f.us):  # the plinth belongs to the lowest storey that stands free here: below its windows and one bay beyond them
                c = [z for z in st if any(r["v"] < z + self.t - .3 and abs(r["u"] - u) < 4.5 for r in low)] + [base]; v = next((z for z in c if z >= need[i]), None); top[i] = v if v is not None else base + np.ceil((need[i] - base) / .45) * .45
            if (f.gr.max() - f.gr.min() > .9 or low) and len(top) > 10:  # no narrow teeth: a level lasts at least two metres
                for _ in range(3):
                    i = 0
                    while i < len(top):
                        j = i
                        while j + 1 < len(top) and abs(top[j + 1] - top[i]) < .01: j += 1
                        if (j - i) * .2 < 2.0 and (i or j < len(top) - 1): v = max(top[i - 1] if i else -99, top[j + 1] if j + 1 < len(top) else -99); top[i:j + 1] = max(v, top[i]) if v < top[i] and need[i:j + 1].max() > v else v
                        i = j + 1
            w = max(1, int(.7 / .2)); top = np.array([top[max(0, i - w):i + w + 1].max() for i in range(len(top))]); i = 0
            while i < len(top):
                j = i
                while j + 1 < len(top) and abs(top[j + 1] - top[i]) < .01 and free[j + 1] == free[i]: j += 1
                if free[i] and top[i] < f.top - .3: self.plinth_piece(f, f.us[i] if i else 0.0, f.us[min(j + 1, len(top) - 1)] if j + 1 < len(top) else f.L, float(top[i]), mat, out, end=j + 1 >= len(top))
                i = j + 1

    def plinth_piece(self, f, u0, u1, z, mat, out, end):
        cuts, gaps = [], []
        for r in f.ops:
            x0, x1, v0, v1 = r["op"].bounds(); s = .02
            if r["v"] + v0 < z - .01 and r["v"] + v1 > f.gr.min() - .3:
                cuts.append((r["u"] + x0 - s, r["u"] + x1 + s))
                if isinstance(r["op"], Door) and r["v"] + v0 < z - .4: gaps.append(cuts[-1])  # the far sheet leaves doors open as well: it stands before the far picture of a door
        lo = float(f.z0) if hasattr(f, "z0") and f.z0 else float(f.gr.min() - .5); lo = min(lo, float(np.nanmin(f.gr)) - .5); iv = [(u0, u1)]
        for a, c in cuts: iv = [p for x, y in iv for p in ((x, min(y, a)), (max(x, c), y)) if p[1] - p[0] > .06]
        nx = f.run.sides[(f.i + 1) % len(f.run.sides)]; convex = float(f.dir[0] * nx.dir[1] - f.dir[1] * nx.dir[0]) > .2 and f.run.closed
        pv = f.run.sides[f.i - 1]; e0 = u0 - .06 if u0 < 1e-3 and f.run.closed and float(pv.dir[0] * f.dir[1] - pv.dir[1] * f.dir[0]) > .2 else u0; e1 = u1 + .06 if end and convex else u1  # the far sheets meet at the corners
        with f.on(0, 0) as p:
            tint = self.sp["wall"][0]["tint"] if mat == self.wmat else None
            far = [(u0, u1)] if self.b.thrift else []
            for a, c in gaps: far = [p_ for x, y in far for p_ in ((x, min(y, a)), (max(x, c), y)) if p_[1] - p_[0] > .06]
            for a, c in far: a, c = e0 if a == u0 else a, e1 if c == u1 else c; p.quad((a, -.06, lo), (c, -.06, lo), (c, -.06, z), (a, -.06, z), mat, tint=tint, lod=(2,))
            for a, c in iv: c = c + out if end and abs(c - f.L) < 1e-3 and convex else c; p.sweep([(a, 0), (c, 0)], Profile(0, lo).to(out, lo).to(out, z - out).to(0, z), mat, lod=MID, tint=tint, bevel=0)

    def strips(self):
        """Half a metre of gravel along the walls, laid on the terrain, with an edge that keeps the lawn out."""
        b = self.b; pads = shapely.union_all(self.pads).buffer(.02) if self.pads else Polygon(); solid = shapely.union_all([s.poly for s in self.shells]); W = .5; mat = "roof_gravel"; edge = "step_concrete" if self.sp["use"] != "house" else "brick_red"
        for f in self.sides():
            if getattr(f, "bare", False): continue
            free = f.cover < f.gr + .5; n = max(2, int(f.L / .8) + 1); us = np.linspace(-W, f.L + W, n + 2); run = []
            def flush():
                if len(run) > 1:
                    a = np.array(run); A, B = f.a + f.dir * a[:, None] + f.out * W, f.a + f.dir * a[:, None] + f.out * .01; za, zb = b.ground(*A.T) + .035, b.ground(*B.T) + .035; Pt = np.stack([np.c_[A, za], np.c_[B, np.maximum(zb, za - .1)]], 1); b.grid(Pt, mat, lod=MID, tint=110); Lo = np.stack([np.c_[A, za - .16], np.c_[A, za]], 1); b.grid(Lo, edge, lod=FINE)
                run.clear()
            for u in us:
                q = f.a + f.dir * u + f.out * W * .6; c = b.campus(q); pv = bool(foot.world().paved(*(b.campus(f.a + f.dir * np.clip(u, 0, f.L) + f.out * .9)))); ok = 0 <= u <= f.L and free[np.argmin(np.abs(f.us - u))] and not shapely.contains_xy(pads, *q) and not shapely.contains_xy(solid, *q) and not pv
                if ok: run.append(u)
                else: flush()
            flush()

    # ------------------------------------------------------------ roofs
    def roofmat(self):
        """Covering of the sloping roofs: measured in the aerial photograph of 2025 (`skin`), else what the photograph from the street shows, else a shingle by chance."""
        k = (self.sp["line"].get("skin") or {}).get("mat")
        if k: return houses.cover(k)
        c = (self.sp["roof"] or {}).get("rgb")
        if c and (self.sp["roof"] or {}).get("mat") == "roof_shingle_brown" and (max(c) - min(c)) / max(c) < .16: return "roof_shingle_grey"  # weathered brown is closer to the grey shingle
        return (self.sp["roof"] or {}).get("mat") if (self.sp["roof"] or {}).get("mat") in ("roof_shingle_grey", "roof_shingle_brown", "roof_tile", "roof_slate", "roof_tile_flat", "roof_metal", "roof_copper") else houses.shingle(self)

    def rooftint(self):
        k = self.sp["line"].get("skin") or {}
        if "tint" in k: return int(k["tint"])
        c = (self.sp["roof"] or {}).get("rgb"); return int(np.clip(128 + ((table.luminance(c) - 128) * .8 if c else 0) + (self.rnd("rt") - .5) * 50, 40, 216))

    def flatmat(self, s):
        """Covering of a flat roof and its tint."""
        g, q = s.given, self.sp; k = q["line"].get("flat") or {}; m = g.get("mat") or k.get("mat") or ((q["roof"] or {}).get("mat") if (q["roof"] or {}).get("kind") == "flat" else None) or ("roof_membrane_grey" if q["use"] == "house" and self.b.thrift else "roof_gravel" if q["use"] == "house" else "roof_membrane"); return m, g.get("tint", k.get("tint") if m == k.get("mat") else None)

    def roofs(self):
        b = self.b; q = self.sp; home = q["use"] == "house"; rm, rt = self.roofmat(), self.rooftint()
        for s in self.shells:
            p = s.p; g = s.given
            if s.flat:
                fm, ft = self.flatmat(s); m, t = s.w[0]._mat_at(p["z"], 0); cop = g.get("coping") or (WHITE if home else "aluminium" if self.rnd("cop") < .45 else self.trim["stone"]); b.flat_roof(s.wall, p["z"], fm, parapet=s.para, thick=.25, wall_mat=m, tint=t if s.para else None, coping_mat=cop); s.skin = (fm, ft)
                if s.para and b.thrift: b._ribbon(_clean_ring(s.wall), p["z"] + s.para, p["z"] + s.para + .1, cop, 30, None, None, (2,))  # from afar the coping is left out: its face, or one looks through between the wall and the top of it
                self.units(s); continue
            st = [stage(pitch=p["pitch"], to=p["deck"])] if p["deck"] else [stage(pitch=p["pitch"])]; z = p["z"]
            if g.get("ledge"): st = [stage(run=g["ledge"], rise=.07)] + st; z = z - .07
            ring = s.ring; pm, pt = (houses.cover(g["mat"]), g.get("tint", 128)) if g.get("mat") else (rm, rt); r = s.r = b.roof(ring, z=z, stages=st, gables=[k for k in p["gables"]], mat=pm, tint=pt, tiles=False if home or q["use"] == "residence" else None, **houses.valley(self, pm), deck=(rm if p["gables"] and (home or s.poly.area < 400) else "roof_membrane") if p["deck"] else None, name=s.name); em = WHITE if home or self.rnd("soffit") < .5 else "wood_soffit" if rm == "roof_tile" else "paint_cream"; n = len(ring)
            outer = [k for k in range(n) if k not in p["gables"] and k not in p["inner"]]; gm = q["gutter"] if q["gutter"] in MATERIAL_NAMES else WHITE if home else "copper_brown" if rm == "roof_tile" else "aluminium"; gut = bool(outer) and not g.get("ledge")
            r.eaves(s.w, slope=False, mat=em, drop=.13, far_mat=gm if gut else None, **(dict(lod=MID) if home and b.thrift and not s.cut else {}))
            if home and b.thrift and not s.cut: b.sweep(r.rim(), Profile(0, -.134).to(0, 0), gm if gut else em, closed=True, lod=(2,), min_out=(0, 0, 0), tol=(0, .02, .1))  # from afar the edge of the roof, nothing under it
            if gut: r.gutter(P.gutter(.11, .11), gm, edges=outer)
            self.frieze(s, em); self.pipes(s, outer, gm)

    def frieze(self, s, mat):
        """Board or band under the eave."""
        q = self.sp
        if any(abs(v["z"] + v["h"] - s.p["z"]) < 1.3 for v in q["bands"]): return
        h = .2 if q["use"] == "house" else .28; sd = [f for f in s.w if f.eave not in s.p["gables"] and self.seen(f) > 1]; z = s.p["z"] - .13 - h
        if sd and all(o["v"] + o["op"].h < z for f in sd for o in f.ops): s.w.band(z, P.band(.025, h), mat, sides=sd, lod=MID)

    def pipes(self, s, outer, mat):
        """Down pipes from the gutter to a shoe above the gravel, next to the corners and on long walls between the bays."""
        m = self.sp["pipes"] if self.sp["pipes"] in MATERIAL_NAMES else mat; b = self.b; W = s.w
        for f in W:
            if f.eave not in outer or f.L < 3.2 or f.i == s.white: continue
            want = [.22, f.L - .22] + [f.L * k / (int(f.L / 14) + 1) for k in range(1, int(f.L / 14) + 1)]
            for j, u in enumerate(want):
                if j == 1 and f.L < 9: continue
                c = [v for v in (u, u + .25, u - .25, u + .5, u - .5, u + .8, u - .8) if .12 < v < f.L - .12 and self.free(f, v - .06, v + .06, -99, f.top, .05) and self.open(f, v - .15, v + .15, -90)]
                if not c: continue
                self.pipe(f, c[0], s.ov, s.p["z"] - .16, m)

    def pipe(self, f, u, ov, z, mat):
        g = self.ground(f, u, .25); r = .042; y = -.085; yo = -ov - .02; zz = z - max(.12, (ov - .06) * .75) - .1; pts = [(0, yo, z), (0, yo, z - .1), (0, y, zz), (0, y, g + .3), (0, y - .12, g + .16)] if ov > .16 else [(0, y, z), (0, y, g + .3), (0, y - .12, g + .16)]
        with f.on(u, 0) as p:
            p.pipe(pts, r, mat, n=(7, 4, 0), caps=False, lod=MID)
            if self.b.thrift is True:
                with self.b.middle_only(): p.quad((-r, y - r, g + .1), (r, y - r, g + .1), (r, y - r, z), (-r, y - r, z), mat, lod=(1,))
            for h in np.arange(g + 1.3, zz - .3, 2.3): p.box(-r * 1.5, r * 1.5, y - r * 1.15, 0, h, h + .035, mat, skip="B", lod=FINE)
            with p.at(0, 0, g + .02) as q: q.splash_block(.3, .6)
        self.reserve(f, u - .08, u + .08, -99, z)

    def units(self, s):
        """Machines on a flat roof where the lidar saw something."""
        if s.poly.area < 60 or self.sp["line"].get("units") is False: return
        inner = s.poly.buffer(-.9)
        if inner.is_empty: return
        z = s.p["z"]; H = lambda x, y: z if inner.contains(shapely.Point(x, y)) else np.nan; B = [u for u in self.S.bumps(H, min_h=.55, cell=.7, min_n=5) if .5 < u["w"] < 16 and .5 < u["d"] < 16 and self.machine(u, z)] if self.m["source"] and self.sp["use"] != "house" else []
        for u in sorted(B, key=lambda u: -u["w"] * u["d"])[:14]:
            w, d, h = max(.8, u["w"] - .5), max(.8, u["d"] - .5), float(np.clip(u["h"], .6, 5 if u["w"] * u["d"] > 15 else 2.4))
            if u.get("flue"):
                with self.b.at(u["x"], u["y"], z) as p: p.revolve(Profile(.34, 0).to(.34, u["h"]).to(.28, u["h"]), "metal_panel_light", n=(12, 7, 5), caps=False); p.revolve(Profile(.42, 0).to(.42, .3), "metal_panel_dark", n=(12, 6, 0), caps=False)
            elif w * d > 28 and h > 1.8:
                with self.b.at(u["x"], u["y"], z) as p: p.box(-w / 2, w / 2, -d / 2, d / 2, 0, h, "metal_panel_light" if self.rnd("pent") < .5 else "louver", skip="D", top="roof_membrane")
            elif min(w, d) < 1.1 and h < 1.4:
                with self.b.at(u["x"], u["y"], z) as p: p.exhaust_fan(min(w, d) * .4, h)
            else:
                with self.b.at(u["x"], u["y"], z, rot=0 if w >= d else 90) as p: p.equipment(max(w, d), min(w, d), h)
        if s.p is self.main and s.poly.area > 180 and self.sp["use"] != "house" and not B:
            c = inner.representative_point()
            with self.b.at(c.x + 1.5, c.y, z) as p: p.roof_hatch()

    def machine(self, u, z):
        """Is a cluster of lidar points on a roof a machine and not the crown of a tree above it? Machines have a flat top and mostly the class of the roof."""
        S = self.S; k = (np.abs(S.xy[:, 0] - u["x"]) < u["w"] / 2) & (np.abs(S.xy[:, 1] - u["y"]) < u["d"] / 2) & (S.z > z + .55) & (S.z < z + 9)
        if k.sum() < 4: return False
        h, c = S.z[k] - z, S.cls[k]; roof = float(np.mean(c == 6)); flat = float(np.mean(np.abs(h - np.percentile(h, 90)) < .3)); thin = min(u["w"], u["d"]) < 1.7
        if self.sp["use"] == "plant" and thin and u["h"] > 2.5 and np.mean(c == 1) > .4: u["flue"] = True; return True
        return roof > .45 and (flat > .25 or u["h"] < 2.5) or flat > .7 and u["h"] < 2.5

    def furniture(self):
        """Dormers that a photograph from the street shows; then chimneys, vents and what else stands on roofs, in gables and behind the house (house.py)."""
        D = (self.sp["roof"] or {}).get("dormers")
        for d in (D if isinstance(D, list) else [D] if D else []): self.dormers(d)
        houses.late(self)

    def dormers(self, d):
        for s in sorted((s for s in self.shells if s.r is not None), key=lambda s: -s.poly.area):
            ks = [k for k in range(len(s.ring)) if k not in s.p["gables"] and k not in s.p["inner"]]; e = lambda k: s.ring[(k + 1) % len(s.ring)] - s.ring[k]; out = lambda k: np.array([e(k)[1], -e(k)[0]]) / np.hypot(*e(k)); k = [k for k in ks if turn(heading(self.b.R.T @ out(k)), d["side"]) < 30 and np.hypot(*e(k)) > 4]
            if not k: continue
            k = max(k, key=lambda k: np.hypot(*e(k))); a, L = s.ring[k], np.hypot(*e(k)); t = e(k) / L; w = float(d["w"]); h = float(d.get("h", 1.35)); n = d["n"]; left = min(float((g.ring @ t).min()) for g in self.shells if g.r is not None); us = [v + left - float(a @ t) for v in d["us"]] if "us" in d else [(i + .5) * (L - 1.6) / n + .8 for i in range(n)]; back = float(d.get("back", .85 + (s.given.get("ledge") or 0))); arch = "arch" in (d.get("note") or "") or d.get("kind") == "arch"
            for u in us:
                if not .6 < u < L - .6: continue
                x, y = a + t * u - out(k) * back; g = d.get("win"); wn = Window(g[0], g[1], Fixed(g[2], g[3]), depth=.06, frame=.07, mat=WHITE, surround=(P.flat(.1, .03), WHITE), lod2=False) if g else Window(w - .42, h - .3, Sash(3 if w > 1.2 else 2, 2), depth=.05, frame=.05, lod2=False); s.r.dormer(float(x), float(y), w, h, kind="segment" if arch else d.get("kind", "gable"), window=wn, wall=d.get("mat", "siding_white"), over=d.get("over", .12), pitch=d.get("pitch", 35.0), sill=d.get("sill", 0.0))
            return

    def pilasters(self):
        """Flat white pillars on the wall: pilasters=dict(side, xs | us, w, out, mat, top)."""
        q = self.sp["pilasters"]
        if not isinstance(q, dict) or "xs" not in q and "us" not in q: return
        for f in self.sides():
            if turn(f.head, q["side"]) > 25: continue
            for u in self.places(f, q):
                z0 = self.sp["z0"] - .02; h = q.get("top", f.top - .35) - z0; a = q.get("w", .45) / 2 * 1.2
                if u - a < .02 or u + a > f.L - .02 or not self.open(f, u - a, u + a, z0 + .5) or not self.free(f, u - a, u + a, z0, z0 + h, .02): continue
                with f.on(u, z0) as p: p.box(-a * 1.05, a * 1.05, -q.get("out", .16) - .03, 0, float(f.gr[self.over(f, u - a, u + a)].min()) - .4 - z0, .02, self.wmat, skip="BD", lod=MID); p.pilaster(q.get("w", .45), h, q.get("out", .16), q.get("mat", WHITE))
                self.reserve(f, u - a, u + a, -99, z0 + h)

    # ------------------------------------------------------------ bands
    def bands(self):
        q = self.sp; T = q["bands"]
        for s in self.shells:
            sd = [f for f in s.w if self.seen(f, q["z0"] + 1) > 1 and not getattr(f, "bare", False)]
            if not sd: continue
            for v in T:
                z, h, out = v["z"], v["h"], min(float(v.get("out", .04)), .09)
                if z + h > s.p["z"] + .3 + s.para or z < q["z0"] - .5: continue
                if abs(z + h - s.p["z"]) < .75 and not s.flat: h = s.p["z"] - .135 - z  # a frieze goes up to the soffit
                use = [f for f in sd if all(o["v"] >= z + h - .01 or o["v"] + o["op"].h <= z + .02 for o in f.ops if isinstance(o["op"], Window))]
                if use and h > .05: s.w.band(z, P.belt(h, out) if h < .4 else P.band(out, h), v["mat"], sides=use)
            if not T and q["use"] not in ("house", "plant", "parking") and self.wmat in BRICK and self.n > 1 and self.rnd("belt") < .7:
                z = self.level[1] - .12; use = [f for f in sd if f.L > 2 and all(o["v"] >= z + .2 or o["v"] + o["op"].bounds()[3] <= z for o in f.ops)]
                if use and z < s.p["z"] - 2: s.w.band(z, P.belt(.2, .05), self.trim["stone"], sides=use)

    def glass(self):
        """Fields of glass that the table gives: dict(side, from, to, z=[a, b], grid=[step across, step up])."""
        for g in self.sp["glass"]:
            F = [f for f in self.sides() if turn(f.head, g["side"]) < 30]
            if not F: continue
            left = min(float(f.a @ f.dir) for f in F)
            for f in F:
                a, c = [left + v - float(f.a @ f.dir) for v in (g["from"], g["to"])]; a, c = max(a, .3), min(c, f.L - .3); z0, z1 = max(g["z"][0], float(f.gr[self.over(f, a, c)].max()) + .05), min(g["z"][1], f.top - .2)
                for o in f.ops:  # beside a door that lies in a niche
                    e = o["op"].cell(0)
                    if e is None or o["v"] + e[3] < z0 or o["v"] + e[2] > z1: continue
                    m = o["u"]; lo, hi = m + min(e[0], -e[1]), m + max(e[1], -e[0]); a, c = (a, min(c, lo - .12)) if m > (a + c) / 2 else (max(a, hi + .12), c)
                z0 = max([z0] + [e + .13 for a_, c_, d_, e in f.res if d_ < -90 and z0 - .13 < e < z0 + .6 and a_ < c and c_ > a])  # above landings and ramps
                if c - a < 1.1 or z1 - z0 < 1.2 or not self.free(f, a, c, z0, z1, -.01) or not self.open(f, a, c, z0): continue
                sx, sz = g.get("grid", [1.5, 2.0]); f.put(Curtain(c - a, z1 - z0, cols=max(1, round((c - a) / sx)), rows=max(1, round((z1 - z0) / sz)), mat=self.trim["frame"] if self.trim["frame"] != WHITE else "aluminium"), (a + c) / 2, z0); self.reserve(f, a, c, z0, z1)

    # ------------------------------------------------------------ the whole thing
    def build(self):
        b = self.b; q = self.sp
        if q["use"] == "parking": from deck import deck; return deck(self)
        self.raise_shells(); self.doors(); self.glass()
        from special import SPECIAL
        if self.id in SPECIAL: SPECIAL[self.id](self)
        if self.fixed and self.id not in SPECIAL:
            put = {id(r["d"].get("record")) for r in self.done_doors}; lost = [r for r in self.records if id(r) not in put]
            if lost: print(self.id, "door missing", [(r["kind"], np.round(self.S.local(r["at"]), 2).tolist(), round(r["z"], 2), round(r["head"])) for r in lost])
        houses.early(self); self.pilasters(); self.windows(); houses.fill(self); self.bands(); self.roofs(); self.furniture(); self.plinths(); self.strips(); houses.wells(self)
        from site_walk import walks; walks(self)
        m = next((r for r in self.done_doors if r["d"]["kind"] == "main"), None); b.entrance = tuple(m["f"].point(m["u"])) if m else None; self.notes(); return b

    def notes(self):
        q = self.sp; b = self.b; b.note(("Built by rule from " + (self.m["source"] or "the photographs of 2024 and 2025") + (" and a description read off a photograph: " + ("the front is known, the other sides follow the rule." if q["seen"] else "") if q["seen"] else "; windows, doors and colours are what is usual for such a building, not what somebody has seen.")))


import shapely.ops  # noqa: E402
MATERIAL_NAMES = set(MAT)
