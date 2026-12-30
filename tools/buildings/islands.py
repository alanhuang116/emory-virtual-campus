"""Where does the ground of the game come up through a floor, a landing or a slab of a house? Run it before every release: about a minute for all houses, no browser, nothing is written.

    python tools/buildings/islands.py > .cache/islands.txt          every house in .cache/buildings; keep the list
    python tools/buildings/islands.py --new .cache/islands.txt      only what the kept list does not have, or has half as large
    python tools/buildings/islands.py eagle bio-bridge              only these houses
    python tools/buildings/islands.py eagle --dir DIR               the npz of another folder, for a private build
          --ground DIR a folder with record.json and ground/ instead of what is published: .cache/ground/stage, before a new ground goes in
          --least 200  smallest place in square centimetres (one sample stands for 25)
          --all        strips of gravel and beds of mulch as well: loose stuff, hardly seen, and there are many
          --far        the middle and the far form of the houses as well

The ground is the finished mesh of public/assets/ground/t0, read with the decoder of the game: with the mounds of the planting beds and the kerbs, and with the 1.5 cm by which its simplified triangles may miss the
measured height. The floor is the highest face that looks up less than 2.2 m above the ground; samples lie 5 cm apart. A place is listed where the ground lies above the floor (or less than 1 mm below it), where this
floor goes on round it, and where the patch does not reach the edge of the model: ground that runs in from the edge is how walls, plinths and terraces meet it (tools/ground/poke.py adds up such places by area).
One line per place, the largest first: house, scene x and z, what comes through what, how large, how high above the floor, and a view for the console of dev/world.html to look at it.
What lies in a room that nobody can see into is listed, too, and the same material on both sides is hardly seen: look before you repair."""
import json, os, re, subprocess, sys, time
import numpy as np
from numba import njit
from scipy import ndimage
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../.."))
sys.path.insert(0, os.path.join(ROOT, "tools", "ground"))
STEP, ABOVE, NEARLY = .05, 2.2, .001                       # metres: samples, floors up to here over the ground, gap that still shows
LOOSE = ("roof_gravel", "roof_gravel_dark", "roof_gravel_tan", "roof_gravel_brown", "roof_sedum", "mulch_pine")                      # floors of loose stuff, see --all
GROUND = ("lawn or soil", "concrete", "brick", "brick", "street", "asphalt", "planting bed", "gravel", "stone", "track", "court", "clay", "sand", "pond", "kerb", "paver")      # codes of src/world/terrain/material.ts
READ = """
import { build } from 'esbuild'; import { readFileSync, writeSync } from 'node:fs'; import { gunzipSync } from 'node:zlib';
const [dir, record] = process.argv.slice(2), r = await build({ stdin: { contents: "export * from './src/world/terrain/data.ts'; export * from './src/world/terrain/relief.ts'; export * from './src/world/terrain/cut.ts';", resolveDir: process.cwd(), loader: 'ts' }, bundle: true, format: 'esm', write: false, logLevel: 'error' });
const L = await import('data:text/javascript;base64,' + Buffer.from(r.outputFiles[0].contents).toString('base64')), ab = (f) => { const b = gunzipSync(readFileSync(dir + '/' + f)); return b.buffer.slice(b.byteOffset, b.byteOffset + b.length); };
let w = JSON.parse(readFileSync(record, 'utf8')); w = w['terrain.core'] ?? w.terrain.core; const hb = new Uint8Array(ab(w.file)), n = w.cols * w.rows, H = new Uint16Array(n), col = new Int32Array(w.cols); for (let y = 0, i = 0; y < w.rows; y++) for (let c = 0, s = 0; c < w.cols; c++, i++) { const z = hb[i] | (hb[n + i] << 8); s += (z >>> 1) ^ -(z & 1); col[c] += s; H[i] = col[c] & 65535; }
const h = { data: H, offset: w.offset, scale: w.scale, cols: w.cols, rows: w.rows, x0: w.x0, y1: w.y1 }, relief = new L.Relief(h, new L.CutCells({ data: ab(w.cut.file), offset: w.offset, scale: w.scale })), P = L.PIECES, m = L.PIECE / L.SIZE[0], out = [];
for (let k = 0; k < P * P; k++) { const p = new L.Piece(ab(L.pieceFile(k))); for (let t = 0; t < m * m; t++) {
  const ix = (k % P) * m + (t % m), iy = Math.floor(k / P) * m + Math.floor(t / m); if (ix >= L.TILES[0] || iy >= L.TILES[0]) continue; const q = p.tile(t, ix * 32, L.CORE.side - iy * 32, relief, (b) => new ArrayBuffer(b)); if (!q) continue;
  const v = q.verts, pos = new Float32Array(q.data, 0, v * 3), mat = new Uint8Array(q.data, v * 24, v * 4), idx = new Uint32Array(q.data, v * 32, q.groups[0] + q.groups[1] + q.groups[2]), f = new Float32Array(idx.length / 3 * 10);
  for (let i = 0, o = 0; i < idx.length; i += 3) { for (let j = 0; j < 3; j++) { const a = idx[i + j] * 3; f[o++] = pos[a]; f[o++] = -pos[a + 2]; f[o++] = pos[a + 1]; } f[o++] = mat[idx[i] * 4] & 31; } out.push(Buffer.from(f.buffer)); } }
const all = Buffer.concat(out); for (let o = 0; o < all.length;) { try { o += writeSync(1, all, o, Math.min(all.length - o, 1 << 20)); } catch (e) { if (e.code !== 'EAGAIN') throw e; } }
"""


