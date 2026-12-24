"""Benches, lamps and bins stand beside a walk, not on it.

A photograph tells where a thing stands to about a metre, which is enough to put a bench into the middle of a walk of 2.5 m.  On a court they may stand where they like; on a walk (paving narrower than `WIDE`)
whatever is further in than a hand's breadth goes to the nearer side, onto the lawn right behind the edge, and a bench turns its front to the walk.  Lamps at a kerb stay, like works of art, signals and signs: they
do stand in pavements; so do bins, which sitedata.py puts where the photographs have them.

place.py calls `beside` once everybody has room to walk.  On its own the program puts the finished list right without drawing lots for the cars again:

    python -X utf8 tools/props/beside.py [--dry]            then pack_places.py, tools/geo/bake_lamps.py, tools/characters/stairs.mjs"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, shapely
from campus import ROOT, head, vec
from sitedata import IN_PAVING
SEAT = {"bench", "bench_new", "bench_stone", "bench_white", "bench_iron", "bench_arm"}; LAMP = {"lamp", "lamp_glass", "lamp_court", "lamp_tall", "lamp_crook"}
WIDE = {**dict.fromkeys(SEAT, 5.2), **dict.fromkeys(LAMP, 5.6)}; IN = {**dict.fromkeys(SEAT, .15), **dict.fromkeys(LAMP, .25)}; KERB = 1.4


def across(S, g):
    """How wide the paving is where the shape g stands, at its narrowest, and how much of that is free on both sides of it; None when its middle is not on paving."""
    c = shapely.get_coordinates(shapely.centroid(g))[0]; best = None
    if S.walk(*c) > -.02: return None
    s = np.arange(0, 12.05, .05)
    for a in range(0, 180, 6):
        u = vec(a); f, b = S.walk(c + s[:, None] * u) >= 0, S.walk(c - s[:, None] * u) >= 0; e, r = s[np.argmax(f)] if f.any() else 12., s[np.argmax(b)] if b.any() else 12.
        if best is None or e + r < best[0]: q = shapely.get_coordinates(g) @ u - c @ u; best = (e + r, e - q.max(), r + q.min())
    return best


def beside(S, R, F, things, shift, reach=2.6):
    """`things`: the list; `shift(o, q)` moves one with everything that belongs to it.  Says what it did."""
    body = [(o, g) for o in things if not o.get("_gone") and o["type"] not in ("stall", "banner") and o.get("up", 0) <= .2 and (g := R.shape(o)) is not None]; tree = shapely.STRtree([g for _, g in body]); n = 0
    for o, g in body:
        t = o["type"]
        if t not in WIDE or "z" in o or t in LAMP and S.road(o["x"], o["y"]) < KERB or any(np.hypot(o["x"] - x, o["y"] - y) < .3 for x, y in IN_PAVING): continue
        w = across(S, g)
        if w is None or w[0] >= WIDE[t] or min(w[1:]) <= IN[t]: continue
        p = np.array([o["x"], o["y"]]); best = None
        for r in np.arange(.05, reach + .01, .05):
            if best and r > best[0] + .3: break
            for a in range(0, 360, 10):
                q = p + r * vec(a)
                if S.walk(*q) < .05 or S.road(*q) < .45: continue
                e = S.walk.out(q); h = head(-e[0], -e[1]) if t in SEAT else o["heading"]; k = R.shape(o, q, h); c = shapely.get_coordinates(shapely.segmentize(k, .15)); d = float(S.walk(c).min())
                if d < .06 or R.foot.gap(k, 1.)[0] < R.need(o, k) or float(S.road(c).min()) < .3 or float(S.bld(c).min()) < .12 or float(S.bed(c).min()) < (.05 if t in SEAT else -9) or S.trunk(*q) < .75 or R.walled(k) or R.step.gap(k, .06)[0] < .05 or F.up(*q) > .3 or any(.3 < v - S.height(*q) < 2.4 for v in F.at(*q)): continue
                if any(body[i][0] is not o and not body[i][0].get("_gone") and shapely.intersects(R.shape(body[i][0]), shapely.buffer(k, .06)) for i in tree.query(shapely.buffer(k, 3.))): continue
                cost = r + .6 * abs(d - .1)                                                    # right behind the edge
                if best is None or cost < best[0]: best = (cost, q, h)
        say = f"  {t} ({o['x']}, {o['y']}) {o['source']}: {w[0]:.1f} m of paving, {w[1]:.1f} and {w[2]:.1f} m free"
        if best is None: print(say, "- no place beside it"); continue
        if t in SEAT: o["_turn"] = best[2] - o["heading"]
        shift(o, best[1]); n += 1; print(say, "->", np.round(best[1], 2), round(best[2]) if t in SEAT else "")
    print(n, "things stepped off a walk"); return n


def carry(things):
    """How the finished list moves a thing: with the cup on a bench, the banner on a lamp and the soil round its foot."""
    def shift(o, q):
        p = np.array([o["x"], o["y"]]); a = np.radians(o.pop("_turn", 0.)); c, s = np.cos(a), np.sin(a)
        for e in [e for e in things if e is not o and np.hypot(e["x"] - p[0], e["y"] - p[1]) < (.9 if e.get("up", 0) > .2 else .12) and (e.get("up", 0) > .2 or e["type"] in ("banner", "footing"))]:
            v = np.array([e["x"], e["y"]]) - p; v = np.array([v[0] * c + v[1] * s, v[1] * c - v[0] * s]); e["x"], e["y"] = round(float(q[0] + v[0]), 2), round(float(q[1] + v[1]), 2); e["heading"] = round(float(e["heading"] + np.degrees(a)) % 360, 1)
        o["x"], o["y"], o["heading"] = round(float(q[0]), 2), round(float(q[1]), 2), round(float(o["heading"] + np.degrees(a)) % 360, 1)
    return shift


if __name__ == "__main__":
    from campus import Campus
    from pack_places import Floors
    from room import Room
    f = os.path.join(ROOT, "data", "geo", "props.json"); S = Campus(); P = json.load(open(f, encoding="utf8")); beside(S, Room(S), Floors(S), P, carry(P))
    with open(os.path.join(ROOT, ".cache", "props", "props_dry.json") if "--dry" in sys.argv else f, "w", encoding="utf8") as d: d.write("[\n" + ",\n".join(json.dumps(o, ensure_ascii=False) for o in P) + "\n]\n")
