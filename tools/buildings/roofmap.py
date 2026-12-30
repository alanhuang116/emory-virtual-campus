"""What is really on the roofs: aerial photograph, raw lidar points and model of a building in one frame, and a list of everything that stands on its roof.

    python tools/buildings/roofmap.py math-science rich        these
    python tools/buildings/roofmap.py --all [--jobs 3]         every building of .cache/buildings/index.json
    python tools/buildings/roofmap.py rich --window -20 0 5 25  only this part, larger (x0 y0 x1 y1): sheet_window.jpg
    python tools/buildings/roofmap.py rich --window -20 0 5 25 --heights [--rot 30]  the lidar heights there as a table: the way to measure a machine
    python tools/buildings/roofmap.py --test atwood whscab     how well the list agrees with what these models already have on their roofs

Result in .cache/roofs/<slug>/, always the frame of the script (x right along the front, y into the building, z = height as in the script), a grid line every 5 m:
    sheet.jpg    aerial | aerial with the numbered finds | lidar | model, large buildings cut into sheet_1.jpg, sheet_2.jpg ...; look at this one first
    air.jpg      NAIP photograph of October 2025, 0.3 m per pixel, put upright: what stands h metres above the ground is taken from about h / 3 metres farther east
    lidar.jpg    first returns of 2018 coloured by their height above the roof of the model (-1 to +5 m), outlines of the devices the model has already
    model.jpg    the model from straight above, sun where it stood for the photograph
    things.json  finds with centre, size, turn, foot and top, number of points, colour, what the model has there, likely kind, and how sure; roofs with their errors of height and slope; parapets

The lidar has 2 to 3 points per square metre and a beam 0.85 m wide: machines from 1.5 m on are measured well, a vent of 0.4 m is one point or none. Smaller things are looked for in the
photograph as spots that differ from the roof round them and have a shadow; they are only hints ("from": "air"). Everything has to be checked by eye before it goes into roofs/<slug>.json."""
from __future__ import annotations
import argparse, functools, json, os, subprocess, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ.setdefault("NUMBA_NUM_THREADS", "4"); os.environ.setdefault("OPENCV_LOG_LEVEL", "ERROR")
import cv2
from scipy import ndimage as nd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from camera import load
from kit import bake, roofscape
from kit.mesh import MAT, MAT_NAME, ROOT
from kit.survey import BASE, BEAM, GEO, ground_height, main_angle

OUT = os.path.join(ROOT, ".cache", "roofs"); CELL = .25
LEAN = lambda x, y: .326 + .1e-3 * x - .013e-3 * y  # metres that a thing appears farther east in the photograph per metre of its height; measured on the walls of 37 tall houses (left over: 0.01)
SUN = np.array([.42, -.56, .72]); SUN = SUN / np.linalg.norm(SUN)  # direction to the sun in the photograph (east, north, up), read off the shadows of towers
MIN_H = .42  # what is lower than this above the roof is lost in the noise of the points and the unevenness of roofs


def listing():
    """The finished buildings (.cache/buildings/index.json). Others may be building: while the list is being replaced it cannot be opened for a moment."""
    for k in range(40):
        try: return json.load(open(os.path.join(ROOT, ".cache", "buildings", "index.json"), encoding="utf8"))
        except (PermissionError, ValueError): time.sleep(.05)
    raise PermissionError(".cache/buildings/index.json cannot be read")


@functools.lru_cache(None)
def _points(): d = np.load(os.path.join(GEO, "lidar_core.npz")); return d["xyz"], d["cls"], d["rn"], d["nr"]


@functools.lru_cache(None)
def _photo():
    import rasterio
    with rasterio.open(os.path.join(GEO, "naip_reg.tif")) as f: im = f.read().transpose(1, 2, 0); inv = ~f.transform
    return np.ascontiguousarray(im), (inv.a, inv.c, inv.e, inv.f)


@functools.lru_cache(None)
def _albedo():
    """Daylight colour of every material (linear), asked from the table of the game itself once and kept."""
    f, src = os.path.join(OUT, "albedo.json"), os.path.join(ROOT, "src", "world", "buildings", "table.ts")
    if not os.path.exists(f) or os.path.getmtime(f) < os.path.getmtime(src):
        js = "import('esbuild').then(async({build})=>{const r=await build({stdin:{contents:\"export {albedoOf,COUNT} from './src/world/buildings/table.ts'\",resolveDir:process.cwd(),loader:'ts'},format:'esm',bundle:true,external:['three'],write:false,logLevel:'error'});const T=await import('data:text/javascript;base64,'+Buffer.from(r.outputFiles[0].text).toString('base64'));console.log(JSON.stringify(Array.from({length:T.COUNT},(_,i)=>T.albedoOf(i))))})"
        r = subprocess.run(["node", "-e", js], cwd=ROOT, capture_output=True, text=True, encoding="utf8"); os.makedirs(OUT, exist_ok=True)
        if r.returncode == 0 and r.stdout.strip()[:1] == "[":
            t = f"{f}.{os.getpid()}.tmp"; open(t, "w").write(r.stdout.strip())
            try: os.replace(t, f)
            except PermissionError: os.remove(t)  # another process is reading the list this very moment; the next run renews it
        elif not os.path.exists(f): return np.full((256, 3), .45)
    a = np.full((256, 3), .45); q = np.array(json.load(open(f)), float); a[:len(q)] = q; return a


#: daylight colour (linear) that a colour of the photograph stands for: (value - TONE[0]) / TONE[1]; fitted to 600 roofs of the campus whose material is known. Haze and the tone curve of the photograph lift everything dark
TONE = np.array([(.223, .214, .174), (.907, 1.025, 1.247)])
ROOFING = {True: "roof_tpo roof_membrane roof_membrane_grey roof_gravel roof_gravel_dark roof_gravel_tan roof_gravel_brown roof_sedum roof_capsheet roof_epdm".split(), False: "roof_tile roof_tile_red roof_tile_wine roof_tile_blend roof_tile_pale roof_tile_flat roof_tile_flat_pale roof_tile_flat_brown roof_metal_rose roof_shingle_grey roof_shingle_brown roof_shingle_light roof_shingle_dark roof_shingle_tan roof_slate roof_slate_mixed roof_metal roof_metal_red roof_metal_dark roof_copper".split()}
_srgb = lambda c: [int(round(255 * float(np.clip(v, 0, 1)) ** (1 / 2.2))) for v in c]
shaded = lambda c: c[2] - c[0] > 30 or max(c) < 50      # only the blue sky lights it: no roof of the campus is that blue or that black in the sun


