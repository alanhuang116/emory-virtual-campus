"""A person seen from farther away (levels of detail 2 and 3): one closed skin round body, clothes and hair, with a small picture of its own.

  python -I -X utf8 far.py [id …] [--jobs N] [--debug]

Simplifying the detailed mesh below about 2000 triangles tears its texture (it consists of many islands) and leaves holes where hair cards were.
So the figure is wrapped instead: all its surfaces are sampled, the envelope of the samples is meshed and simplified, unrolled into
a few simple charts (front and back of head, body, arms, legs), and colour, relief and material are painted onto them from the samples.
Reads people/<id>/ (build_people.py), writes people/<id>/far.bin and far_color.png, far_normal.png, far_data.png; encode.mjs packs them.
"""
import json, os, subprocess, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2
import numpy as np
from common import *

SIZE = 256                 # texels of the picture
TARGETS = [620, 230]       # triangles of level 2 and 3
H, R, WIDE, DOOR = 0.006, 0.010, 0.026, 0.024   # voxel, and how far outside the surface the envelope is taken: gaps narrower than 2 R close; the same for hair, and for cracks in the body
GROUP = np.array([0 if b in ('Neck', 'Head', 'Jaw', 'Lid', 'REye', 'LEye') else 1 if b in ('Pelvis', 'Spine', 'Spine1', 'Spine2') or b.endswith('Clavicle') else (2 if b[0] == 'L' else 3) if any(b.endswith(x) for x in ('UpperArm', 'Forearm', 'Hand', '1', '2')) else (4 if b[0] == 'L' else 5) for b in BONES])
DENSITY = [1.75, 1.0, 1.0, 1.0, 0.92, 0.92]   # texels per metre, relative: faces are what one looks at
SIMPLIFIER = os.path.join(HERE, 'simplify.mjs')


def spread(J):
    """Bone matrices (38, 3, 4) of a pose with arms and legs away from the body, so that the envelope does not glue them together."""
    def rz(a): c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
    turn = {'L UpperArm': rz(np.radians(22)), 'R UpperArm': rz(-np.radians(22)), 'L Thigh': rz(np.radians(9)), 'R Thigh': rz(-np.radians(9))}
    D, P, M = np.zeros((38, 3, 3)), np.zeros((38, 3)), np.zeros((38, 3, 4))
    for b, u in enumerate(PARENT):
        r = turn.get(BONES[b], np.eye(3)); D[b] = r if u < 0 else D[u] @ r; P[b] = J[b] if u < 0 else P[u] + D[u] @ (J[b] - J[u])
        M[b, :, :3] = D[b]; M[b, :, 3] = P[b] - D[b] @ J[b]
    return M


def blend(M, jo, we):
    """Blended matrices (n, 3, 4) of vertices with joints (n, k) and weights (n, k) that add up to one."""
    return np.einsum('nk,nkij->nij', we, M[jo])


def pick(im, uv):
    """Bilinear samples of a float image at uv (0 … 1, first row at 0)."""
    h, w = im.shape[:2]; return cv2.remap(im, (uv[:, 0] * w - 0.5).astype(np.float32).reshape(-1, 1), (uv[:, 1] * h - 0.5).astype(np.float32).reshape(-1, 1), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).reshape(len(uv), -1)


def remap(im, uv):   # cv2.remap allows at most 32767 rows
    return np.concatenate([pick(im, uv[i:i + 30000]) for i in range(0, len(uv), 30000)]) if len(uv) else np.zeros((0, im.shape[2]))


def scatter(P, T, step):
    """Even samples on triangles: triangle number and barycentric coordinates."""
    e1, e2 = P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]; long = np.sqrt(np.maximum(np.maximum((e1 ** 2).sum(1), (e2 ** 2).sum(1)), ((e2 - e1) ** 2).sum(1)))
    n = np.clip(np.ceil(long / step).astype(int), 1, 60); tri, bary = [], []
    for k in np.unique(n):
        i, j = np.meshgrid(np.arange(k), np.arange(k), indexing='ij'); up = i + j < k; a = np.stack([i[up] + 1 / 3, j[up] + 1 / 3], 1); dn = i + j < k - 1; b = np.stack([i[dn] + 2 / 3, j[dn] + 2 / 3], 1); c = np.concatenate([a, b]) / k; c = np.column_stack([1 - c.sum(1), c])
        t = np.nonzero(n == k)[0]; tri.append(np.repeat(t, len(c))); bary.append(np.tile(c, (len(t), 1)))
    return np.concatenate(tri), np.concatenate(bary)