def mesh(folder):
    """The ground as the game draws it near the visitor: corners [n, 3, 3] in campus metres, material [n]."""
    d, rec = (folder, os.path.join(folder, "record.json")) if folder else (os.path.join(ROOT, "public", "assets"), os.path.join(ROOT, "public", "assets", "world", "world.json"))
    r = subprocess.run(["node", "--input-type=module", "-", d.replace("\\", "/"), rec.replace("\\", "/")], input=READ.encode(), stdout=subprocess.PIPE, cwd=ROOT, check=True); f = np.frombuffer(r.stdout, "<f4").reshape(-1, 10); T = f[:, :9].reshape(-1, 3, 3).astype(float)
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); k = np.abs(n[:, 2]) > .3 * np.linalg.norm(n, axis=1) + 1e-9; return T[k], f[k, 9].astype(int)      # without curtains and the upright faces of steps


@njit(cache=False)
def raster(T, x0, y0, st, limit, top, face, only):
    """Highest face not above `limit` at every sample where `only` holds: its height into `top`, its number into `face`."""
    ny, nx = top.shape
    for k in range(len(T)):
        ax, ay, az = T[k, 0]; ux, uy, uz = T[k, 1] - T[k, 0]; vx, vy, vz = T[k, 2] - T[k, 0]; d = ux * vy - uy * vx
        if abs(d) < 1e-9: continue
        i0 = max(0, int(np.ceil((min(ax, ax + ux, ax + vx) - x0) / st - 1e-6))); i1 = min(nx - 1, int(np.floor((max(ax, ax + ux, ax + vx) - x0) / st + 1e-6))); j0 = max(0, int(np.ceil((min(ay, ay + uy, ay + vy) - y0) / st - 1e-6))); j1 = min(ny - 1, int(np.floor((max(ay, ay + uy, ay + vy) - y0) / st + 1e-6)))
        for j in range(j0, j1 + 1):
            for i in range(i0, i1 + 1):
                if not only[j, i]: continue
                wx, wy = x0 + i * st - ax, y0 + j * st - ay; a = (wx * vy - wy * vx) / d; c = (ux * wy - uy * wx) / d
                if a < -1e-6 or c < -1e-6 or a + c > 1 + 1e-6: continue
                z = az + a * uz + c * vz
                if z <= limit[j, i] and z > top[j, i]: top[j, i] = z; face[j, i] = k