def roof_colour(H, q, up, n, flat):
    """Daylight colour of a plane of the roof as the photograph shows it, taken from its sunny part, and the roofings that come nearest: (colour, share in the sun, [(name, tint that makes it as bright)])."""
    c = H.photo(q, up)[:, 2::-1].astype(float); y = c.mean(1); k = y > .74 * np.percentile(y, 80); a = np.radians(H.meta["angle"]); s = np.r_[SUN[:2] @ H.R.T, SUN[2]]; m = np.median(c[k], 0); lit = (.26 + .72 * max(float(n @ s / np.linalg.norm(n)), 0)) / (.26 + .72 * SUN[2])
    v = np.maximum(((np.clip(m, 0, 255) / 255) ** 2.2 / lit - TONE[0]) / TONE[1], .008); L = np.array([.21, .72, .07]); A = _albedo(); near = []
    for r in ROOFING[flat]:
        if r in MAT: b = A[MAT[r]]; f = float(v @ L / (b @ L)); near.append((abs(np.log(np.clip(f, .02, 50))) + 1.6 * float(np.abs(v / (v @ L) - b / (b @ L)) @ (1, .6, .5)), r, int(np.clip(128 + 640 * (f - 1), 0, 255))))
    return v, float(k.mean()), [(r, t) for _, r, t in sorted(near)[:3]]


def components(P, I):
    """Number of the connected component of every triangle; corners in one place belong together."""
    _, k = np.unique(np.round(P * 1e3).astype(np.int64), axis=0, return_inverse=True); J = k.reshape(-1)[I]; n = int(J.max()) + 1
    return connected_components(coo_matrix((np.ones(2 * len(J), np.int8), (np.r_[J[:, 0], J[:, 0]], np.r_[J[:, 1], J[:, 2]])), shape=(n, n)), directed=False)[1][J[:, 0]]


class House:
    """A finished model and the lidar over it, in the frame of its script, on a grid of CELL metres."""

    def __init__(self, slug):
        d = load(slug); m = self.meta = d["meta"]; self.slug = slug; a = np.radians(m["angle"]); self.R = R = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]); self.o = np.array(m["origin"], float); self.dat = float(m["datum"])
        P = np.c_[(np.c_[d["pos0"][:, 0], -d["pos0"][:, 2]].astype(float) - self.o) @ R.T, d["pos0"][:, 1].astype(float) - self.dat]; I = d["idx0"].astype(np.int64); self.T = T = P[I]; self.mat = d["em0"][I[:, 0], 0]; self.tint = d["em0"][I[:, 0], 1]; self.comp = k = components(P, I); n = int(k.max()) + 1
        lo, hi = np.full((n, 3), 1e9), np.full((n, 3), -1e9)
        for c in range(3): np.minimum.at(lo, k, T[:, c]); np.maximum.at(hi, k, T[:, c])
        self.lo, self.hi = P[:, :2].min(0) - 1, P[:, :2].max(0) + 1; self.nx, self.ny = np.ceil((self.hi - self.lo) / CELL).astype(int); xs, ys = self.lo[0] + (np.arange(self.nx) + .5) * CELL, self.lo[1] + (np.arange(self.ny) + .5) * CELL; self.G = np.stack(np.meshgrid(xs, ys, indexing="ij"), -1).reshape(-1, 2)
        self.g = self.ground(self.G).reshape(self.nx, self.ny); small = (hi - lo)[:, :2].max(1) <= 16; z0, i0 = self.cast(self.G, None); zb, _ = self.cast(self.G, ~small[k]); z0, i0, zb = (v.reshape(self.nx, self.ny) for v in (z0, i0, zb))
        base = np.where(np.isnan(zb), self.g, np.maximum(zb, self.g)); top = np.where(i0 >= 0, k[i0], 0); on = (i0 >= 0) & small[top]; drop = z0 - base; good = on & (drop > .2) & (drop < 8) & (base - self.g > 2.2)
        cnt, ok = np.bincount(top[on], minlength=n), np.bincount(top[good], minlength=n); thing = small & (cnt > 0) & (ok > .6 * np.maximum(cnt, 1))  # small pieces that stand on a roof; a small roof over the ground is part of the house
        self.keep = ~thing[k]; zb, ib = self.cast(self.G, self.keep); self.base, self.ib, self.top, self.i0 = zb.reshape(self.nx, self.ny), ib.reshape(self.nx, self.ny), z0, i0; self.roof = np.nan_to_num(self.base, nan=-1e3) - self.g > 2.2; self.on = np.where(i0 >= 0, thing[top], False) & self.roof
        n_ = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); self.n = n_ / np.maximum(np.linalg.norm(n_, axis=1), 1e-12)[:, None]
        X, C, rn, nr = _points(); c = ((self.lo + self.hi) / 2) @ R + self.o; r = np.hypot(*(self.hi - self.lo)) / 2 + 1; s = np.flatnonzero((np.abs(X[:, 0] - c[0]) < r) & (np.abs(X[:, 1] - c[1]) < r)); w = (X[s, :2].astype(float) - self.o) @ R.T; s, w = (lambda k_: (s[k_], w[k_]))(((w > self.lo) & (w < self.hi)).all(1)); self.w, self.z, self.cls, self.rn, self.nr = w, X[s, 2].astype(float) - BASE - self.dat, C[s], rn[s], nr[s]
        c = np.clip(((w - self.lo) / CELL).astype(int), 0, (self.nx - 1, self.ny - 1)); self.cell = (c[:, 0], c[:, 1]); b, i = self.cast(w, self.keep); self.b = b; self.first = self.rn == 1; self.over = self.first & self.roof[self.cell] & np.isfinite(b)
        self.density = float(self.over.sum() / max(self.roof.sum() * CELL ** 2, 1)); self.angles = self._angles()

    def ground(self, q): p = np.asarray(q, float) @ self.R + self.o; return ground_height(p[:, 0], p[:, 1]) - self.dat

    def cast(self, q, keep, z=400.0):
        """Straight down on the triangles in keep: heights and triangles."""
        ix = np.arange(len(self.T)) if keep is None else np.flatnonzero(keep); key = None if keep is None else int(ix.sum()) ^ len(ix)
        if not hasattr(self, "_r"): self._r = {}
        if key not in self._r: self._r[key] = (bake.Rays(self.T[ix]), ix)
        r, ix = self._r[key]; t, j = r.cast(np.c_[q, np.full(len(q), z)], [0, 0, -1.0]); return np.where(j >= 0, z - t, np.nan), np.where(j >= 0, ix[j], -1) if len(ix) else j

    def _angles(self):
        """Direction of the nearest walls at every place of the roof: a building may have wings that are turned."""
        B = np.where(self.roof, self.base, self.g); gx, gy = np.gradient(B); e = np.hypot(gx, gy) > 1.0; an = np.exp(4j * np.arctan2(gy, gx)); an[~e] = 0; s = 24; r = nd.gaussian_filter(an.real, s / 2, truncate=2.5) + 1j * nd.gaussian_filter(an.imag, s / 2, truncate=2.5); return np.degrees(np.angle(r)) / 4

    # -- photograph
    def photo(self, q, up):
        """Colours (b, g, r, infrared) of the photograph at places q that lie `up` metres above the ground."""
        im, (a, c, e, f) = _photo(); p = np.asarray(q, float) @ self.R + self.o; u, v = a * (p[:, 0] + LEAN(p[:, 0], p[:, 1]) * np.maximum(up, 0)) + c - .5, e * p[:, 1] + f - .5; k = int(np.ceil(np.sqrt(len(u)))); pad = k * k - len(u); mp = lambda t: np.r_[t, np.zeros(pad)].reshape(k, k).astype(np.float32)
        o = cv2.remap(im, mp(u), mp(v), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).reshape(-1, 4)[:len(u)]; return o[:, [2, 1, 0, 3]]