def envelope(S, soft):
    """Closed mesh round the samples, pulled back onto them; `soft` ones (hair) are ironed out. Returns vertices, triangles, outward normals, and which samples are visible from outside."""
    from scipy import ndimage
    from scipy.spatial import cKDTree
    from skimage.measure import marching_cubes
    lo = S.min(0) - R - 4 * H; dims = np.ceil((S.max(0) + R + 4 * H - lo) / H).astype(int) + 1; g = np.ones(dims, bool); ix = np.round((S - lo) / H).astype(int); g[tuple(ix.T)] = False; core = np.zeros(dims, bool)
    if soft.sum() > 500:   # hair is locks with air between them: closed with a wider radius first, or its inside would count as surface
        q = ix[soft]; pad = int(np.ceil(WIDE / H)) + 2; a, b = np.maximum(q.min(0) - pad, 0), np.minimum(q.max(0) + pad + 1, dims); box = tuple(slice(i, j) for i, j in zip(a, b)); e = np.pad(np.ones(b - a, bool), 1, constant_values=True); e[tuple((q - a + 1).T)] = False
        o = ix[((ix >= a) & (ix < b)).all(1)] - a + 1; o = o[ndimage.distance_transform_edt(e, sampling=H)[tuple(o.T)] < 0.045]; e[tuple(o.T)] = False   # with the cheeks and the neck it hangs over
        lab, _ = ndimage.label(ndimage.distance_transform_edt(e, sampling=H) >= WIDE); core[box] = (ndimage.distance_transform_edt(lab != lab[0, 0, 0], sampling=H) > WIDE + 0.5 * H)[1:-1, 1:-1, 1:-1]
    d = ndimage.distance_transform_edt(g & ~core, sampling=H); tree = cKDTree(S); near = np.argwhere(np.abs(d - R) < 1.8 * H); dn = tree.query(near * H + lo, workers=2)[0]
    if core.any(): dn = np.minimum(dn, ndimage.distance_transform_edt(~core, sampling=H)[tuple(near.T)])
    d[tuple(near.T)] = dn   # exact where the surface will be
    lab, _ = ndimage.label(d >= DOOR); out = lab == lab[0, 0, 0]; free = d >= R; out |= free & (ndimage.distance_transform_edt(~out, sampling=H) < DOOR - R + 1.5 * H)   # through cracks narrower than 2 DOOR nobody gets inside: bodies are hollow
    f = np.where(out, d, np.minimum(d, R - 1e-4)); f[free & ~out] = 0
    V, F, _, _ = marching_cubes(f.astype(np.float32), R, spacing=(H,) * 3); V = V + lo
    c, k = mesh_parts(F, len(V)); big = np.bincount(c, minlength=k); keep = big[c] > max(400, 0.02 * len(V)); F = F[keep[F].all(1)]
    _, nn = tree.query(V, k=6, workers=2); g1 = np.stack(np.gradient(ndimage.gaussian_filter(np.minimum(f, 3 * R).astype(np.float32), 0.8)), -1); N = np.stack([ndimage.map_coordinates(g1[..., i], ((V - lo) / H).T, order=1) for i in range(3)], 1); N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
    for _ in range(2): N = smooth_normals(V, F, N)
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); flip = (fn * N[F].mean(1)).sum(1) < 0
    if flip.mean() > 0.5: F = F[:, ::-1]
    depth = ndimage.distance_transform_edt(~out, sampling=H)[tuple(ix.T)]; V = V - N * (R - 0.0015); k = soft[nn].mean(1)   # curls would use up the triangles the body needs
    if (k > 0.5).sum() > 200:
        keep = V.copy(); e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); deg = np.maximum(np.bincount(e[:, 0], minlength=len(V)), 1)[:, None]; m = np.clip(k * 2 - 0.7, 0, 1)[:, None]
        for _ in range(40): a = np.zeros_like(V); [np.add.at(a, (e[:, 0], i), V[e[:, 1], i]) for i in range(3)]; V += (a / deg - V) * 0.6 * m
        for _ in range(3): fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]) * (1 if (np.cross(keep[F[:, 1]] - keep[F[:, 0]], keep[F[:, 2]] - keep[F[:, 0]]) * N[F].mean(1)).sum() > 0 else -1); N2 = np.zeros_like(N); [np.add.at(N2, F[:, i], fn) for i in range(3)]; N2 /= np.maximum(np.linalg.norm(N2, axis=1), 1e-12)[:, None]; N = N * (1 - m) + N2 * m; N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
        V += N * m * np.clip(((keep - V) * N).sum(1), 0, 0.02).mean() * 1.2   # and back out to the volume it had
    return V, F.copy(), N, depth < R + 1.6 * H


def mesh_parts(F, n):
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]]]); k, c = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)), directed=False); return c, k


def smooth_normals(V, F, N):
    A = N.copy() * 0.5
    for a, b in ((0, 1), (1, 2), (2, 0)): np.add.at(A, F[:, a], N[F[:, b]]); np.add.at(A, F[:, b], N[F[:, a]])
    return A / np.maximum(np.linalg.norm(A, axis=1), 1e-9)[:, None]


def simplify(pos, attr, weights, index, targets, flags, chain=False, error=1.0):
    with tempfile.TemporaryDirectory(prefix='ch_far_') as d:
        a, b = os.path.join(d, 'in.bin'), os.path.join(d, 'out.bin'); save_pack(a, {'weights': list(weights), 'targets': list(targets), 'flags': flags, 'chain': chain, 'error': error}, {'pos': pos.astype('<f4'), 'attr': attr.astype('<f4'), 'index': index.astype('<u4')})
        subprocess.run(['node', SIMPLIFIER, a, b], check=True, cwd=ROOT); h, o = load_pack(b); return [o[f't{i}'].astype(int) for i in range(len(targets))], h['errors']


