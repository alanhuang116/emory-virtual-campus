"""Night light on the ground: every lamp in public/assets/props/lamps.json, with buildings casting shadows, on a 1 m grid over the core box.
For every square metre it says how much light arrives there, which way it comes and how high the lamps hang: src/render/globals.ts then takes them for one lamp, so that walls, people and
trees have a lit side as well. Writes world/lamps.bin.gz (Uint8: sqrt of irradiance / SCALE on 1 m; the way, east and south, and the height / HIGH on 2 m) and records it in world.json.
Lit windows give their share too: first `node tools/geo/windows.mjs`, which finds them in the packed buildings, then this.
Re-run after lamps or buildings change."""
import gzip, json, math, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from numba import njit
from build_terrain import CORE, BASE, ROOT, GEO, OUT
from common import flat
N, SCALE, HIGH = 1440, 2.0, 16.0
# power, reach in metres, share of the light that goes upwards. The same numbers stand in src/render/lamps.ts, whose lamps near the visitor take the place of what is baked here.
KINDS = {"walk": (15.0, 22.0, .45), "road": (60.0, 40.0, .06), "sconce": (6.0, 13.0, .7), "bollard": (2.0, 7.0, 0.), "deck": (34.0, 36.0, .04), "stadium": (0., 1., 0.)}


@njit(cache=True)
def undo(z, n, out):
    """Differences back to heights, as src/play/drone/roofs.ts does it."""
    for i in range(n):
        d = z[i]; d = -((d + 1) >> 1) if d & 1 else d >> 1; out[i] = d + (out[i - 1] if i & 15 else out[i - 16] if (i & 255) > 15 else -200)