def _rect(q, ang):
    """Bounding box of points in a frame turned by ang: middle, size, share of the frame."""
    a = np.radians(ang); R = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]); u = q @ R.T; lo, hi = u.min(0), u.max(0); return (lo + hi) / 2 @ R, hi - lo


def _split(q, h, rho, depth=0):
    """Cut a cluster along its axes as long as smaller boxes describe it better: a row of machines, ducts in the shape of an L, high beside low. Returns lists of indices."""
    ix = np.arange(len(q)); pad = 2 / max(rho, 1) ** .5 * .5; cost = lambda k: (np.prod(np.ptp(q[k], 0) + pad)) * (1 + .9 * np.abs(h[k] - np.median(h[k])).mean()) + .55 if len(k) else 0.0
    out, todo = [], [ix]
    while todo:
        k = todo.pop(); best = None
        if len(k) >= 4 and depth < 12:
            c0 = cost(k)
            for ax in (0, 1):
                o = k[np.argsort(q[k, ax])]
                for i in range(2, len(o) - 1):
                    c = cost(o[:i]) + cost(o[i:])
                    if best is None or c < best[0]: best = (c, o[:i], o[i:])
            if best and best[0] < .8 * c0: todo += [best[1], best[2]]; continue
        out.append(k)
    return out


def _highest(B, r): k = int(round(r / CELL)); y, x = np.mgrid[-k:k + 1, -k:k + 1]; return nd.maximum_filter(B, footprint=x * x + y * y <= (r / CELL) ** 2 + .3)


def facets(H):
    """The planes of the roof as connected areas: list of (window of the grid with 10 cells round the area, mask in it, normal)."""
    if hasattr(H, "_f"): return H._f
    ok = H.roof & (H.ib >= 0); n = H.n[np.maximum(H.ib, 0)]; X, Y = (H.G[:, i].reshape(H.nx, H.ny) for i in (0, 1)); lift = H.base + (n[..., 0] * X + n[..., 1] * Y) / np.maximum(n[..., 2], .05); key = np.where(ok[..., None], np.round(np.dstack([n[..., 0] * 40, n[..., 1] * 40, lift * 8])), 0).astype(np.int64); k = np.unique(key.reshape(-1, 3), axis=0, return_inverse=True)[1].reshape(H.nx, H.ny); out = []
    for v in np.unique(k[ok]):
        L, m = nd.label((k == v) & ok)
        for j, sl in enumerate(nd.find_objects(L)):
            if (L[sl] == j + 1).sum() * CELL ** 2 < 8: continue
            w = tuple(slice(max(q.start - 10, 0), q.stop + 10) for q in sl); f = L[w] == j + 1; out.append((w, f, n[w][f].mean(0)))
    H._f = out; return out


def _in(H, w, f):
    """Numbers of the first returns over the cells f of the window w."""
    i = H.roofpoints; a, b = H.cell[0][i] - w[0].start, H.cell[1][i] - w[1].start; k = (a >= 0) & (b >= 0) & (a < f.shape[0]) & (b < f.shape[1]); i, a, b = i[k], a[k], b[k]; return i[f[a, b]]


def offsets(H):
    """How much too low every plane of the model is, where most of its points agree: that is an error of the roof and not a thing on it."""
    o = np.zeros(H.roof.shape); H.roofpoints = np.flatnonzero(H.over)
    for w, f, _ in facets(H):
        i = _in(H, w, nd.binary_erosion(f)); d = (H.z - H.b)[i]; d = d[np.abs(d) < 3]
        if len(d) < 8: continue
        m = float(np.median(d)); s = np.abs(d - m) < .25
        if .1 < abs(m) < .9 and s.mean() > .55: o[w][f] = d[s].mean()
    return o


def finds(H):
    """Everything in the lidar that stands on a roof and is not a tree, a railing or a wall beside it."""
    B = np.where(H.roof, H.base, -1e3); r = 2; y, x = np.mgrid[-r:r + 1, -r:r + 1]; disc = x * x + y * y <= r * r + .5; hi = nd.maximum_filter(B, footprint=disc); gx, gy = np.gradient(np.where(H.roof, H.base, H.g), CELL); steep = np.minimum(np.hypot(gx, gy), 3)
    med = nd.median_filter(steep, 5); jump = np.maximum(hi - B - np.minimum(med, 2.2) * r * CELL * 1.25 - .08, 0); H.jump = jump  # beside a higher roof or a parapet the beam may have touched that
    e = nd.distance_transform_edt(H.roof) * CELL; H.edge = e; o = H.over; c = H.cell; H.off = offsets(H); up = np.where(o, H.z - np.fmax(H.b, B[c]) - H.off[c], 0); j = jump[c]; ref = np.where((j > .3) & (up > .6 * j), up - j, up); H.up = up; wide = (_highest(B, 1.5) - B)[c]; H.near = near = (wide > .5) & (up > .6 * wide) & (up < wide + .75); ref = np.where(near & (_highest(B, .7)[c] - B[c] > .5), 0, ref); col = np.zeros((len(up), 4)); s = np.flatnonzero(o & (up > .3)); H.ndvi = np.zeros(len(up))
    if len(s):
        q = [H.photo(H.w[s] + d, H.z[s] - H.g[c][s]).astype(float) for d in ((0, 0), (.3, 0), (-.3, 0), (0, .3), (0, -.3))]; col[s] = np.mean(q, 0); H.ndvi[s] = (col[s, 3] - col[s, 2]) / np.maximum(col[s, 3] + col[s, 2], 1)
    H.col = col; cand = np.flatnonzero(o & (ref > MIN_H) & (up < 14)); out = []
    if not len(cand): return out
    w, h = H.w[cand], up[cand]; T = cKDTree(w); pr = T.query_pairs(1.05, output_type="ndarray").reshape(-1, 2); dh = np.abs(h[pr[:, 0]] - h[pr[:, 1]]); group = lambda k: connected_components(coo_matrix((np.ones(len(k), np.int8), (k[:, 0], k[:, 1])), shape=(len(cand),) * 2), directed=False)[1]
    flat = group(pr[dh < .17]); size = np.bincount(flat); top = size[flat] >= 3  # first the flat tops of machines, each at its own height; what is left over are sides, pipes, thin and round things
    rest = ~top; R = lambda a: np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]); boxes = []
    turn = lambda i: float(np.angle(np.exp(4j * np.radians(H.angles[H.cell[0][i], H.cell[1][i]])).sum())) / 4
    for l in np.flatnonzero(size >= 3):
        k = np.flatnonzero(flat == l); a = turn(cand[k])
        for p in _split(w[k] @ R(a).T, h[k], H.density): boxes.append((k[p], a))
    for k, a in boxes:  # points on the sides of a machine belong to it
        q = w @ R(a).T; lo, hi = q[k].min(0) - .75, q[k].max(0) + .75; rest &= ~((q > lo) & (q < hi) & (h[:, None] < np.median(h[k]) + .35)).all(1)
    left = np.flatnonzero(rest); m = rest[pr].all(1) & (dh < 1.6) if len(pr) else np.zeros(0, bool); lab = group(pr[m]) if m.any() else np.arange(len(cand))
    for l in np.unique(lab[left]):
        k = left[lab[left] == l]; i = cand[k]
        if len(k) == 1 and (h[k[0]] < .55 or H.edge[H.cell[0][i[0]], H.cell[1][i[0]]] < .8): continue
        a = turn(i)
        for p in _split(w[k] @ R(a).T, h[k], H.density): boxes.append((k[p], a))
    H.tall = np.flatnonzero(o); H.tree = cKDTree(H.w[H.tall]); return [_find(H, cand[k], float(np.degrees(a))) for k, a in boxes]


