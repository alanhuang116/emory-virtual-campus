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
KINDS = {"walk": (15.0, 22.0, .45), "road": (60.0, 40.0, .06), "sconce": (6.0, 13.0, .7), "bollard": (2.0, 7.0, 0.), "stadium": (0., 1., 0.)}


@njit(cache=True)
def undo(z, n, out):
    """Differences back to heights, as src/play/drone/roofs.ts does it."""
    for i in range(n):
        d = z[i]; d = -((d + 1) >> 1) if d & 1 else d >> 1; out[i] = d + (out[i - 1] if i & 15 else out[i - 16] if (i & 255) > 15 else -200)


def covered(solid):
    """Ways that lead through under a house: light goes in below, and the storeys above stop it. What stands there and from where to where something hangs above it: public/assets/buildings/tops.bin.gz (tools/buildings/pack/tops.mjs).
    Changes `solid` there and returns the underside and the top of what hangs, 2e3 and -2e3 where nothing does. Decks that people walk on are thinner; they stay open, for what counts there is the light on them, which is worked out from the ground below."""
    b = gzip.decompress(open(os.path.join(ROOT, "public", "assets", "buildings", "tops.bin.gz"), "rb").read()); tx, tz = np.frombuffer(b, "<u4", 2); x0, z0 = np.frombuffer(b, "<f4", 2, 8); n = int(np.frombuffer(b, "<u4", 1, 20)[0]) * 256; table = np.frombuffer(b, "<u2", int(tx * tz), 24); at = 24 + table.nbytes; L = []
    for l in range(3): o = at + l * n * 2; a = np.zeros(n, np.int32); undo(np.frombuffer(b, np.uint8, n, o).astype(np.int32) | np.frombuffer(b, np.uint8, n, o + n).astype(np.int32) << 8, n, a); L.append(a.reshape(-1, 16, 16))
    U, O = np.full(solid.shape, 2e3), np.full(solid.shape, -2e3); many = 0
    for t in np.flatnonzero(table):
        i = table[t] - 1; c, r = int(x0) + (t % tx) * 16 + 620, int(z0) + (t // tx) * 16 + 960
        for a, k in zip(*np.nonzero((L[2][i] != -200) & (L[2][i] - L[1][i] > 4))):
            y, x = (r + a) * 2, (c + k) * 2
            if 0 <= y < 2 * N and 0 <= x < 2 * N:
                solid[y:y + 2, x:x + 2] = L[0][i, a, k] / 2 if L[0][i, a, k] != -200 else -99.; U[y:y + 2, x:x + 2] = L[1][i, a, k] / 2; O[y:y + 2, x:x + 2] = L[2][i, a, k] / 2; many += 1
    return U, O, many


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


if __name__ == "__main__":
    t0 = time.time(); lamps = json.load(open(os.path.join(ROOT, "public", "assets", "props", "lamps.json"), encoding="utf8")); kinds = sorted({a[3] for a in lamps}); print("lamps", len(lamps), "kinds", kinds, "unknown", [k for k in kinds if k not in KINDS])
    dem = np.load(os.path.join(GEO, "dem_half.npz"))["z"][:2 * N, :2 * N] - BASE; g = cv2.resize(dem, (N, N), interpolation=cv2.INTER_AREA).astype(np.float64); s = np.load(os.path.join(GEO, "roof_half.npz"))["z"]
    s = np.where(np.isfinite(s) & (s > dem + 2.2), s, -99.).astype(np.float32); s = np.minimum(s, cv2.morphologyEx(s, cv2.MORPH_OPEN, np.ones((5, 5)))); L = np.array([[a[0], a[1], a[2], *KINDS.get(a[3], KINDS["walk"])] for a in lamps], float)
    s = s.astype(np.float64); U, O, many = covered(s); print("square metres of ways under houses:", many)
    V, H = np.zeros((N, N, 3)), np.zeros((N, N, 2)); bake(L[L[:, 3] > 0], s, U, O, g, V, H)
    f = os.path.join(ROOT, ".cache", "buildings", "windows.bin"); W = np.fromfile(f, np.float32).reshape(-1, 6).astype(np.float64); own = V[..., 1].copy(); n = windows(W, s, U, O, g, V, H); own = V[..., 1] - own; print("windows", len(W), "that light the ground", n, "; lit by them", round(float((own > .02).mean()), 3), "of the box, most", round(float(own.max()), 2))
    inside = (s.reshape(N, 2, N, 2) > -90).mean((1, 3)) > .5; A = np.dstack([V, H]).astype(np.float32)   # under a roof stands what lies before the wall, or the foot of every wall would be dark
    for _ in range(3):
        w = (~inside).astype(np.float32); k = np.ones((3, 3), np.float32); n = cv2.filter2D(w, -1, k, borderType=cv2.BORDER_CONSTANT); f = cv2.filter2D(A * w[..., None], -1, k, borderType=cv2.BORDER_CONSTANT) / np.maximum(n, 1)[..., None]; fill = inside & (n > 0); A[fill] = f[fill]; inside = inside & ~fill
    E = A[..., 1]; light = np.rint(np.sqrt(np.clip(E / SCALE, 0, 1)) * 255).astype(np.uint8); B = cv2.resize(A, (N // 2, N // 2), interpolation=cv2.INTER_AREA); near = cv2.GaussianBlur(B, (0, 0), 6); dark = np.linalg.norm(B[..., :3], axis=-1) < 3e-3; B[dark] = near[dark]   # where hardly any light arrives, the smoothest numbers are the shortest file
    d = np.linalg.norm(B[..., :3], axis=-1) + 1e-9; way = (np.rint(np.dstack([B[..., 0] / d, B[..., 2] / d]) * 31) * 4 + 128).astype(np.uint8); high = (np.rint(np.clip(B[..., 3] / np.maximum(B[..., 4], 1e-9) / HIGH, 0, 1) * 31) * 8).astype(np.uint8); high[B[..., 4] < 1e-9] = 64
    b = gzip.compress(flat(light[..., None]).tobytes() + flat(np.dstack([way, high])).tobytes(), 9, mtime=0); open(os.path.join(OUT, "lamps.bin.gz"), "wb").write(b); p = os.path.join(OUT, "world.json"); j = json.load(open(p))
    j["lamps"] = dict(file="world/lamps.bin.gz", size=[N, N], way=[N // 2, N // 2], scale=SCALE, high=HIGH, boxXZ=[CORE[0], -CORE[3], CORE[2], -CORE[1]]); json.dump(j, open(p, "w", newline="\n"), indent=1)
    os.makedirs(os.path.join(ROOT, ".cache", "shots"), exist_ok=True); cv2.imwrite(os.path.join(ROOT, ".cache", "shots", "lamps.jpg"), light); cv2.imwrite(os.path.join(ROOT, ".cache", "shots", "lamps_way.png"), np.dstack([way, high])[..., ::-1])
    print("max", round(float(E.max()), 2), "lit share", round(float((E > .02).mean()), 3), "kB", len(b) // 1000, round(time.time() - t0, 1), "s")