def charts(V, N, F, bones):
    """Which chart a triangle belongs to: part of the body × front or back, with ragged borders smoothed away."""
    part = GROUP[bones[F]]; part = np.array([np.bincount(p, minlength=6).argmax() for p in part]); fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); area = np.linalg.norm(fn, axis=1) + 1e-12; fn /= area[:, None]
    n = fn * 0.6 + N[F].mean(1) * 0.4; edges = {}
    for t, f in enumerate(F):
        for k in range(3): edges.setdefault(tuple(sorted((f[k], f[(k + 1) % 3]))), []).append(t)
    pairs = np.array([p for p in edges.values() if len(p) == 2]); length = np.array([np.linalg.norm(V[e[0]] - V[e[1]]) for e, p in edges.items() if len(p) == 2])
    def vote(label, own, k, rounds):
        for _ in range(rounds):
            s = own.copy()
            for a, b in ((0, 1), (1, 0)): np.add.at(s, (pairs[:, a], label[pairs[:, b]]), k * length)
            new = s.argmax(1)
            if (new == label).all(): break
            label = new
        return label
    size = np.sqrt(area); own = np.zeros((len(F), 6)); own[np.arange(len(F)), part] = size * 1.2; part = vote(part, own, 1.0, 12)
    side = (n[:, 2] < 0).astype(int); own = np.zeros((len(F), 2)); own[:, 0] = size * (0.5 + 0.9 * n[:, 2]); own[:, 1] = size * (0.5 - 0.9 * n[:, 2]); side = vote(side, own, 0.8, 20)
    lab = part * 2 + side
    for _ in range(3):   # separate pieces; crumbs join the neighbour they share most border with
        same = pairs[lab[pairs[:, 0]] == lab[pairs[:, 1]]]; _, c = _components(same, len(F)); big = np.bincount(c, weights=area); small = big[c] < 0.004
        if not small.any(): break
        s = np.zeros((len(F), 12))
        for a, b in ((0, 1), (1, 0)): np.add.at(s, (pairs[:, a], lab[pairs[:, b]]), length * (c[pairs[:, 0]] != c[pairs[:, 1]]) * ~small[pairs[:, b]])
        tot = np.zeros((c.max() + 1, 12)); np.add.at(tot, c, s); lab = np.where(small & (tot[c].max(1) > 0), tot[c].argmax(1), lab)
    same = pairs[lab[pairs[:, 0]] == lab[pairs[:, 1]]]; _, c = _components(same, len(F)); return c, lab // 2


def _components(pairs, n):
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    return connected_components(coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(n, n)), directed=False)


def unroll(V, F, chart):
    """Flatten every chart with little distortion (Blender's angle-based unwrapping): per-corner coordinates in metres."""
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True); me = bpy.data.meshes.new('far'); me.from_pydata(V.tolist(), [], F.tolist()); me.update(); ob = bpy.data.objects.new('far', me); bpy.context.scene.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    by = {}
    for t, f in enumerate(F):
        for k in range(3): by.setdefault(tuple(sorted((int(f[k]), int(f[(k + 1) % 3])))), []).append(chart[t])
    for e in me.edges: c = by.get(tuple(sorted(e.vertices)), []); e.use_seam = bool(len(c) != 2 or c[0] != c[1])
    me.uv_layers.new(name='uv'); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.unwrap(method='ANGLE_BASED', fill_holes=False, correct_aspect=False, margin=0.0); bpy.ops.object.mode_set(mode='OBJECT')
    uv = np.zeros(len(me.loops) * 2); me.uv_layers['uv'].data.foreach_get('uv', uv); uv = uv.reshape(-1, 3, 2); tri = np.zeros(len(me.polygons) * 3, int); me.polygons.foreach_get('vertices', tri); tri = tri.reshape(-1, 3)
    if len(tri) != len(F) or not (tri == F).all(): raise RuntimeError('Blender changed the triangles')
    a3 = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1); q = uv.copy(); d1, d2 = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]; a2 = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]; bad = 0
    for c in np.unique(chart):
        s = chart == c
        if np.abs(a2[s]).sum() < 1e-12 or (np.sign(a2[s]) * np.abs(a2[s])).sum() ** 2 < 0.9 * np.abs(a2[s]).sum() ** 2 or overlap(uv[s]) > 0.03:   # folded over: look at it from the side it faces instead
            n = np.cross(V[F[s, 1]] - V[F[s, 0]], V[F[s, 2]] - V[F[s, 0]]).sum(0); n /= np.linalg.norm(n); u = np.cross([0, 1.0, 0] if abs(n[1]) < 0.9 else [0, 0, 1.0], n); u /= np.linalg.norm(u); w = np.cross(n, u); p = V[F[s]]; uv[s] = np.stack([p @ u, p @ w], -1); bad += 1; continue
        uv[s] *= np.sqrt(a3[s].sum() / np.abs(a2[s]).sum())
    return uv, bad