def _find(H, i, ang):
    """One find from its points: box, height, colours, kind."""
    q, h = H.w[i], H.up[i]; n = len(i); c, s = _rect(q, ang); w, d = np.maximum(s, 0); rho = H.density; e = 2 * BEAM  # every beam that touches the thing returns from it, but the outermost ones rarely lie at its very edge
    for _ in range(3): w1, d1 = s[0] - e + 1 / (rho * max(d + e, .8)) * 1.6, s[1] - e + 1 / (rho * max(w + e, .8)) * 1.6; w, d = max(w1, .3), max(d1, .3)
    if n <= 2: w = d = max(.3, min(.8, w))
    top = float(np.percentile(h, 80)) if n > 3 else float(h.max()); ce = np.clip(((c - H.lo) / CELL).astype(int), 0, (H.nx - 1, H.ny - 1)); ix, iy = H.cell[0][i], H.cell[1][i]; ed = H.edge[ix, iy]; b = H.b[i]; tree = float((H.ndvi[i] > .1).mean()); j = H.tall[H.tree.query_ball_point(c, np.hypot(w, d) / 2 + 1.4)]; q2 = np.abs((H.w[j] - c) @ np.array([[np.cos(np.radians(ang)), -np.sin(np.radians(ang))], [np.sin(np.radians(ang)), np.cos(np.radians(ang))]])) - np.array([w, d]) / 2; round_ = j[(q2 > .25).any(1) & (q2 < 1.25).all(1)]; j = j[H.up[j] > 1]; tree = max(tree, float(len(j) > 3 and np.median(H.ndvi[j]) > .02 and np.std(H.up[j]) > .8)); beside = float((H.up[round_] > max(top - .35, .3)).mean()) if len(round_) else 0.0; split = float((H.nr[i] > 1).mean()); rough = float(np.std(h))
    sharp = max(float((H.jump[ix, iy] > .3).mean()), float(H.near[i].mean())); g = np.linspace(-.42, .42, 5); a = np.radians(ang); R = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]); X = c + np.stack(np.meshgrid(g * w, g * d), -1).reshape(-1, 2) @ R; base = float(np.median(b)); up = base + top - float(H.g[ce[0], ce[1]]); C = H.photo(X, np.full(len(X), up)).astype(float).mean(0)
    X2 = c + np.stack(np.meshgrid(np.linspace(-1, 1, 7) * (w / 2 + 1.2), np.linspace(-1, 1, 7) * (d / 2 + 1.2)), -1).reshape(-1, 2) @ R; ring = X2[(np.abs((X2 - c) @ R.T) > np.array([w, d]) / 2 + .5).any(1)]; C2 = H.photo(ring, np.full(len(ring), up - top)).astype(float).mean(0); grey = lambda v: float(v[:3] @ (.114, .587, .299))
    if d > w: w, d, ang = d, w, ang + 90
    ang = (ang + 90) % 180 - 90; f = dict(x=round(float(c[0]), 2), y=round(float(c[1]), 2), rot=round(ang, 1) + 0.0, w=round(float(w), 2), d=round(float(d), 2), h=round(top, 2), z=round(base, 2), top=round(base + top, 2), points=n, rgb=[int(v) for v in C[2::-1]], bright=round(grey(C), 0), contrast=round(grey(C) - grey(C2), 0), source="lidar")
    f["_i"] = i; f["_t"] = (tree, split, rough, float(np.median(ed)), sharp); sure = .27 + .1 * min(n, 4) + .12 * (rough < .13 and n > 3) + .1 * (abs(f["contrast"]) > 14) + .05 * (top > .8)
    long = w / max(d, .3); why = []
    if beside > .3 and (d < .6 or n < 5): sure -= .15 + .15 * (top > 2.2); why.append("the edge of something as high or higher")
    if d < .5 and w > 1.2: sure -= .1 if top < 1.2 else .25
    if d < .5 and w > 1.2 and top > 1.2: why.append("thin and upright: a screen, a railing or the edge of a wall")
    if n < 4 and top > 2: sure -= .1; why.append("few points: a stack, a pole or a branch")
    if sharp > .5: sure -= .3; why.append("at the foot or the top of a higher wall")
    if rough > .3 * top + .35 and n > 4: sure -= .2; why.append("no flat top")
    if np.median(ed) < .75 and (long > 3 or n < 4): sure = min(sure, .25); why.append("at the edge of the roof: a railing or a parapet")
    # the next three marks come from the roofs of 65 houses that people have finished by hand: how many finds of each sort stand in their models
    if w <= 1.2 and d <= .45 and top > 3: sure = min(sure, .45 if top < 4 else .3 if top < 5 else .15); why.append("thin and tall: nearly always the edge of a wall, not a stack")
    elif top > 8: sure -= .35; why.append("very high: a wall, or the roof of the model lies too low here")
    if np.median(ed) < 1.5 and d <= .6 and top < 1.5: sure -= .15 if np.median(ed) > 1 else .3; why.append("close to the edge of the roof: perhaps a piece of a railing or a parapet")
    if tree > .5: sure = min(sure, .12); why.append("green in the photograph: a tree")
    f["kind"], f["sure"] = guess(w, d, top, f["contrast"], f["bright"], n), round(float(np.clip(sure, .05, .95)), 2)
    if why: f["why"] = "; ".join(why)
    return f


def guess(w, d, h, contrast, bright, n):
    """What a thing of this size usually is."""
    long = w / max(d, .3)
    if h > 2.6 and w < 1.3: return "stack"
    if d < .5 and w > 1.2 and h > 1.6: return "screen"
    if long > 4.5 and d < 1.6: return "duct" if h > .5 else "pipes"
    if w < 1.0: return "mushroom" if h < 1.1 else "flue"
    if h < .75 and w < 2.6 and contrast > 15: return "skylight"
    if h < .7: return "relief_vent" if w < 2.2 else "duct"
    if w > 3 and d > 2.4 and h > 2.1 and w * d > 9 and long < 2: return "bulkhead" if h < 3.6 or contrast > -5 else "cooling_tower"
    k, _ = roofscape.likely(w, d, h); return k or ("bulkhead" if h > 2 else "rtu")