def covered(solid):
    """Ways that lead through under a house: light goes in below, and the storeys above stop it. What stands there and from where to where something hangs above it: public/assets/buildings/tops.bin.gz (tools/buildings/pack/tops.mjs).
    Changes `solid` there and returns the underside and the top of what hangs, 2e3 and -2e3 where nothing does, and the top of everything on 1 m. Decks that people walk on are thinner; they stay open, for what counts there is the light on them, which is worked out from the ground below."""
    b = gzip.decompress(open(os.path.join(ROOT, "public", "assets", "buildings", "tops.bin.gz"), "rb").read()); tx, tz = np.frombuffer(b, "<u4", 2); x0, z0 = np.frombuffer(b, "<f4", 2, 8); n = int(np.frombuffer(b, "<u4", 1, 20)[0]) * 256; table = np.frombuffer(b, "<u2", int(tx * tz), 24); at = 24 + table.nbytes; L = []
    for l in range(3): o = at + l * n * 2; a = np.zeros(n, np.int32); undo(np.frombuffer(b, np.uint8, n, o).astype(np.int32) | np.frombuffer(b, np.uint8, n, o + n).astype(np.int32) << 8, n, a); L.append(a.reshape(-1, 16, 16))
    U, O = np.full(solid.shape, 2e3), np.full(solid.shape, -2e3); many = 0; T = np.full((N, N), -99.)
    for t in np.flatnonzero(table):
        i = table[t] - 1; c, r = int(x0) + (t % tx) * 16 + 620, int(z0) + (t // tx) * 16 + 960; a, k = max(0, -r), max(0, -c)
        if a < 16 and k < 16 and r < N and c < N: q = np.maximum(L[0][i], L[2][i])[a:N - r, k:N - c] / 2; T[r + a:r + a + q.shape[0], c + k:c + k + q.shape[1]] = np.where(q > -99.5, q, -99.)
        for a, k in zip(*np.nonzero((L[2][i] != -200) & (L[2][i] - L[1][i] > 4))):
            y, x = (r + a) * 2, (c + k) * 2
            if 0 <= y < 2 * N and 0 <= x < 2 * N:
                solid[y:y + 2, x:x + 2] = L[0][i, a, k] / 2 if L[0][i, a, k] != -200 else -99.; U[y:y + 2, x:x + 2] = L[1][i, a, k] / 2; O[y:y + 2, x:x + 2] = L[2][i, a, k] / 2; many += 1
    return U, O, many, T


PAGE = 6   # metres round a deck that its page of the map holds as well


def deck_tops(lamps, T, ground):
    """The open tops of parking decks round their lamps: a floor without steps, from the foot of the masts as far as they reach. Returns those square metres and the height of the floor, both also under parapets and whatever else stands on the deck."""
    raw = T; T = np.minimum(T, cv2.morphologyEx(T.astype(np.float32), cv2.MORPH_OPEN, np.ones((5, 5)))); flag = np.zeros((N, N), bool); stack = []; near = np.zeros((N, N), bool)   # T: without masts and parapets
    for x, y, z in lamps:
        c, r = int(x + 620), int(z + 960); a, b = np.ogrid[:N, :N]; near |= (b - 619.5 - x) ** 2 + (a - 959.5 - z) ** 2 < 36 ** 2
        if not (6 < r < N - 6 and 6 < c < N - 6): continue
        w = T[r - 4:r + 5, c - 4:c + 5]; k = (w < y - 3) & (w > y - 14.5)
        if k.any(): h = np.median(w[k]); stack += [(r - 4 + i, c - 4 + j) for i, j in np.argwhere(k & (abs(w - h) < .8))]
    for p in stack: flag[p] = True
    while stack:
        r, c = stack.pop()
        for a, b in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
            if 0 <= a < N and 0 <= b < N and not flag[a, b] and near[a, b] and abs(T[a, b] - T[r, c]) < .6 and T[a, b] - ground[a, b] > 1.2: flag[a, b] = True; stack.append((a, b))
    floor = np.where(flag, T, -1e5).astype(np.float32); own = flag.copy()
    for _ in range(3): m = cv2.dilate(floor, np.ones((3, 3))); more = ~flag & (m > -1e4) & (raw > m - .3); floor[more] = m[more]; flag |= more
    return own, flag, floor.astype(np.float64) - .35   # that map tells heights in steps of half a metre, always too high


def spread(a, on, over, steps):
    """What lies beside the known squares gets their mean, `steps` metres far, where `over` allows it."""
    on = on.copy(); k = np.ones((3, 3), np.float32)
    for _ in range(steps):
        w = on.astype(np.float32); n = cv2.filter2D(w, -1, k, borderType=cv2.BORDER_CONSTANT); f = cv2.filter2D(a * w[..., None], -1, k, borderType=cv2.BORDER_CONSTANT) / np.maximum(n, 1)[..., None]; fill = over & ~on & (n > 0); a[fill] = f[fill]; on |= fill
    return on


def pages(lamps, deck, L, U, O, T, ground):
    """The light on the open tops of the parking decks: one page for each, to stand below the map of the ground, with the height of the floor in the place of that of the lamps. Returns the vectors, the heights 0 … 1 and what the shader has to know: middle and half size of the page in the world, the way from there to its place in the map, height at 0 and at 1."""
    own, f1, floor = deck_tops([a[:3] for a in lamps if a[3] == "deck"], T, ground); V, H = np.zeros((N, N, 3)), np.zeros((N, N, 2)); none = np.full((2 * N, 2 * N), 2e3)
    bake(L[deck], np.where(f1, floor, T).repeat(2, 0).repeat(2, 1), none, -none, np.where(own, floor, -1e5), V, H); A = np.dstack([V, H, np.where(f1, floor, 0)]).astype(np.float32); every = np.ones((N, N), bool)
    count, _, stat, _ = cv2.connectedComponentsWithStats(f1.astype(np.uint8), connectivity=8); own &= f1; known = spread(A[..., :5], own, every, PAGE); floors = A[..., 4:].copy(); spread(floors, f1, every, PAGE); low = cv2.erode(np.where(known, floors[..., 1], 1e3).astype(np.float32), np.ones((3, 3)))
    boxes = []
    for i in range(1, count):
        c0, r0, w, h, size = (int(v) for v in stat[i])
        if size < 150: continue
        q = [max(0, c0 - PAGE) // 2 * 2, max(0, r0 - PAGE) // 2 * 2, min(N, c0 + w + PAGE + 1) // 2 * 2, min(N, r0 + h + PAGE + 1) // 2 * 2]
        while True:   # decks side by side share a page, for a place may lie on one page only
            touch = [b for b in boxes if b[0] <= q[2] and q[0] <= b[2] and b[1] <= q[3] and q[1] <= b[3]]
            if not touch: break
            for b in touch: boxes.remove(b); q = [min(q[0], b[0]), min(q[1], b[1]), max(q[2], b[2]), max(q[3], b[3])]
        boxes.append(q)
    sheets, x, y, row = [], 0, 0, 0
    for c0, r0, c1, r1 in sorted(boxes, key=lambda b: b[1] - b[3]):
        w, h = c1 - c0, r1 - r0
        if x + w > N: x, y, row = 0, y + row, 0
        sheets.append((x, y, c0, r0, w, h)); x += w; row = max(row, h)
    if len(sheets) > 8: raise SystemExit(f"{len(sheets)} pages for parking decks, but the shaders know 8 (uEmDeckBox in src/render/globals.ts)")
    P = y + row; out, high, decks = np.zeros((P, N, 5), np.float32), np.ones((P, N), np.float32), []
    for x, y, c0, r0, w, h in sheets:
        part = np.s_[r0:r0 + h, c0:c0 + w]; mine = cv2.dilate(f1[part].astype(np.uint8), np.ones((2 * PAGE - 3,) * 2)) > 0; z = np.where(mine & known[part], low[part], 1e3); base = float(np.floor(z.min())) - 1; span = 32.
        out[y:y + h, x:x + w] = np.where(mine[..., None], A[part][..., :5], 0); high[y:y + h, x:x + w] = np.clip((z - base) / span, 0, 1); decks.append([float(v) for v in (c0 + w / 2 - 620, r0 + h / 2 - 960, w / 2 - 1, h / 2 - 1, x - c0, y - r0 + N, base, span)]); print("  deck at", decks[-1][:2], "size", w, "x", h, "floor from", round(float(z.min()), 1), "to", round(float(z[z < 900].max()), 1), "light", round(float(out[y:y + h, x:x + w, 1].mean()), 2), "most", round(float(out[y:y + h, x:x + w, 1].max()), 2))
    print("lamps on parking decks:", int(deck.sum()), "on", int(own.sum()), "square metres,", P, "more lines"); return out, high, decks


@njit(fastmath=True, cache=True)
def bake(L, solid, under, over, ground, V, H):
    """V: vector towards the light, as long as the light is strong on a surface that faces it. H: height of the lamps over the ground, by how much they give."""
    for i in range(len(L)):
        lx, ly, lz, P, R, U = L[i]; r0 = max(0, int(lz - R + 960)); r1 = min(N, int(lz + R + 961)); c0 = max(0, int(lx - R + 620)); c1 = min(N, int(lx + R + 621))
        for r in range(r0, r1):
            for c in range(c0, c1):
                x = c - 619.5; z = r - 959.5; dx = lx - x; dz = lz - z; g = ground[r, c]; dy = max(ly - g, .4); q = dx * dx + dz * dz + dy * dy; w = q / (R * R)
                if w >= 1: continue
                seen = 0
                for k in range(4):   # four places in the square metre
                    sx = x + (.25 if k & 1 else -.25); sz = z + (.25 if k & 2 else -.25); ax = lx - sx; az = lz - sz; far = math.sqrt(ax * ax + az * az); n = int(far / .5); hit = False
                    for j in range(1, n - 1):   # the last metre is the lamp itself and the wall it hangs on
                        t = j / n; a = int((sz + az * t + 960) * 2); b = int((sx + ax * t + 620) * 2)
                        if 0 <= a < 2 * N and 0 <= b < 2 * N and (solid[a, b] > g + .3 + (dy - .3) * t or under[a, b] < g + .3 + (dy - .3) * t < over[a, b]): hit = True; break
                    if not hit: seen += 1
                if seen == 0: continue
                e = P * (1 - w * w) ** 2 / (q + .06) * seen / 4; d = math.sqrt(q); V[r, c, 0] += e * dx / d; V[r, c, 1] += e * dy / d; V[r, c, 2] += e * dz / d; H[r, c, 0] += e * dy; H[r, c, 1] += e


# How much a square metre of lit glass gives, in the measure of the lamps: a room has about a third of the light of a lamp post for every square metre of its window. On the screen a lit window is white long before that.
GLASS, NEAR = .8, 17.


@njit(fastmath=True, cache=True)
def windows(W, solid, under, over, ground, V, H):
    """The same for panes: they shine to one side only, most straight ahead."""
    n = 0
    for i in range(len(W)):
        lx, ly, lz, nx, nz, P = W[i]; a = int((lz + nz * 1.2 + 960) * 2); b = int((lx + nx * 1.2 + 620) * 2)
        if not (0 <= a < 2 * N and 0 <= b < 2 * N): continue
        foot = ground[a // 2, b // 2]
        if ly - foot > 11 or ly < foot - .5 or solid[a, b] > ly: continue
        n += 1; r0 = max(0, int(lz - NEAR + 960)); r1 = min(N, int(lz + NEAR + 961)); c0 = max(0, int(lx - NEAR + 620)); c1 = min(N, int(lx + NEAR + 621))
        for r in range(r0, r1):
            for c in range(c0, c1):
                x = c - 619.5; z = r - 959.5; dx = lx - x; dz = lz - z; out = -(dx * nx + dz * nz)
                if out < .15: continue
                g = ground[r, c]; dy = max(ly - g, .4); q = dx * dx + dz * dz + dy * dy; w = q / (NEAR * NEAR)
                if w >= 1: continue
                d = math.sqrt(q); e = GLASS * P * (1 - w * w) ** 2 * out / d / (q + 1.5)
                if e < 4e-4: continue
                far = math.sqrt(dx * dx + dz * dz); k = int(far / .5); hit = False
                for j in range(1, k - 2):
                    t = j / k; a = int((z + dz * t + 960) * 2); b = int((x + dx * t + 620) * 2)
                    if 0 <= a < 2 * N and 0 <= b < 2 * N and (solid[a, b] > g + .3 + (dy - .3) * t or under[a, b] < g + .3 + (dy - .3) * t < over[a, b]): hit = True; break
                if hit: continue
                V[r, c, 0] += e * dx / d; V[r, c, 1] += e * dy / d; V[r, c, 2] += e * dz / d; H[r, c, 0] += e * dy; H[r, c, 1] += e
    return n


def packed(A):
    """Light on 1 m, the way it comes from and the height of its lamps on 2 m, as bytes."""
    light = np.rint(np.sqrt(np.clip(A[..., 1] / SCALE, 0, 1)) * 255).astype(np.uint8); B = cv2.resize(A, (A.shape[1] // 2, A.shape[0] // 2), interpolation=cv2.INTER_AREA); near = cv2.GaussianBlur(B, (0, 0), 6); dark = np.linalg.norm(B[..., :3], axis=-1) < 3e-3; B[dark] = near[dark]   # where hardly any light arrives, the smoothest numbers are the shortest file
    d = np.linalg.norm(B[..., :3], axis=-1) + 1e-9; way = (np.rint(np.dstack([B[..., 0] / d, B[..., 2] / d]) * 31) * 4 + 128).astype(np.uint8); high = (np.rint(np.clip(B[..., 3] / np.maximum(B[..., 4], 1e-9) / HIGH, 0, 1) * 31) * 8).astype(np.uint8); high[B[..., 4] < 1e-9] = 64; return light, way, high


if __name__ == "__main__":
    t0 = time.time(); lamps = json.load(open(os.path.join(ROOT, "public", "assets", "props", "lamps.json"), encoding="utf8")); kinds = sorted({a[3] for a in lamps}); print("lamps", len(lamps), "kinds", kinds, "unknown", [k for k in kinds if k not in KINDS])
    dem = np.load(os.path.join(GEO, "dem_half.npz"))["z"][:2 * N, :2 * N] - BASE; g = cv2.resize(dem, (N, N), interpolation=cv2.INTER_AREA).astype(np.float64); s = np.load(os.path.join(GEO, "roof_half.npz"))["z"]
    s = np.where(np.isfinite(s) & (s > dem + 2.2), s, -99.).astype(np.float32); s = np.minimum(s, cv2.morphologyEx(s, cv2.MORPH_OPEN, np.ones((5, 5)))); L = np.array([[a[0], a[1], a[2], *KINDS.get(a[3], KINDS["walk"])] for a in lamps], float)
    s = s.astype(np.float64); U, O, many, T = covered(s); print("square metres of ways under houses:", many)
    V, H = np.zeros((N, N, 3)), np.zeros((N, N, 2)); bake(L[L[:, 3] > 0], s, U, O, g, V, H)
    f = os.path.join(ROOT, ".cache", "buildings", "windows.bin"); W = np.fromfile(f, np.float32).reshape(-1, 6).astype(np.float64); own = V[..., 1].copy(); n = windows(W, s, U, O, g, V, H); own = V[..., 1] - own; print("windows", len(W), "that light the ground", n, "; lit by them", round(float((own > .02).mean()), 3), "of the box, most", round(float(own.max()), 2))
    inside = (s.reshape(N, 2, N, 2) > -90).mean((1, 3)) > .5; A = np.dstack([V, H]).astype(np.float32)   # under a roof stands what lies before the wall, or the foot of every wall would be dark
    for _ in range(3):
        w = (~inside).astype(np.float32); k = np.ones((3, 3), np.float32); n = cv2.filter2D(w, -1, k, borderType=cv2.BORDER_CONSTANT); f = cv2.filter2D(A * w[..., None], -1, k, borderType=cv2.BORDER_CONSTANT) / np.maximum(n, 1)[..., None]; fill = inside & (n > 0); A[fill] = f[fill]; inside = inside & ~fill
    E = A[..., 1]; light, way, high = packed(A); deck = np.array([a[3] == "deck" for a in lamps]); at = [CORE[0], -CORE[3], CORE[2], -CORE[1]]; more = dict(size=[N, N], way=[N // 2, N // 2], boxXZ=at)
    if deck.any():
        D, floors, decks = pages(lamps, deck, L, U, O, T, g); a, b, _ = packed(D); P = len(D); c = np.rint(floors.reshape(P // 2, 2, N // 2, 2).min((1, 3)) * 255).astype(np.uint8); light, way, high = np.vstack([light, a]), np.vstack([way, b]), np.vstack([high, c]); more = dict(size=[N, N + P], way=[N // 2, (N + P) // 2], boxXZ=at[:3] + [at[3] + P], rows=N, decks=decks)
    b = gzip.compress(flat(light[..., None]).tobytes() + flat(np.dstack([way, high])).tobytes(), 9, mtime=0); open(os.path.join(OUT, "lamps.bin.gz"), "wb").write(b); p = os.path.join(OUT, "world.json"); j = json.load(open(p))
    j["lamps"] = dict(file="world/lamps.bin.gz", scale=SCALE, high=HIGH, **more); text = json.dumps(j, indent=1); open(p, "w", newline="\n").write(text)
    os.makedirs(os.path.join(ROOT, ".cache", "shots"), exist_ok=True); cv2.imwrite(os.path.join(ROOT, ".cache", "shots", "lamps.jpg"), light); cv2.imwrite(os.path.join(ROOT, ".cache", "shots", "lamps_way.png"), np.dstack([way, high])[..., ::-1])
    print("max", round(float(E.max()), 2), "lit share", round(float((E > .02).mean()), 3), "kB", len(b) // 1000, round(time.time() - t0, 1), "s")