def overlap(t, n=160):
    q = t - t.reshape(-1, 2).min(0); q = q / q.max() * (n - 2); im = np.zeros((n, n), np.float32); one = np.zeros((n, n), np.uint8); each = 0
    for k in q: one[:] = 0; cv2.fillConvexPoly(one, np.round(k * 16).astype(np.int32), 1, shift=4, lineType=8); m = cv2.erode(one, np.ones((3, 3), np.uint8)); im += m; each += int(m.sum())
    return 0.0 if not each else float(np.maximum(im - 1, 0).sum()) / each


def upright(t):
    """Turn a chart so that it fills its box well."""
    (_, _), (w, h), a = cv2.minAreaRect(t.reshape(-1, 2).astype(np.float32)); a = np.radians(a); c, s = np.cos(a), np.sin(a); return t @ np.array([[c, -s], [s, c]])


def raster(uv, size):
    """Triangle number (−1: none) and barycentric coordinates of every texel, triangles made slightly larger so that borders are covered."""
    import numba as nb
    global _raster
    if '_raster' not in globals():
        @nb.njit(fastmath=True, cache=False)
        def _raster(uv, size):
            tri = np.full((size, size), -1, np.int32); bc = np.zeros((size, size, 3)); best = np.full((size, size), -1e9)
            for t in range(len(uv)):
                ax, ay, bx, by, cx, cy = uv[t, 0, 0], uv[t, 0, 1], uv[t, 1, 0], uv[t, 1, 1], uv[t, 2, 0], uv[t, 2, 1]; d = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
                if abs(d) < 1e-9: continue
                la = np.hypot(cx - bx, cy - by) / abs(d); lb = np.hypot(cx - ax, cy - ay) / abs(d); lc = np.hypot(bx - ax, by - ay) / abs(d)
                x0, x1 = max(0, int(min(ax, bx, cx)) - 2), min(size - 1, int(max(ax, bx, cx)) + 2); y0, y1 = max(0, int(min(ay, by, cy)) - 2), min(size - 1, int(max(ay, by, cy)) + 2)
                for y in range(y0, y1 + 1):
                    for x in range(x0, x1 + 1):
                        px, py = x + 0.5, y + 0.5; v = ((px - ax) * (cy - ay) - (cx - ax) * (py - ay)) / d; w = ((bx - ax) * (py - ay) - (px - ax) * (by - ay)) / d; u = 1 - v - w; o = min(u / la, v / lb, w / lc)   # distance to the nearest edge in texels, negative outside
                        if o > -1.0 and o > best[y, x]: best[y, x] = o; tri[y, x] = t; bc[y, x, 0] = u; bc[y, x, 1] = v; bc[y, x, 2] = w
            return tri, bc
    return _raster(uv.astype(np.float64) * size, size)