def spots(H, F):
    """Small things on flat roofs that the lidar misses: spots in the photograph that differ from the roof round them. Only hints."""
    flat = np.zeros(H.roof.shape, bool); nz = np.where(H.ib >= 0, H.n[H.ib, 2], 0); flat[:] = H.roof & (nz > .995); step = .15; out = []
    if flat.sum() * CELL ** 2 < 20: return out
    f = int(round(CELL / step)) or 1; nx, ny = int(np.ceil((H.hi[0] - H.lo[0]) / step)), int(np.ceil((H.hi[1] - H.lo[1]) / step)); X, Y = np.meshgrid(H.lo[0] + (np.arange(nx) + .5) * step, H.lo[1] + (np.arange(ny) + .5) * step, indexing="ij"); q = np.c_[X.ravel(), Y.ravel()]; c = np.clip(((q - H.lo) / CELL).astype(int), 0, (H.nx - 1, H.ny - 1)); fl = nd.binary_erosion(flat, iterations=3)[c[:, 0], c[:, 1]].reshape(nx, ny)
    if fl.sum() < 200: return out
    im = H.photo(q, (np.nan_to_num(H.base) - H.g)[c[:, 0], c[:, 1]]).astype(float); g = (im[:, :3] @ (.114, .587, .299)).reshape(nx, ny); nir = ((im[:, 3] - im[:, 2]) / np.maximum(im[:, 3] + im[:, 2], 1)).reshape(nx, ny); g = nd.gaussian_filter(g, .8); v = np.where(fl, g, np.nan); k = int(2.4 / step)
    m = fl.astype(float); num, den = nd.uniform_filter(np.where(fl, g, 0), k), nd.uniform_filter(m, k); bg = num / np.maximum(den, 1e-3); r = np.where(fl & (den > .2), g - bg, 0); sd = 1.4826 * np.median(np.abs(r[fl])); busy = np.zeros((nx, ny), bool)
    for t in F: u = (q - (t["x"], t["y"])); a = np.radians(t["rot"]); lu = np.abs(u @ np.array([np.cos(a), np.sin(a)])) < t["w"] / 2 + .8; lv = np.abs(u @ np.array([-np.sin(a), np.cos(a)])) < t["d"] / 2 + .8; busy |= (lu & lv).reshape(nx, ny)
    for sg in (1, -1):
        L, n = nd.label(r * sg > max(3.2 * sd, 11));
        if not n: continue
        for j, sl in enumerate(nd.find_objects(L)):
            k = L[sl] == j + 1; area = k.sum() * step ** 2
            if not .12 < area < 5 or busy[sl][k].mean() > .2 or nir[sl][k].mean() > .12: continue
            ii, jj = np.nonzero(k); p = np.c_[X[sl][k], Y[sl][k]]; cx, cy = p.mean(0); s = np.ptp(p, 0) + step
            if s.max() > 4 or k.mean() < .45: continue
            sh = H.R @ -SUN[:2]; sh = sh / np.hypot(*sh); a, b = np.round((np.array([cx, cy]) + sh * (s.max() / 2 + .35) - H.lo) / step).astype(int).clip(0, (nx - 1, ny - 1)); dark = float(r[a, b]); val = float(r[sl][k].mean())
            out.append(dict(x=round(float(cx), 2), y=round(float(cy), 2), rot=0.0, w=round(float(max(s) - .25), 2), d=round(float(min(s) - .25), 2), h=.5, z=round(float(H.base[tuple(np.clip(((np.array([cx, cy]) - H.lo) / CELL).astype(int), 0, (H.nx - 1, H.ny - 1)))]), 2), points=0, rgb=[int(v) for v in im.reshape(nx, ny, 4)[sl][k].mean(0)[2::-1]], contrast=round(val), source="air", kind=("skylight" if area > .8 else "vent_pipe") if sg > 0 else ("mushroom" if area > .3 else "drain"), sure=round(.2 + .15 * (dark < -1.5 * sd and sg > 0) + .1 * (abs(val) > 5 * sd), 2)))
    return sorted(out, key=lambda t: -t["sure"])[:60]


def model_things(H):
    """What the model has on its roofs: neighbouring small pieces as one thing."""
    L, n = nd.label(H.on, np.ones((3, 3))); out = []
    for j, sl in enumerate(nd.find_objects(L)):
        k = L[sl] == j + 1; a = k.sum() * CELL ** 2
        if a < .12: continue
        ii, jj = np.nonzero(k); q = np.c_[H.lo[0] + (ii + sl[0].start + .5) * CELL, H.lo[1] + (jj + sl[1].start + .5) * CELL]; ang = float(H.angles[int(ii.mean()) + sl[0].start, int(jj.mean()) + sl[1].start]); c, s = _rect(q, ang); up = (H.top - H.base)[sl][k]; m = H.mat[H.i0[sl][k]]; b = float(np.median(H.base[sl][k]))
        out.append(dict(x=round(float(c[0]), 2), y=round(float(c[1]), 2), rot=round(ang, 1), w=round(float(s[0] + CELL), 2), d=round(float(s[1] + CELL), 2), h=round(float(np.percentile(up, 85)), 2), z=round(b, 2), material=MAT_NAME[int(np.bincount(m).argmax())], area=round(float(a), 2), _k=(sl, k)))
    return out


def compare(H, F, M):
    """Match finds and model: each find gets what the model has at its place, each thing of the model whether the lidar saw it."""
    on = np.zeros(H.roof.shape, int)
    for j, t in enumerate(M): sl, k = t["_k"]; on[sl][k] = j + 1
    for t in F:
        g = np.linspace(-.5, .5, 7); a = np.radians(t["rot"]); R = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]); q = np.array([t["x"], t["y"]]) + np.stack(np.meshgrid(g * max(t["w"], .8), g * max(t["d"], .8)), -1).reshape(-1, 2) @ R; c = np.clip(((q - H.lo) / CELL).astype(int), 0, (H.nx - 1, H.ny - 1)); v = on[c[:, 0], c[:, 1]]; share = float((v > 0).mean())
        if share > .12: m = M[int(np.bincount(v[v > 0]).argmax()) - 1]; t["in_model"] = f"{m['material']} {m['w']:g} x {m['d']:g} x {m['h']:g}"; t["covered"] = round(share, 2)
        else: t["in_model"] = None
    for t in M:
        sl, k = t["_k"]; f = np.zeros(H.roof.shape, bool); f[sl][k] = True; p = H.over & nd.binary_dilation(f, iterations=1)[H.cell]; n = int(p.sum()); hi = int((p & (H.up > max(.3, .45 * t["h"]))).sum()); t["points"], t["high"] = n, hi
        t["seen"] = "yes" if hi >= max(1, .25 * n) else "no points here" if n < 2 else "no: the lidar shows bare roof"


