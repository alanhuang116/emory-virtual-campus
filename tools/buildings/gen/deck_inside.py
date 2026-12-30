"""Places for cars on the covered storeys of the parking decks, along the outer walls, where one sees them through the openings.

    python tools/buildings/gen/deck_inside.py [slug ...]        after generate.py; writes deck_inside.json: {slug: [[east, north, height of the floor, direction of the nose], ...]}

Every storey repeats the top deck, so the places are those of meta.cars that stand with their nose to an outer wall, moved down storey by storey. The collision mesh of the finished model decides: a place counts where a floor lies at that
height under the whole car, nothing stands in the way, no entrance is near, and the ground outside is lower than the sill. The order of the list is an even spread: any first part of it is spread over the whole house."""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
from kit.mesh import ROOT
import foot, table
LONG, WIDE = 4.5, 1.8  # metres: the room of a car


def drop(A, x, y, top, low):
    """Height of the highest triangle between low and top under each point (NaN: none)."""
    out = np.full(len(x), np.nan); a, b, c = A[:, 0], A[:, 1], A[:, 2]; d = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1]); ok = np.abs(d) > 1e-5; a, b, c, d = a[ok], b[ok], c[ok], d[ok]
    for i in range(len(x)):
        u = ((b[:, 1] - c[:, 1]) * (x[i] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (y[i] - c[:, 1])) / d; v = ((c[:, 1] - a[:, 1]) * (x[i] - c[:, 0]) + (a[:, 0] - c[:, 0]) * (y[i] - c[:, 1])) / d; m = (u > -1e-4) & (v > -1e-4) & (u + v < 1 + 1e-4); z = u[m] * a[m, 2] + v[m] * b[m, 2] + (1 - u[m] - v[m]) * c[m, 2]; z = z[(z < top) & (z > low)]
        if len(z): out[i] = z.max()
    return out


def walls(A, p, q, z0, z1):
    """Does an upright triangle cross the way p > q between two heights?"""
    n = np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0]); l = np.linalg.norm(n, axis=1); up = (np.abs(n[:, 2]) < .5 * np.maximum(l, 1e-9)) & (l > 1e-6) & (A[..., 2].max(1) > z0) & (A[..., 2].min(1) < z1); T = A[up][..., :2]
    if not len(T): return False
    d = q - p; side = (T[..., 0] - p[0]) * d[1] - (T[..., 1] - p[1]) * d[0]; cut = (side.min(1) < 0) & (side.max(1) > 0)
    for t, s in zip(T[cut], side[cut]):
        i, j = int(s.argmin()), int(s.argmax()); w = t[i] + (t[j] - t[i]) * (s[i] / (s[i] - s[j])); k = float((w - p) @ d / (d @ d))
        if -.02 < k < 1.02: return True
    return False


def touches(T, x, y, z, h, less=.1):
    """Does a car on this place (4.7 x 1.8 m, less so much on every side, from .3 to 1.45 m above the floor) meet one of the drawn triangles T (n, 3, 3)?  Faces of the box, of the triangle, and the nine crossings of their edges."""
    lo, hi = T.min(1), T.max(1); T = T[(lo[:, 0] < x + 2.6) & (hi[:, 0] > x - 2.6) & (lo[:, 1] < y + 2.6) & (hi[:, 1] > y - 2.6) & (lo[:, 2] < z + 1.45) & (hi[:, 2] > z + .3)]; f = np.array([np.sin(np.radians(h)), np.cos(np.radians(h))]); d = T - (x, y, z + .875)
    T = np.stack([d[..., :2] @ f, d[..., :2] @ np.array([f[1], -f[0]]), d[..., 2]], -1); H = np.array([2.35 - less, .9 - less, .575]); e = np.roll(T, -1, 1) - T; n = np.cross(e[:, 0], e[:, 1]); ok = ((T.min(1) < H) & (T.max(1) > -H)).all(1) & (np.abs((n * T[:, 0]).sum(1)) <= np.abs(n) @ H)
    for i in range(3):
        for ax in np.eye(3): a = np.cross(e[:, i], ax); p = np.einsum("nk,njk->nj", a, T); r = np.abs(a) @ H; ok &= (p.min(1) <= r) & (p.max(1) >= -r)
    return bool(ok.any())