def islands(z, level, G, ground, least):
    """Places of one form of a house: (samples, height over the floor, campus x, y, floor, material of the floor, code of the ground)."""
    P = z[f"pos{level}"].reshape(-1, 3).astype(float); I = z[f"idx{level}"].reshape(-1, 3); T = np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1)[I]
    if not len(T): return []
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); k = n[:, 2] > .55 * np.linalg.norm(n, axis=1); T, em = T[k], z[f"em{level}"].reshape(len(P), -1)[I[k][:, 0], 0]
    if not len(T): return []
    q = np.concatenate([T, T.mean(1)[:, None]], 1); h = q[..., 2] - np.asarray(G.height(q[..., 0].ravel(), q[..., 1].ravel())).reshape(q.shape[:2]); k = ((h > -.8) & (h < ABOVE + .3)).any(1) | (np.ptp(T[..., :2], axis=1).max(1) > 3); T, em = T[k], em[k]      # roofs and footings are left out
    if not len(T): return []
    lo = T[..., :2].reshape(-1, 2).min(0) - .1; hi = T[..., :2].reshape(-1, 2).max(0) + .1; nx, ny = np.ceil((hi - lo) / STEP).astype(int) + 1; s = (ny, nx); full = np.full(s, 1e9, np.float32); some = np.full(s, -1e9, np.float32); face = np.full(s, -1, np.int32)
    raster(T, lo[0], lo[1], STEP, full, some, face, np.ones(s, bool)); under = face >= 0; D, mat, box = ground; k = np.flatnonzero((box[:, 0] <= hi[0]) & (box[:, 1] >= lo[0]) & (box[:, 2] <= hi[1]) & (box[:, 3] >= lo[1]))
    g = np.full(s, -1e9, np.float32); of = np.full(s, -1, np.int32); raster(D[k], lo[0], lo[1], STEP, full, g, of, under); drawn = of >= 0; j, i = np.nonzero(under & ~drawn); ref = g.copy()          # where no ground is drawn (stairs, pits) the measured height only tells which floor is meant
    for e in range(0, len(i), 400000): e = slice(e, e + 400000); ref[j[e], i[e]] = np.asarray(G.height(lo[0] + STEP * i[e], lo[1] + STEP * j[e]))
    top = np.full(s, -1e9, np.float32); face[:] = -1; raster(T, lo[0], lo[1], STEP, ref + ABOVE, top, face, under); has = face >= 0; up = has & drawn & (g > top - NEARLY); L, m = ndimage.label(up, np.ones((3, 3))); found = []
    for t, w in enumerate(ndimage.find_objects(L), 1):
        w = tuple(slice(max(a.start - 1, 0), a.stop + 1) for a in w); me = L[w] == t; c = int(me.sum())
        if c * 25 < least: continue
        ring = ndimage.binary_dilation(me, np.ones((3, 3))) & ~me; tw = top[w]; z0 = float(np.median(tw[me])); void = ring & ~has[w]
        if void.any():          # beside a pit the ground is far below: ask the model itself whether its floor goes on there
            at = lo + STEP * np.array([w[1].start, w[0].start]); far = lo + STEP * np.array([w[1].stop, w[0].stop]); q = ((T[..., :2].max(1) >= at) & (T[..., :2].min(1) <= far)).all(1); t2 = np.full(tw.shape, -1e9, np.float32); raster(T[q], at[0], at[1], STEP, np.full(tw.shape, z0 + .2, np.float32), t2, np.full(tw.shape, -1, np.int32), void)
            if (void & (t2 < z0 - .35)).any(): continue          # runs in from the edge
            tw = np.where(void, t2, tw)
        dw = np.where(me, g[w] - tw, -9); near = ndimage.maximum_filter(np.where(me, tw, -1e9), 3); on = np.abs(tw - near)[ring] < .03
        if on.mean() < .5: continue          # another part stands round it: a filled planter, a footing between walls
        j, i = np.nonzero(me); b = np.unravel_index(dw.argmax(), dw.shape); r = np.argmin((j - j.mean()) ** 2 + (i - i.mean()) ** 2); x, y = lo + STEP * np.array([w[1].start + i[r], w[0].start + j[r]]); found.append((c, float(dw[b]), float(x), float(y), float(tw[b]), int(em[face[w][b]]), int(np.bincount(mat[k][of[w][me]]).argmax())))
    return found


def main():
    a = sys.argv[1:]; val = lambda k, v=None: a[a.index(k) + 1] if k in a else v; folder = val("--dir", os.path.join(ROOT, ".cache", "buildings")); least = float(val("--least", 200)); skip = {val(k) for k in ("--dir", "--least", "--ground", "--new")}
    only = [s for s in a if s[:2] != "--" and s not in skip]; names = only or sorted(f[:-4] for f in os.listdir(folder) if f.endswith(".npz") and f[0] != "_"); t0 = time.time(); import cut
    old = [(m[1], float(m[2]), float(m[3]), int(m[4])) for m in re.finditer(r"^(\S+(?: \(\w+\))?) +(-?[\d.]+) +(-?[\d.]+) .*?, (\d+) cm2", open(val("--new"), encoding="utf8").read(), re.M)] if "--new" in a else []
    G = cut.Ground(stage="--ground" in a and os.path.abspath(val("--ground")) == os.path.abspath(cut.STAGE)); D, mat = mesh(val("--ground")); ground = D, mat, np.stack([D[..., 0].min(1), D[..., 0].max(1), D[..., 1].min(1), D[..., 1].max(1)], 1); t1 = time.time() - t0
    kind = {m["id"]: m["name"] for m in json.load(open(os.path.join(ROOT, "tools", "buildings", "materials.json"), encoding="utf8"))}; rows = []
    for s in names:
        with np.load(os.path.join(folder, s + ".npz"), allow_pickle=False) as z:
            for l in (0, 1, 2) if "--far" in a else (0,): rows += [(*r, s + ("", " (middle)", " (far)")[l]) for r in islands(z, l, G, ground, least) if "--all" in a or kind.get(r[5]) not in LOOSE]
    known = lambda n, x, y, s: any(s == q[0] and np.hypot(x - q[1], -y - q[2]) < 1.5 and n * 25 < 2 * q[3] for q in old); all_ = len(rows); rows = [r for r in rows if not known(r[0], r[2], r[3], r[7])]
    for n, h, x, y, f, m, c, s in sorted(rows, reverse=True): print(f"{s:34s} {x:8.2f} {-y:8.2f}   {GROUND[c]} through {kind.get(m, m)}, {n * 25} cm2, {h * 100:.1f} cm over the floor ({f:.2f})   __view({x:.2f},{-y + 2.2:.2f},1.65,0,-40,60)")
    print(f"{len(rows)} places in {len({r[7] for r in rows})} of {len(names)} houses{f' are new, {all_ - len(rows)} are in the kept list' if old else ''}; {len(D)} triangles of ground read in {t1:.0f} s, together {time.time() - t0:.0f} s")


if __name__ == "__main__": main()