def roofs(H):
    """Height and slope of the model's roofs against the lidar, one entry per plane, and its parapets."""
    out = []; C = H.G.reshape(H.nx, H.ny, 2)
    for w, f, n in facets(H):
        if n[2] < .3 * np.linalg.norm(n): continue
        B = H.base[w]; sm = float(np.degrees(np.arccos(np.clip(n[2] / np.linalg.norm(n), -1, 1)))); c = C[w][f].mean(0); i = _in(H, w, nd.binary_erosion(f, iterations=2)); d = (H.z - H.b)[i]; i, d = i[np.abs(d) < 3], d[np.abs(d) < 3]; z = float(np.median(B[f]))
        e = dict(x=round(float(c[0]), 1), y=round(float(c[1]), 1), area=round(float(f.sum() * CELL ** 2)), z=round(z, 2), slope=round(sm, 1), material=MAT_NAME[int(H.mat[H.ib[w][f][0]])], points=len(i))
        if len(i) >= 6:
            m = float(np.median(d)); s = np.abs(d - m) < .3; e["lidar_minus_model"] = round(m, 2); e["bare"] = round(float(s.mean()), 2)
            if s.sum() >= 14 and np.ptp(H.w[i[s]], 0).min() > 2: g = np.linalg.lstsq(np.c_[H.w[i[s]], np.ones(s.sum())], d[s], rcond=None)[0]; e["slope_lidar"] = round(float(np.degrees(np.arctan(np.hypot(*(g[:2] - n[:2] / n[2]))))), 1)
        g_ = nd.binary_erosion(f, iterations=3)
        if g_.sum() * CELL ** 2 > 25 and sm < 60:  # what the roof is made of, by its colour
            v, sunny, near = roof_colour(H, C[w][g_], (B - H.g[w])[g_], n, sm < 3); j = H.ib[w][f][0]; own = _albedo()[H.mat[j]] * (1 + (float(H.tint[j]) - 128) / 640); L = np.array([.21, .72, .07]); e.update(colour=_srgb(v), model_colour=_srgb(own), brighter=round(float(v @ L / (own @ L)), 2), sunny=round(sunny, 2), looks_like=[f"{r} {t}" for r, t in near])
        if sm < 3:  # parapet: what rises round a flat roof and falls again outside
            R = H.roof[w]; grow = lambda k: nd.binary_dilation(f, iterations=k); ring = grow(5) & ~f & R & (B > z + .1) & (B < z + 2.2); wall = (B > z + 2.2) & grow(9) & ~grow(6)
            if ring.sum() * CELL ** 2 > 1.5 and ring.sum() > wall.sum(): h = H.z[_in(H, w, ring)] - z; h = h[(h > .15) & (h < 2.4)]; e["parapet"] = round(float(np.percentile(B[ring], 60) - z), 2); e["parapet_lidar"] = round(float(np.percentile(h, 70)), 2) if len(h) > 4 else None
        out.append(e)
    return sorted(out, key=lambda e: -e["area"])


# ---------------------------------------------------------------------------------------------- pictures
def _frame(H, x0, x1, y0, y1, ppm): W, h = int(round((x1 - x0) * ppm)), int(round((y1 - y0) * ppm)); X, Y = np.meshgrid(x0 + (np.arange(W) + .5) / ppm, y1 - (np.arange(h) + .5) / ppm); return np.c_[X.ravel(), Y.ravel()], W, h


