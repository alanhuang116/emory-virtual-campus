"""Sills and plates over places where the ground of the game comes up through the floor of a generated house, found with tools/buildings/islands.py. The ground reaches about 0.45 m into an open storey; where it lies higher than the floor
there, the model gets a rise in the same material, drawn and walkable. generate.py lays them into the file it has just written; for a file that exists: python tools/buildings/gen/covers.py [slug ...] [--dir DIR]

Triangles are kept broader than 0.9 m near a wall: the packer takes smaller ones for mouldings and lights them with the wall (parentWalls in pack/convert.mjs). Paint on the old floor rises with it.

Each entry: material, line a -> b along the wall in scene metres (x, z), then sheets (S, D, H): heights H[row of D][column of S] at S metres along the line and D metres to its right (into the house when the house lies on the right);
None is the floor that is there already. Heights: the finished ground of December 2026 plus 1.2 cm, so look again with islands.py after a new ground or a new export."""
import json, os, sys
import numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../.."))
UNDER = .004                                               # a rise ends this far below the old floor, so that the two never lie in one plane
Y = 10.43                                                  # platform before the lowest flight at Michael Street: two risers above the old floor
COVERS = {
    # entrance of the Gambrell deck: threshold across the lanes, higher on the right, where the bank rises
    "g-gambrell-parking-deck-41169864": [("concrete_lit", (496.56, 56.42), (501.58, 56.25), [((0, 2.5, 5.02), (-.75, .30, 1.95), [[9.915, 9.921, 9.935], [9.950, 9.955, 10.085], [None] * 3])], [[(5.02, -.75), (2.5, -.75), 9.935, 9.921, 9.85], [(2.5, -.75), (0, -.75), 9.921, 9.915, 9.85]])],
    # main door of the house 210683374: its granite landing rises from the door to the front edge
    "g-210683374": [("step_stone", (57.18, -944.07), (60.31, -946.88), [((0, 4.206), (.5, 1.6, 2.01), [[28.336] * 2, [28.400] * 2, [28.400] * 2])],
                     [[(0, 2.01), (4.206, 2.01), 28.400, 28.400, 28.30], [(0, 1.6), (0, 2.01), 28.400, 28.400, 28.30], [(0, .5), (0, 1.6), 28.336, 28.400, 28.30], [(4.206, 1.6), (4.206, .5), 28.400, 28.336, 28.30], [(4.206, 2.01), (4.206, 1.6), 28.400, 28.400, 28.30]])],
    # stair of the Michael Street deck: the slab before it leads up to a platform at the foot of the lowest flight, the platform goes on as a plinth in front of the flight
    "g-michael-street-parking-deck-236930964": [("step_concrete", (42.69, -602.90), (43.92, -607.07),
        [((.316, 2.4, 4.676), (-1.47, -.1), [[10.100, 10.100, 10.225], [10.130, 10.160, Y]]), ((.0, 3.05), (-.1, .47), [[Y] * 2] * 2), ((3.05, 5.0), (-.1, 3.0), [[Y] * 2] * 2)],
        [[(4.676, -1.47), (2.4, -1.47), 10.225, 10.100, 9.8], [(2.4, -1.47), (.316, -1.47), 10.100, 10.100, 9.8], [(.316, -1.47), (.316, -.1), 10.100, 10.130, 9.8], [(4.676, -.1), (4.676, -1.47), Y, 10.225, 9.8],
         [(4.676, -.1), (3.05, -.1), Y, Y, 10.0], [(3.05, -.1), (0, -.1), Y, Y, 10.0], [(5.0, -.1), (4.676, -.1), Y, Y, 10.0], [(0, .47), (3.05, .47), Y, Y, 10.0], [(3.05, .47), (3.05, 3.0), Y, Y, 10.0], [(0, -.1), (0, .47), Y, Y, 10.0]])],
    # east entrances of the Lowergate deck: a sill in the northern one, where the bank beside the drive rises, and a low threshold in the southern one
    "g-lowergate-east-parking-deck-41169856": [("concrete_lit", (515.30, -13.0), (514.50, -31.0),
        [((12.86, 14.9, 16.8, 18.1, 19.85), (-.75, .28, 1.95), [[13.687, 13.667, 13.726, 13.674, 13.702], [13.728, 13.798, 13.975, 14.078, 13.949], [None] * 5]), ((-2.55, -1.4, 0, 2.04), (-.95, .02, 1.0), [[None] * 4, [13.604, 13.645, 13.656, 13.636], [None] * 4])],
        [[(19.85, -.75), (18.1, -.75), 13.702, 13.674, 13.5], [(18.1, -.75), (16.8, -.75), 13.674, 13.726, 13.5], [(16.8, -.75), (14.9, -.75), 13.726, 13.667, 13.5], [(14.9, -.75), (12.86, -.75), 13.667, 13.687, 13.5],
         [(12.86, -.75), (12.86, .28), 13.687, 13.728, 13.5], [(12.86, .28), (12.86, 1.95), 13.728, 13.396, 13.39], [(19.85, 1.95), (19.85, .28), 13.396, 13.949, 13.39], [(19.85, .28), (19.85, -.75), 13.949, 13.702, 13.5],
         [(2.04, 1.0), (2.04, .02), 13.514, 13.636, 13.5], [(2.04, .02), (2.04, -.95), 13.636, 13.586, 13.5]])],
    # entrance of the Peavine deck on its east side: low threshold
    "g-peavine-parking-deck-40859914": [("concrete_lit", (-310.27, -215.0), (-310.13, -222.92), [((.95, 3.6, 6.6, 7.91), (-.95, .30, 1.3), [[None] * 4, [-11.621, -11.636, -11.607, -11.563], [None] * 4])],
        [[(.95, -.95), (.95, .30), -11.71, -11.621, -11.75], [(7.91, .30), (7.91, -.95), -11.563, -11.66, -11.75]])],
    # entrance of the Fishburne deck: low threshold
    "g-fishburne-parking-deck-41556695": [("concrete_lit", (121.96, 169.60), (123.89, 177.70), [((0, 1.8, 3.7, 5.6, 7.8, 9.5), (-1.0, .10, 1.5), [[None] * 6, [.811, .835, .835, .804, .804, .819], [None] * 6])],
        [[(0, -1.0), (0, .10), .656, .811, .6], [(9.5, .10), (9.5, -1.0), .819, .656, .6]])],
}