def far(pid, first=None, debug=False):
    from scipy.spatial import cKDTree
    t0 = time.time(); D = os.path.join(WORK, 'people', pid); h, m = load_pack(os.path.join(D, 'mesh.bin')); J = np.array(ANIM.h['joints'][h['gender']]); M = spread(J)
    jo, we = m['joints'].astype(int), m['weights'].astype(float); we /= np.maximum(we.sum(1), 1)[:, None]; B = blend(M, jo, we); pos = np.einsum('nij,nj->ni', B[:, :, :3], m['pos'].astype(float)) + B[:, :, 3]; nrm = np.einsum('nij,nj->ni', B[:, :, :3], m['nrm'].astype(float)); nrm /= np.maximum(np.linalg.norm(nrm, axis=1), 1e-9)[:, None]
    uv, ao, slot, kind = m['uv'].astype(float), m['ao'] / 255.0, m['slot'].astype(int), m['kind'].astype(int)

    # --- samples of everything one can see ---------------------------------------------------------------------------------------------------
    rd = lambda n, s: cv2.resize(cv2.imread(os.path.join(D, n + '.png'), cv2.IMREAD_UNCHANGED).astype(np.float32) / 255, (s, s), interpolation=cv2.INTER_AREA)
    col = cv2.resize(srgb2lin(cv2.imread(os.path.join(D, 'color.png'))[..., ::-1].astype(np.float32) / 255).astype(np.float32), (768, 768), interpolation=cv2.INTER_AREA); dat = rd('data', 768)[..., ::-1].copy(); nmap = rd('normal', 768)[..., ::-1].copy()
    T = m['opaque'].astype(int); T = T[kind[T[:, 0]] != KIND_MOUTH]; tr, bc = scatter(pos, T, 0.0032); q = T[tr]; mix = lambda a: (a[q] * bc.reshape(-1, 3, *([1] * (a.ndim - 1)))).sum(1)
    s = {'p': mix(pos), 'n': mix(nrm), 'ao': mix(ao), 'slot': slot[q[:, 0]], 'kind': kind[q[:, 0]], 'v': q[np.arange(len(q)), bc.argmax(1)]}; u = mix(uv); s['c'] = remap(col, u); dd = remap(dat, u); s['rough'], s['dyed'], s['skin'] = dd.T
    eye = s['kind'] == 2; s['c'][eye] **= 1.32; s['rough'][eye] = 0.3; s['dyed'][eye] = 0; s['skin'][eye] = 0
    e1, e2, d1, d2 = pos[T[:, 1]] - pos[T[:, 0]], pos[T[:, 2]] - pos[T[:, 0]], uv[T[:, 1]] - uv[T[:, 0]], uv[T[:, 2]] - uv[T[:, 0]]; g = np.cross(e1, e2); gg = np.maximum((g ** 2).sum(1), 1e-20)[:, None]; a, b = np.cross(e2, g) / gg, np.cross(g, e1) / gg   # gradients of the texture coordinates over the triangle: the frame the shader uses
    tu, tv = d1[:, :1] * a + d2[:, :1] * b, d1[:, 1:] * a + d2[:, 1:] * b; k = np.maximum(np.maximum(np.linalg.norm(tu, axis=1), np.linalg.norm(tv, axis=1)), 1e-9)[:, None]; tu /= k; tv /= k
    nn = remap(nmap, u)[:, :2] * 2 - 1; nn[eye] = 0; s['d'] = tu[tr] * nn[:, :1] + tv[tr] * nn[:, 1:] + s['n'] * np.sqrt(np.clip(1 - (nn ** 2).sum(1), 0, 1))[:, None]
    if len(m['cards']):
        T2 = m['cards'].astype(int); T2 = T2[kind[T2[:, 0]] != KIND_LASH]; tr, bc = scatter(pos, T2, 0.004); q = T2[tr]; hair = rd('hair', 768); a4 = cv2.resize(cv2.imread(os.path.join(D, 'hair.png'), cv2.IMREAD_UNCHANGED).astype(np.float32) / 255, (768, 768), interpolation=cv2.INTER_AREA)[..., 3]; lin = srgb2lin(hair[..., 2::-1]).astype(np.float32); u = mix(uv); al = remap(a4[..., None].copy(), u)[:, 0]; ok = al > 0.4; q, bc, u = q[ok], bc[ok], u[ok]
        glass = kind[q[:, 0]] == 8; c = {'p': mix(pos), 'n': mix(nrm), 'ao': mix(ao), 'slot': slot[q[:, 0]], 'kind': kind[q[:, 0]], 'v': q[np.arange(len(q)), bc.argmax(1)], 'c': remap(lin, u), 'rough': np.full(len(q), 0.6), 'dyed': np.where(glass, 0.0, 1.0), 'skin': np.zeros(len(q)), 'd': np.zeros((len(q), 3))}
        s = {n: np.concatenate([s[n], c[n]]) for n in s}
    S = s['p']

    # --- wrap, simplify --------------------------------------------------------------------------------------------------------------------
    V, F, N, seen = envelope(S, s['kind'] >= 6); vis = np.nonzero(seen)[0]; tree = cKDTree(S[vis]); _, nn = tree.query(V, workers=2); near = s['v'][vis[nn]]; dye = s['dyed'][vis[nn]] > 0.5; sl = np.where(dye, s['slot'][vis[nn]], 0)
    dom = jo[near, we[near].argmax(1)]; W = np.zeros((len(V), 38)); np.add.at(W, (np.arange(len(V))[:, None].repeat(4, 1), jo[near]), we[near])
    bend = np.stack([W[:, [BI[x + y] for y in ys]].sum(1) for x in ('L ', 'R ') for ys in (('Calf', 'Foot', 'Toe'), ('Foot', 'Toe'), ('Thigh', 'Calf', 'Foot', 'Toe'), ('Forearm', 'Hand', 'Thumb1', 'Thumb2', 'Index1', 'Index2', 'Mid1', 'Mid2'), ('Hand', 'Thumb1', 'Thumb2', 'Index1', 'Index2', 'Mid1', 'Mid2'))] + [W[:, [BI[x] for x in ('Head', 'Jaw', 'Lid', 'REye', 'LEye')]].sum(1)], 1)   # where it bends, vertices are needed
    onehot = np.stack([sl == k for k in range(1, 6)], 1).astype(float); headY = J[BI['Head'], 1] - 0.03; Q = V.copy(); t = np.clip((V[:, 1] - headY) / 0.08, 0, 1); t = t * t * (3 - 2 * t); k = 1 + 0.75 * t; Q[:, 0] *= k; Q[:, 2] *= k; Q[:, 1] = np.where(t > 0, headY + (V[:, 1] - headY) * k, V[:, 1])
    attr = np.concatenate([N, onehot, bend], 1); wts = [0.16] * 3 + [0.16] * 5 + [0.10] * bend.shape[1]; (F2,), err = simplify(Q, attr, wts, F, TARGETS[:1], [['Prune', 'RegularizeLight']])
    use, F2 = np.unique(F2, return_inverse=True); F2 = F2.reshape(-1, 3); V2, N2, dom2 = V[use], N[use], dom[use]

    # --- unroll, pack ------------------------------------------------------------------------------------------------------------------------
    chart, part = charts(V2, N2, F2, dom2); q, bad = unroll(V2, F2, chart); polys, dens = [], []; ids = np.unique(chart)
    for c in ids: i = chart == c; dens.append(DENSITY[np.bincount(part[i]).argmax()]); polys.append(upright(q[i]) * 130 * dens[-1])
    scale, place = pack(polys, SIZE, 1, 1, 0.4, 2.5, 12); uv2 = np.zeros((len(F2), 3, 2))
    for c, p, (r, x, y, w, hh) in zip(ids, polys, place): z = p * scale; z = z - z.reshape(-1, 2).min(0); uv2[chart == c] = (rot_pts(z, r, w, hh) + [x, y] + 0.5) / SIZE

    # --- vertices split along the seams; level 3 from level 2 --------------------------------------------------------------------------------
    key = np.concatenate([F2.reshape(-1, 1), np.round(uv2.reshape(-1, 2) * 65536)], 1); _, fi, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1, 3); vi = F2.ravel()[fi]; uvv = uv2.reshape(-1, 2)[fi]
    a3 = np.concatenate([N[use][vi], uvv * 1.0, bend[use][vi], onehot[use][vi]], 1); (F3,), err3 = simplify(Q[use][vi], a3, [0.12] * 3 + [0.6] * 2 + [0.08] * bend.shape[1] + [0.1] * 5, inv, TARGETS[1:], [['Prune']])

    # --- what the vertices are bound to, in the resting pose ------------------------------------------------------------------------------------
    pv = V2[vi]; dist, nn = tree.query(pv, k=24, workers=2); w = np.exp(-((dist - dist[:, :1]) / 0.012) ** 2) * (dist < dist[:, :1] + 0.03); src = s['v'][vis[nn]]; W = np.zeros((len(pv), 38))
    for k in range(nn.shape[1]):
        for l in range(4): np.add.at(W, (np.arange(len(pv)), jo[src[:, k], l]), w[:, k] * we[src[:, k], l])
    W[:, BI['Head']] += W[:, [BI[x] for x in ('Jaw', 'Lid', 'REye', 'LEye')]].sum(1); W[:, [BI[x] for x in ('Jaw', 'Lid', 'REye', 'LEye')]] = 0; W /= W.sum(1)[:, None]; top = np.argsort(-W, 1)[:, :4]; tw = np.take_along_axis(W, top, 1); tw[tw < 0.02] = 0; tw /= tw.sum(1)[:, None]
    q8 = np.floor(tw * 255 + 1e-6).astype(int); q8[:, 0] += 255 - q8.sum(1); B = blend(M, top, q8 / 255.0); inv3 = np.linalg.inv(B[:, :, :3]); rest = np.einsum('nij,nj->ni', inv3, pv - B[:, :, 3]); aov = (s['ao'][vis[nn]] * w).sum(1) / w.sum(1)
    n = N2[vi]; sn = (s['n'][vis[nn]] * (w * (s['kind'][vis[nn]] < 6))[..., None]).sum(1); n = n + 1.2 * sn / np.maximum(np.linalg.norm(sn, axis=1), 1e-9)[:, None] * ((sn * n).sum(1) > 0)[:, None]; n /= np.linalg.norm(n, axis=1)[:, None]; nr = np.einsum('nij,nj->ni', inv3, n); nr /= np.linalg.norm(nr, axis=1)[:, None]

    # --- paint -----------------------------------------------------------------------------------------------------------------------------------
    tri, bc = raster(uvv[inv], SIZE); on = tri >= 0; ti, bb = tri[on], bc[on]; p = (pv[inv[ti]] * bb[..., None]).sum(1); vn = (n[inv[ti]] * bb[..., None]).sum(1); vn /= np.linalg.norm(vn, axis=1)[:, None]
    texel = 1 / (130 * scale * np.array(dens))[np.searchsorted(ids, chart[ti])]; rims = s['kind'][vis] == 8; tree1, vis1 = (cKDTree(S[vis[~rims]]), vis[~rims]) if rims.any() else (tree, vis)   # rims of glasses are thinner than a texel: they do not hide the face behind them
    dist, nn = tree1.query(p + vn * 0.004, k=20, workers=2); j = vis1[nn]; off = S[j] - p[:, None]; along = (off * vn[:, None]).sum(-1); lat = np.sqrt(np.maximum((off ** 2).sum(-1) - along ** 2, 0)); lat0 = lat.min(1, keepdims=True)
    w = np.exp(-((lat - lat0) / (0.55 * texel[:, None])) ** 2) * np.exp(-np.maximum(along.max(1, keepdims=True) - along, 0) / 0.004) * np.where((s['n'][j] * vn[:, None]).sum(-1) > -0.1, 1, np.where(s['kind'][j] >= 6, 1, 0.02)) + 1e-9; w /= w.sum(1, keepdims=True)
    sj, dj = s['slot'][j], s['dyed'][j]; votes = np.zeros((len(F2), 6)); own = np.stack([(w * dj * (sj == k)).sum(1) for k in range(6)], 1); own[:, 0] = 0; np.add.at(votes, ti, own); cover = np.bincount(ti, minlength=len(F2)); tslot = np.where(votes.max(1) > 0.06 * np.maximum(cover, 1), votes.argmax(1), 0)
    hairy = np.bincount(ti, weights=(w * (sj == 4) * (dj > 0.5)).sum(1), minlength=len(F2)) > 0.12 * cover; shoe = np.bincount(ti, weights=(w * (s['kind'][j] == 5)).sum(1), minlength=len(F2)) > 0.5 * cover; bare = np.bincount(ti, weights=(w * s['skin'][j]).sum(1), minlength=len(F2)) > 0.6 * cover; tkind = np.where(hairy, 4, np.where(shoe, 5, np.where(bare, 1, 0))); tslot = np.where(hairy, 4, tslot)
    c = s['c'][j].copy(); other = (sj != tslot[ti][:, None]) & (dj > 0.3)
    for k, name in enumerate(('top', 'bottom', 'shoes', 'hair', 'accent'), 1):   # cloth of another colour group than the triangle's: painted as it looks in the first outfit, and left alone by the dye
        sel = other & (sj == k)
        if sel.any(): c[sel] = worn(c[sel], dj[sel], h['tints'].get(name), (first or {}).get(name), name == 'hair')
    own = (w * ~other).sum(1); near = np.zeros((SIZE, SIZE, 2), np.float32); near[on, 0], near[on, 1] = own, 1; near = cv2.blur(near, (3, 3))[on]; mine = np.where(own > 0.999, True, np.where(own < 0.001, False, near[:, 0] >= 0.5 * near[:, 1]))
    w = np.where(other == mine[:, None], 0, w); w /= w.sum(1, keepdims=True)   # one or the other, as most of the texels round it: a mixture would be dyed as neither of them
    stray = np.zeros((SIZE, SIZE), np.uint8); stray[on] = ~mine; _, lab, stat, _ = cv2.connectedComponentsWithStats(stray, connectivity=8); stray = (stray > 0) & (stat[lab, cv2.CC_STAT_AREA] < 12)   # a few texels of the other cloth along a hem: they become like their neighbours
    dj = np.where(other, 0, dj); C = (c * w[..., None]).sum(1); rough, dyed, skin = [(x * w).sum(1) for x in (s['rough'][j], dj, s['skin'][j])]
    if rims.any():   # they darken a texel by the part of it that they cover (samples 4 mm apart, front and back)
        g = vis[rims]; r = 0.8 * texel; d8, n8 = cKDTree(S[g]).query(p, k=min(64, len(g)), workers=2); off = S[g][np.minimum(n8, len(g) - 1)] - p[:, None]; along = (off * vn[:, None]).sum(-1); lat = np.sqrt(np.maximum((off ** 2).sum(-1) - along ** 2, 0)); near8 = (lat < r[:, None]) & (np.abs(along) < 0.03) & (s['n'][g][np.minimum(n8, len(g) - 1)] * vn[:, None]).sum(-1).__gt__(0)
        cov = np.clip(near8.sum(1) * 0.004 ** 2 * 0.64 / (np.pi * r ** 2), 0, 0.8); C = C * (1 - cov[:, None]) + s['c'][g].mean(0) * cov[:, None]; dyed *= 1 - cov; skin *= 1 - cov
    d = (s['d'][j] * w[..., None]).sum(1); d /= np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]; none = (np.abs(s['d'][j]).sum(-1) < 1e-6).mean(1) > 0.4; G, U = pv[inv], uvv[inv]; e1, e2, d1, d2 = G[:, 1] - G[:, 0], G[:, 2] - G[:, 0], U[:, 1] - U[:, 0], U[:, 2] - U[:, 0]; g = np.cross(e1, e2); gg = np.maximum((g ** 2).sum(1), 1e-20)[:, None]; a, b = np.cross(e2, g) / gg, np.cross(g, e1) / gg
    tu, tv = d1[:, :1] * a + d2[:, :1] * b, d1[:, 1:] * a + d2[:, 1:] * b; tu /= np.maximum(np.linalg.norm(tu, axis=1), 1e-9)[:, None]; tv /= np.maximum(np.linalg.norm(tv, axis=1), 1e-9)[:, None]; nx, ny = (d * tu[ti]).sum(1), (d * tv[ti]).sum(1); facing = (d * vn).sum(1); bad_n = none | (facing < 0.3); nx[bad_n] = ny[bad_n] = 0; nx, ny = np.clip(nx, -0.75, 0.75), np.clip(ny, -0.75, 0.75)
    fill = lambda v, k: _fill(v, on & ~stray, k); im = lambda x: cv2.cvtColor(np.clip(x * 255 + 0.5, 0, 255).astype(np.uint8), cv2.COLOR_RGB2BGR); full = np.zeros((SIZE, SIZE, 9), np.float32); full[on] = np.column_stack([C, rough, dyed, skin, nx * 0.5 + 0.5, ny * 0.5 + 0.5, np.ones(len(nx))]); full = fill(full, 9)
    cv2.imwrite(os.path.join(D, 'far_color.png'), im(lin2srgb(full[..., :3]))); cv2.imwrite(os.path.join(D, 'far_data.png'), im(full[..., 3:6])); cv2.imwrite(os.path.join(D, 'far_normal.png'), im(full[..., 6:9]))

    # --- one slot and one material per triangle: split the vertices once more --------------------------------------------------------------------
    s3, k3 = level_labels(F3, inv, uvv, tslot, tkind); allT = np.concatenate([inv, F3]); L = np.concatenate([np.stack([tslot, tkind], 1), np.stack([s3, k3], 1)]); key = np.column_stack([allT.ravel(), L.repeat(3, 0)]); uq, ix = np.unique(key, axis=0, return_inverse=True); ix = ix.reshape(-1, 3); o = uq[:, 0]
    save_pack(os.path.join(D, 'far.bin'), {'id': pid, 'size': SIZE}, {'pos': rest[o].astype('<f4'), 'nrm': nr[o].astype('<f4'), 'uv': uvv[o].astype('<f4'), 'joints': top[o].astype('u1'), 'weights': q8[o].astype('u1'), 'ao': np.clip(aov[o] * 255, 0, 255).astype('u1'), 'slot': uq[:, 1].astype('u1'), 'kind': uq[:, 2].astype('u1'), 'lod2': ix[:len(inv)].astype('<u4'), 'lod3': ix[len(inv):].astype('<u4')})
    print(f'{pid}: {len(S)} samples, {len(F)} triangles round them → {len(F2)} / {len(F3)}, {len(o)} vertices, {len(ids)} charts ({bad} flat), {130 * scale:.0f} texels/m, cover {on.mean():.2f}, error {err[0] * 1000:.0f} / {err3[0] * 1000:.0f} mm, {time.time() - t0:.1f} s', flush=True)