def _grid(im, x0, y1, ppm, dark=False):
    """Lines every 5 m with their numbers."""
    h, w = im.shape[:2]; o = im.copy(); col = (255, 255, 255)
    for v in range(int(np.ceil(x0 / 5)), int((x0 + w / ppm) // 5) + 1): x = int((v * 5 - x0) * ppm); cv2.line(o, (x, 0), (x, h), col, 1)
    for v in range(int(np.ceil((y1 - h / ppm) / 5)), int(y1 // 5) + 1): y = int((y1 - v * 5) * ppm); cv2.line(o, (0, y), (w, y), col, 1)
    im = cv2.addWeighted(im, .72, o, .28, 0); s = .42
    for v in range(int(np.ceil(x0 / 5)), int((x0 + w / ppm) // 5) + 1): [_text(im, str(v * 5), (int((v * 5 - x0) * ppm) + 2, y), s) for y in (34, h - 4)]
    for v in range(int(np.ceil((y1 - h / ppm) / 5)), int(y1 // 5) + 1): [_text(im, str(v * 5), (x, int((y1 - v * 5) * ppm) - 3), s) for x in (2, w - 28)]
    return im


def _text(im, t, p, s=.45, c=(255, 255, 255)): cv2.putText(im, t, p, 0, s, (0, 0, 0), 3, cv2.LINE_AA); cv2.putText(im, t, p, 0, s, c, 1, cv2.LINE_AA)


def _corners(t): a = np.radians(t["rot"]); R = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]); w, d = t["w"] / 2, t["d"] / 2; return np.array([t["x"], t["y"]]) + np.array([(-w, -d), (w, -d), (w, d), (-w, d)]) @ R


def pictures(H, F, M, out, window=None):
    lo, hi = H.lo - .5, H.hi + .5; L = hi - lo; big = L.max(); tiles = [("", *lo, *hi)] if window is None else [("_window", *window)]
    if big > 62 and window is None: nx, ny = max(1, int(np.ceil(L[0] / 50))), max(1, int(np.ceil(L[1] / 50))); s = L / (nx, ny); tiles += [(f"_{j * nx + i + 1}", lo[0] + i * s[0] - 1, hi[1] - (j + 1) * s[1] - 1, lo[0] + (i + 1) * s[0] + 1, hi[1] - j * s[1] + 1) for j in range(ny) for i in range(nx)]
    up = np.where(H.roof, H.base, H.g) - H.g; east = H.R @ (LEAN(*H.o), 0); info = []; alb = _albedo()
    for name, x0, y0, x1, y1 in tiles:
        if name:
            c = ((np.array([[x0, y0], [x1, y1]]) - H.lo) / CELL).astype(int).clip(0, (H.nx, H.ny))
            if window is None and H.roof[c[0, 0]:c[1, 0], c[0, 1]:c[1, 1]].sum() * CELL ** 2 < 40: continue
        ppm = min(1600 / max(x1 - x0, y1 - y0), 60); q, W, h = _frame(H, x0, x1, y0, y1, ppm); c = ((q - H.lo) / CELL).astype(int); c = np.clip(c, 0, (H.nx - 1, H.ny - 1)); air = H.photo(q, up[c[:, 0], c[:, 1]])[:, :3].reshape(h, W, 3); on = air[H.roof[c[:, 0], c[:, 1]].reshape(h, W)]; med = float(np.median(on[:, 1])) if len(on) else 128; air = (255 * (air.astype(np.float32) / 255) ** float(np.clip(np.log(.46) / np.log(np.clip(med / 255, .02, .97)), .55, 2.2))).astype(np.uint8); px = lambda p: np.round((np.asarray(p) - (x0, y1)) * (ppm, -ppm)).astype(int)
        # model: colours of the materials, sun and shadows
        k = 2; q2, W2, h2 = _frame(H, x0, x1, y0, y1, ppm / k); z, i = H.cast(q2, None); hit = i >= 0; n = H.n[np.maximum(i, 0)]; s = np.r_[SUN[:2] @ H.R.T, SUN[2]]; lit = np.clip(n @ s, 0, 1); p = np.c_[q2, np.nan_to_num(z)][hit] + n[hit] * .02; r, _ = H._r[None]; lit[hit] *= r.cast(p, s)[1] < 0; tone = 1 + (H.tint[np.maximum(i, 0)].astype(float) - 128) / 128 * .2; C = alb[H.mat[np.maximum(i, 0)]] * (tone * (.26 + .72 * lit))[:, None]; C = np.where(hit[:, None], C, (.10, .14, .06)); C = (np.clip(C, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)[:, ::-1].reshape(h2, W2, 3); mod = cv2.resize(C, (W, h), interpolation=cv2.INTER_LINEAR)
        # lidar: points over a dim relief of the model
        g = cv2.cvtColor((mod * .34).astype(np.uint8), cv2.COLOR_BGR2GRAY); lid = cv2.cvtColor(g, cv2.COLOR_GRAY2BGR); e = np.flatnonzero(H.over & (H.w[:, 0] > x0) & (H.w[:, 0] < x1) & (H.w[:, 1] > y0) & (H.w[:, 1] < y1)); e = e[np.argsort(H.up[e])]; col = cv2.applyColorMap(np.uint8(np.clip((H.up[e] + 1) / 6, 0, 1) * 255)[:, None], cv2.COLORMAP_TURBO)[:, 0]; pp = px(H.w[e])
        for (u, v), cc in zip(pp, col): cv2.circle(lid, (int(u), int(v)), max(1, int(ppm * .13)), tuple(map(int, cc)), -1, cv2.LINE_AA)
        L_, _ = nd.label(H.on, np.ones((3, 3))); mask = cv2.resize((H.on.T[::-1]).astype(np.uint8), None, fx=CELL * ppm, fy=CELL * ppm, interpolation=cv2.INTER_NEAREST); cs, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE); off = px((H.lo[0], H.lo[1] + H.ny * CELL)); fnd = air.copy()
        for cc in cs: cv2.drawContours(lid, [cc + off], -1, (255, 255, 255), 1, cv2.LINE_AA)
        for t in M:
            if t["seen"].startswith("no:"): cv2.polylines(fnd, [px(_corners(t))], True, (255, 120, 40), 1, cv2.LINE_AA)
        for t in F:
            if t["sure"] < .3 and t["source"] == "lidar": continue
            cc = (60, 210, 60) if t["in_model"] else (40, 40, 255) if t["source"] == "lidar" else (0, 220, 255); cv2.polylines(fnd, [px(_corners(t))], True, cc, 2 if t["source"] == "lidar" else 1, cv2.LINE_AA)
            if t["h"] > 1.2: cv2.polylines(fnd, [px(_corners(t) + east * t["h"])], True, tuple(int(v * .6 + 70) for v in cc), 1, cv2.LINE_AA)  # where the photograph shows its top
            if t["source"] == "lidar" or name or big <= 62: _text(fnd, str(t["id"]), tuple(int(v) for v in px(_corners(t)[2]) + (2, -2)), .42, cc)
        P = {"air": air, "found": fnd, "lidar": lid, "model": mod}; P = {k_: _grid(v, x0, y1, ppm) for k_, v in P.items()}; sh_ = H.R @ -SUN[:2] / np.hypot(*SUN[:2]); o_ = np.array([W - 78, h - 96]); r_ = 34
        for d_, cc, tt in ((east / np.hypot(*east), (255, 255, 255), "E: tops lean"), (sh_, (0, 200, 255), "shadows")):  # which way things lean and throw their shadow in the photograph
            for v in (P["air"], P["found"]): e_ = np.round(o_ + d_ * (r_, -r_)).astype(int); cv2.arrowedLine(v, tuple(map(int, o_)), tuple(map(int, e_)), (0, 0, 0), 4, cv2.LINE_AA, tipLength=.3); cv2.arrowedLine(v, tuple(map(int, o_)), tuple(map(int, e_)), cc, 2, cv2.LINE_AA, tipLength=.3); _text(v, tt, (int(np.clip(e_[0] - 40, 2, W - 95)), int(e_[1] + (14 if e_[1] > o_[1] else -6))), .4, cc)
        for k_, v in P.items(): cv2.imwrite(os.path.join(out, f"{k_}{name}.jpg"), v, [1, 90])
        f = min(1, 1000 / max(W, h)); R = [cv2.resize(v, None, fx=f, fy=f, interpolation=cv2.INTER_AREA) for v in P.values()]; [(cv2.rectangle(v, (0, 0), (v.shape[1], 21), (0, 0, 0), -1), _text(v, t_, (6, 15), .45, (0, 255, 255))) for v, t_ in zip(R, ("photograph 2025", "finds: red not in the model, green there, yellow only a spot in the photograph; blue: only in the model", "lidar 2018, height above the model: blue -1 m, green +2, red +5", "model"))]
        sh = np.vstack([np.hstack(R[:2]), np.hstack(R[2:])]) if W >= h * .8 else np.hstack(R); cv2.imwrite(os.path.join(out, f"sheet{name}.jpg"), sh, [1, 88]); info.append(dict(name=name or "all", x=[round(x0, 1), round(x1, 1)], y=[round(y0, 1), round(y1, 1)]))
    return info


def one(slug, draw=True, window=None):
    t0 = time.time(); H = House(slug)
    if not H.roof.any(): return dict(slug=slug, found=0, new=0, spots=0, only=0, roof=[], skin=[], s=round(time.time() - t0, 1), H=H, F=[], M=[])  # a fountain, a footbridge
    F = finds(H); F += spots(H, F); M = model_things(H); compare(H, F, M); F.sort(key=lambda t: (t["source"] != "lidar", -t["sure"] * (t["w"] * t["d"] + t["h"]))); [t.update(id=i + 1) for i, t in enumerate(F)]; R = roofs(H); out = os.path.join(OUT, slug); os.makedirs(out, exist_ok=True)
    tiles = pictures(H, F, M, out, window) if draw else []
    if window: return dict(slug=slug, found=0, new=0, spots=0, only=0, roof=[], skin=[], s=round(time.time() - t0, 1))
    pub = lambda t: {k: v for k, v in t.items() if k[0] != "_"}; key = ("id", "kind", "sure", "x", "y", "rot", "w", "d", "h", "z", "top", "points", "in_model", "covered", "source", "bright", "contrast", "rgb", "why"); F_ = [{k: t[k] for k in key if k in t} for t in F]
    J = dict(slug=slug, frame="metres in the frame of the script: x right along the front, y into the building, z height above the datum; h above the roof", points_per_m2=round(H.density, 2), tiles=tiles, roofs=R, things=F_, only_in_model=[pub(t) for t in M if t["seen"] != "yes"], model_things=len(M))
    with open(os.path.join(out, "things.json"), "w", encoding="utf8", newline="\n") as f:  # one thing per line
        row = lambda v: json.dumps(v, ensure_ascii=False); f.write("{\n" + ",\n".join(f' {row(k)}: ' + ("[\n  " + ",\n  ".join(map(row, v)) + "\n ]" if isinstance(v, list) and v else row(v)) for k, v in J.items()) + "\n}\n")
    good = [t for t in F if t["source"] == "lidar" and t["sure"] >= .5]; return dict(slug=slug, found=len(good), new=sum(t["in_model"] is None for t in good), spots=sum(t["source"] == "air" for t in F), only=sum(t["seen"].startswith("no:") for t in M), roof=[r for r in R if abs(r.get("lidar_minus_model", 0)) > .2 and r["area"] > 15][:3], skin=[r for r in R if r["area"] > 40 and r["slope"] < 3 and r.get("sunny", 0) > .4 and not shaded(r["colour"]) and not .62 < r["brighter"] < 1.6][:3], s=round(time.time() - t0, 1), H=H, F=F, M=M)


def heights(slug, x0, y0, x1, y1, rot=0.0, step=.5):
    """The highest first return in every square of a window as numbers above the roof that is most common there; with rot the window is turned about its first corner."""
    H = House(slug); a = np.radians(rot); q = (H.w - (x0, y0)) @ np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]).T; n, m = int(round((x1 - x0) / step)), int(round((y1 - y0) / step)); i, j = (q[:, 0] // step).astype(int), (q[:, 1] // step).astype(int); k = H.first & (i >= 0) & (j >= 0) & (i < n) & (j < m); z = H.z[k]; b = np.round(z / .1).astype(int)
    if not k.any(): return "no points there"
    z0 = float(np.median(z[b == np.bincount(b - b.min()).argmax() + b.min()])); G = np.full((m, n), np.nan)
    for u, v, h in sorted(zip(i[k], j[k], z), key=lambda t: t[2]): G[v, u] = h - z0
    f = "along" if rot else "x"; return f"heights above z = {z0:.2f}, squares of {step:g} m" + (f"; distances along and across from ({x0:g}, {y0:g}), turned by {rot:g} degrees" if rot else "") + "\n" + " " * 6 + "".join(f"{(0 if rot else x0) + (u + .5) * step:6.1f}" for u in range(n)) + "".join(f"\n{(0 if rot else y0) + (v + .5) * step:6.1f}" + "".join("     ." if np.isnan(h) else f"{h:6.1f}" for h in G[v]) for v in range(m - 1, -1, -1))


def skins(slug, x0, y0, x1, y1):
    """The planes of the roof inside a window, what the model has them made of, and what the photograph says: one line each, largest first."""
    H = House(slug); q = H.G; k = (q[:, 0] > x0) & (q[:, 0] < x1) & (q[:, 1] > y0) & (q[:, 1] < y1) & (H.i0.ravel() >= 0); q, i, z = q[k], H.i0.ravel()[k], H.top.ravel()[k]; up = z - H.g.ravel()[k]; n = H.n[i]; flat = n[:, 2] > .9986; out = []
    _, g = np.unique(np.c_[H.mat[i], np.round(n * 12), np.where(flat, np.round(z / .5), 0)].astype(int), axis=0, return_inverse=True); g = g.reshape(-1)
    for j in range(g.max() + 1 if len(g) else 0):
        s = g == j; area = s.sum() * CELL ** 2; m = np.median(n[s], 0)
        if area < 1.2 or m[2] < .3 or np.median(up[s]) < 2: continue
        v, sunny, near = roof_colour(H, q[s], up[s], m / np.linalg.norm(m), bool(flat[s][0])); c = q[s][np.argmin(np.hypot(*(q[s] - np.median(q[s], 0)).T))]
        out.append((area, f"({c[0]:.1f}, {c[1]:.1f}) {area:.0f} m2 at z {np.median(z[s]):.2f}, model {MAT_NAME[int(H.mat[i][s][0])]} {int(np.median(H.tint[i][s]))} | photograph {'/'.join(map(str, _srgb(v)))}" + (", bluish: it lies in the shade, the colour is worth nothing" if shaded(_srgb(v)) else f", only {sunny:.0%} of it in the sun" if sunny < .6 else "") + ", like " + ", ".join(f"{r} {t}" for r, t in near)))
    return "roofing here: middle, area, height, what the model has, colour in the photograph, materials (with their tint) that come nearest\n" + "\n".join("  " + t for _, t in sorted(out, reverse=True)[:12])


def report(r): return f"{r['slug'][:44]:44s} {r['found']:3d} things, {r['new']:3d} not in the model, {r['only']:2d} only in the model, {r['spots']:2d} spots" + "".join(f"; roof at ({e['x']:g}, {e['y']:g}) is {e['lidar_minus_model']:+.2f} m off" for e in r["roof"]) + "".join(f"; roofing at ({e['x']:g}, {e['y']:g}) is {'darker' if e['brighter'] < 1 else 'brighter'} in the photograph, like {e['looks_like'][0]}" for e in r["skin"]) + f"  {r['s']} s"


def _job(slug):
    try: r = one(slug); return report(r)
    except Exception as e:
        import traceback; return f"{slug}: FAILED {type(e).__name__}: {e} " + traceback.format_exc().splitlines()[-3].strip()


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("slugs", nargs="*"); a.add_argument("--all", action="store_true"); a.add_argument("--jobs", type=int, default=1); a.add_argument("--test", action="store_true"); a.add_argument("--nopics", action="store_true"); a.add_argument("--window", type=float, nargs=4, metavar=("X0", "Y0", "X1", "Y1"), help="only a part of one building, larger: sheet_window.jpg"); a.add_argument("--heights", action="store_true", help="print the lidar heights in the window as a table"); a.add_argument("--rot", type=float, default=0, help="turn the table of heights"); g = a.parse_args()
    S = g.slugs + ([q["slug"] for q in listing()] if g.all else [])
    if not S: sys.exit(__doc__)
    if g.window and g.heights: print(heights(S[0], *g.window, rot=g.rot)); sys.exit()  # numbers only
    if g.window: one(S[0], True, g.window); print(os.path.join(OUT, S[0], "sheet_window.jpg")); print(skins(S[0], *g.window)); sys.exit()
    if g.test:
        T = np.zeros(4, int)
        for s in S:
            r = one(s, not g.nopics); M = [t for t in r["M"] if t["area"] > .8 and t["h"] > .6]; F = [t for t in r["F"] if t["source"] == "lidar" and t["sure"] >= .5]; miss = [t for t in M if not any(f["in_model"] and np.hypot(f["x"] - t["x"], f["y"] - t["y"]) < max(t["w"], t["d"], f["w"]) / 2 + .8 for f in F)]; false = [f for f in F if f["in_model"] is None]; T += (len(M), len(miss), len(F), len(false)); print(report(r))
            print(f"   {len(miss)} of {len(M)} things of the model not found:", [(t["material"], t["x"], t["y"], t["w"], t["d"], t["h"], t["seen"]) for t in miss][:12]); print(f"   {len(false)} of {len(F)} finds without a counterpart:", [(f["id"], f["kind"], f["x"], f["y"], f["w"], f["d"], f["h"], f["points"], f["sure"]) for f in false][:16])
        print(f"together: missed {T[1]} of {T[0]} ({100 * T[1] / max(T[0], 1):.0f} %), without a counterpart {T[3]} of {T[2]} ({100 * T[3] / max(T[2], 1):.0f} %)"); sys.exit()
    if g.jobs > 1:
        from multiprocessing import Pool
        with Pool(g.jobs) as p: [print(v, flush=True) for v in p.imap_unordered(_job, S)]
    else: [print(_job(s), flush=True) for s in S]