def places(slug, number, entry):
    q = np.load(os.path.join(ROOT, ".cache", "buildings", slug + ".npz"), allow_pickle=False); m = json.loads(str(q["meta"])); P = q["col_pos"].astype(float); A = np.c_[P[:, 0], -P[:, 2], P[:, 1]][q["col_idx"]]; V = q["pos0"].astype(float); V = np.c_[V[:, 0], -V[:, 2], V[:, 1]][q["idx0"]]; W = foot.world(); s = table.spec(number); H = {float(p.get("storey", 0)) for p in (entry.get("table") or {}).get("plates") or []} - {0.0} or {float(s["floor"][-1] or 3.1)}; gates = (entry.get("pin") or {}).get("gates") or []; rings = [np.array(r, float) for r in (entry.get("pin") or {}).get("decks") or []]; out = []
    for x, y, z, h in m["cars"]:
        f = np.array([np.sin(np.radians(h)), np.cos(np.radians(h))]); r = np.array([f[1], -f[0]]); c = np.array([x, y]); nose = c + f * (LONG / 2); near = False
        for R in rings:  # the wall it stands at
            for a, b in zip(R, np.roll(R, -1, 0)):
                d = b - a; L = float(np.hypot(*d)); t = float((nose - a) @ d / (L * L)); o = abs(float((nose - a) @ np.array([d[1], -d[0]]) / L)); near |= 0 < t < 1 and o < 1.6 and abs(float(f @ d / L)) < .5
        if not near: continue
        g = np.array([[u, v] for u in (-.5, 0, .5) for v in (-.5, 0, .5)]); X = c + g[:, :1] * f * LONG + g[:, 1:] * r * WIDE; out_ = nose + f * 2.2; ground = float(W.ground(np.array([out_[0]]), np.array([out_[1]]))[0])
        for st in H:
            for k in range(1, 9):
                zk = z - k * st
                if ground > zk + .9 or any(abs(e[2] - zk) < 2.4 and np.hypot(e[0] - x, e[1] - y) < e[4] / 2 + 11 and abs(float((c - e[:2]) @ np.array([np.cos(np.radians(e[3])), -np.sin(np.radians(e[3]))]))) < e[4] / 2 + 1.6 for e in gates): continue
                F = drop(A, X[:, 0], X[:, 1], zk + 1.9, zk - .9)
                if np.isnan(F).any() or abs(F[4] - zk) > .12 or np.ptp(F) > .75: continue  # floors slope by up to a tenth
                if any(walls(A, X[4], X[i], zk + .35, zk + 1.5) for i in (0, 2, 6, 8)): continue
                out.append([round(float(x), 2), round(float(y), 2), round(float(F[4]), 2), round(float(h), 1)])
    bad = [[round(c[0], 1), round(c[1], 1)] for c in m["cars"] if touches(V, *c[:4])]; out = [c for c in out if not touches(V, *c)]
    if bad: print("  on the open top of %s something stands in places of meta.cars; put them under `taken` in deck_tops.json: %s" % (slug, bad))
    uniq = list({(round(a[0]), round(a[1]), round(a[2] * 2)): a for a in out}.values()); n = len(uniq); return [uniq[i] for i in np.argsort((np.arange(n) * .6180339887) % 1.0)]


if __name__ == "__main__":
    D = json.load(open(os.path.join(HERE, "deck_tops.json"), encoding="utf8")); path = os.path.join(HERE, "deck_inside.json"); out = json.load(open(path, encoding="utf8")) if os.path.exists(path) else {}; B = os.path.join(ROOT, ".cache", "buildings"); by = {}
    for f in sorted(os.listdir(B)):
        if f.startswith("g-") and f.endswith(".npz"):
            i = next((k for k in D if f[:-4].endswith(k.split("/")[-1].replace("#", "-"))), None)
            if i: by[f[:-4]] = i
    for slug, i in by.items():
        if len(sys.argv) > 1 and slug not in sys.argv[1:]: continue
        out[slug] = places(slug, i, D[i]); print("%-46s %4d places behind the walls" % (slug, len(out[slug])), flush=True)
    with open(path, "w", encoding="utf8", newline="\n") as f: f.write("{\n" + ",\n".join('"%s": %s' % (k, json.dumps(v)) for k, v in sorted(out.items())) + "\n}\n")