def lay(slug, folder):
    """Adds the plates of a house to its file. False when it has none or has them already."""
    f = os.path.join(folder, slug + ".npz")
    if slug not in COVERS or not os.path.exists(f): return False
    with np.load(f, allow_pickle=False) as z: A = {k: z[k] for k in z.files}
    meta = json.loads(str(A["meta"])); ids = {m["name"]: m["id"] for m in json.load(open(os.path.join(ROOT, "tools", "buildings", "materials.json"), encoding="utf8"))}
    if meta.get("covers"): return False
    walk = []
    for l in (0, 1):
        P, E, U, I = A[f"pos{l}"].astype(float), A[f"em{l}"], A[f"uv{l}"].astype(float), A[f"idx{l}"].astype(int); T = P[I]; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); up = n[:, 1] > .6 * np.linalg.norm(n, axis=1) + 1e-12; new = [[], [], [], [], []]; count = len(P)
        for name, a, b, sheets, sides in COVERS[slug]:
            a = np.array(a, float); d = np.subtract(b, a); d /= np.hypot(*d); inward = np.array([d[1], -d[0]]); at = lambda s, t: a + s * d + t * inward; F = np.flatnonzero(up & (E[I[:, 0], 0] == ids[name])) if (up & (E[I[:, 0], 0] == ids[name])).any() else np.flatnonzero(up)

            def floor(q, y, any_=False, one=None):
                """Height, uv and look of the old floor at a point, and the face they come from: the face of the same material that holds the point or is nearest to it, or the face `one`."""
                G = np.flatnonzero(up) if any_ else F if one is None else np.array([one]); t = T[G][:, :, [0, 2]]; v0, v1, v2 = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0], q - t[:, 0]; D = v0[:, 0] * v1[:, 1] - v0[:, 1] * v1[:, 0]; D = np.where(abs(D) < 1e-9, 1e-9, D)
                w1, w2 = (v2[:, 0] * v1[:, 1] - v2[:, 1] * v1[:, 0]) / D, (v0[:, 0] * v2[:, 1] - v0[:, 1] * v2[:, 0]) / D; W = np.stack([1 - w1 - w2, w1, w2], 1); h = (W * T[G][:, :, 1]).sum(1); out = np.maximum(0, -W.min(1)) * np.sqrt(abs(D)); k = int(np.argmin(out * 20 + np.where(abs(h - y) < .45, abs(h - y), 99)))
                return h[k], W[k] @ U[I[G[k]]], np.r_[E[I[G[k], 0], :3], np.clip(np.clip(W[k], 0, 1) @ E[I[G[k]], 3].astype(float) / np.clip(W[k], 0, 1).sum(), 0, 255)], G[k]

            def face(Q, uv, em):
                nonlocal count; Q = np.array(Q, float); N = np.cross(Q[2] - Q[0], Q[3] - Q[1]); N = N / np.linalg.norm(N); new[0].append(Q); new[1].append(np.repeat(N[None], 4, 0)); new[2].append(np.array(uv, float)); new[3].append(np.round(em).astype(np.uint8)); new[4].append(np.array([[0, 1, 2], [0, 2, 3]]) + count); count += 4
                if l == 0: walk.append(Q)

            for S, D, H in sheets:
                y0 = np.nanmean([v for r in H for v in r if v is not None]); V = [[None] * len(S) for _ in D]; one = floor(at((S[0] + S[-1]) / 2, D[1]), y0)[3]      # one face gives the texture of the whole sheet
                for i, t in enumerate(D):
                    for j, s in enumerate(S): q = at(s, t); _, uv, em, _ = floor(q, y0, one=one); h = floor(q, y0, True)[0] - UNDER if H[i][j] is None else H[i][j]; V[i][j] = ((q[0], h, q[1]), uv, em)
                for i in range(len(D) - 1):
                    for j in range(len(S) - 1): C = [V[i][j], V[i][j + 1], V[i + 1][j + 1], V[i + 1][j]]; C = C if np.cross(np.subtract(C[1][0], C[0][0]), np.subtract(C[3][0], C[0][0]))[1] > 0 else C[::-1]; face([c[0] for c in C], [c[1] for c in C], [c[2] for c in C])
            for (s0, t0), (s1, t1), h0, h1, low in sides:
                p, q = at(s0, t0), at(s1, t1); em = np.array([floor(p, h0)[2], floor(q, h1)[2]]); w = float(np.hypot(*(q - p))); k = s0 + t0; face([(q[0], low, q[1]), (p[0], low, p[1]), (p[0], h0, p[1]), (q[0], h1, q[1])], [(k + w, low % 8), (k, low % 8), (k, low % 8 + h0 - low), (k + w, low % 8 + h1 - low)], em[[1, 0, 0, 1]])
        t = np.concatenate(new[0]).reshape(-1, 4, 3)[:, [[0, 1, 2], [0, 2, 3]]].reshape(-1, 3, 3); q = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); t = t[abs(q[:, 1]) > .5 * np.linalg.norm(q, axis=1)]; D = np.where(np.isin(E[:, 0], [ids[k] for k in ("paint_white", "marking_white") if k in ids]))[0]
        for i in D:
            v0, v1, v2 = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0], P[i] - t[:, 0]; d = v0[:, 0] * v1[:, 2] - v0[:, 2] * v1[:, 0]; a, c = (v2[:, 0] * v1[:, 2] - v2[:, 2] * v1[:, 0]) / d, (v0[:, 0] * v2[:, 2] - v0[:, 2] * v2[:, 0]) / d; k = np.flatnonzero((a > -1e-6) & (c > -1e-6) & (a + c < 1 + 1e-6))
            if len(k) and abs((h := (t[k, 0, 1] + a[k] * v0[k, 1] + c[k] * v1[k, 1]).max() + .012) - P[i, 1]) < .6: A[f"pos{l}"][i, 1] = max(h, P[i, 1])
        for k, v in (("pos", 0), ("nrm", 1), ("uv", 2)): A[f"{k}{l}"] = np.concatenate([A[f"{k}{l}"], np.concatenate(new[v]).astype(np.float32)])
        A[f"em{l}"] = np.concatenate([E, np.concatenate(new[3])]); A[f"idx{l}"] = np.concatenate([A[f"idx{l}"], np.concatenate(new[4]).astype(np.uint32)]); meta["tris"][l], meta["verts"][l] = len(A[f"idx{l}"]), len(A[f"pos{l}"])
    n = len(A["col_pos"]); A["col_pos"] = np.concatenate([A["col_pos"], np.concatenate(walk).astype(np.float32)]); A["col_idx"] = np.concatenate([A["col_idx"], (np.concatenate([np.array([[0, 1, 2], [0, 2, 3]]) + 4 * i for i in range(len(walk))]) + n).astype(np.uint32)])
    meta["covers"] = len(walk); A["meta"] = np.array(json.dumps(meta, ensure_ascii=False)); tmp = f"{f}.{os.getpid()}.tmp.npz"; np.savez_compressed(tmp, **A); os.replace(tmp, f); return True


if __name__ == "__main__":
    a = sys.argv[1:]; folder = a[a.index("--dir") + 1] if "--dir" in a else os.path.join(ROOT, ".cache", "buildings")
    for s in [q for q in a if q[:2] != "--" and q != folder] or COVERS: print(s, "laid" if lay(s, folder) else "nothing to do")