KIND_MOUTH, KIND_LASH = 3, 7


def worn(c, m, tint, hexa, hair):
    """The shader's dye, for colours painted once and for all."""
    if tint is None or (hexa is None and not hair and 'stored' not in tint): return c
    want = srgb2lin(np.array([int(hexa[i:i + 2], 16) for i in (1, 3, 5)]) / 255) if hexa else np.array(tint['mean'], float); l = c @ [0.2126, 0.7152, 0.0722]; k = l / max(tint.get('stored', tint['lum']), 1e-4); t = np.clip((k - 2.6) / 1.8, 0, 1); t = (t * t * (3 - 2 * t))[:, None]
    return c * (1 - m[:, None]) + ((want * np.minimum(k, 2.6)[:, None]) * (1 - t) + np.minimum(l, 0.5)[:, None] * t) * m[:, None]


def level_labels(F3, F2, uv, slot, kind):
    """A coarser triangle is what most of the finer ones under it are."""
    import numba as nb
    lab = slot * 16 + kind; t2, _ = raster(uv[F2], SIZE); t3, _ = raster(uv[F3], SIZE); on = (t2 >= 0) & (t3 >= 0); v = np.zeros((len(F3), 128)); np.add.at(v, (t3[on], lab[t2[on]]), 1); r = v.argmax(1); empty = v.sum(1) == 0
    if empty.any(): c2 = uv[F2].mean(1); r[empty] = lab[np.argmin(((uv[F3[empty]].mean(1)[:, None] - c2[None]) ** 2).sum(-1), 1)]
    return r // 16, r % 16


def _fill(v, on, k):
    from scipy import ndimage
    i = ndimage.distance_transform_edt(~on, return_distances=False, return_indices=True); return v[i[0], i[1]].reshape(SIZE, SIZE, k)


def _init():
    global ANIM
    ANIM = Anim(os.environ.get('CH_ANIM'))
    if sys.platform == 'win32':
        import ctypes
        ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)   # below normal: others work on this machine too


def _one(a):
    try: far(*a); return None
    except Exception as e:
        import traceback
        traceback.print_exc(); return f'{a[0]}: {e}'


def main():
    ap = __import__('argparse').ArgumentParser(); ap.add_argument('ids', nargs='*'); ap.add_argument('--jobs', type=int, default=4); a = ap.parse_args()
    cast = {p['id']: p for p in people()}; ids = a.ids or [i for i in cast if os.path.exists(os.path.join(WORK, 'people', i, 'mesh.bin'))]; jobs = [(i, {**cast[i].get('base', {}), **(cast[i].get('outfits') or [{}])[0]}) for i in ids]
    if len(ids) == 1 or a.jobs == 1: _init(); bad = [_one(j) for j in jobs]
    else:
        from multiprocessing import Pool
        with Pool(min(a.jobs, len(ids)), _init) as p: bad = list(p.imap_unordered(_one, jobs))
    bad = [b for b in bad if b]
    if bad: print('\n'.join(['FAILED', *bad])); sys.exit(1)


if __name__ == '__main__': main()
