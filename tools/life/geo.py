"""Mesh helpers shared by the animal builders: simplification through meshoptimizer, UV unwrapping through Blender, skin weights by diffusion."""
import numpy as np, os, subprocess, tempfile, struct
HERE = os.path.dirname(os.path.abspath(__file__))

def simplify(v, f, target, error=1.0, attr=None, weight=None, lock=None, border=False):
    """Returns (vertices kept, faces, index of the kept vertices)."""
    v = np.asarray(v, np.float32); f = np.asarray(f, np.uint32); a = np.zeros((len(v), 0), np.float32) if attr is None else np.asarray(attr, np.float32); w = np.zeros(0, np.float32) if attr is None else np.asarray(weight, np.float32)
    if lock is not None and a.shape[1] == 0: a = np.zeros((len(v), 1), np.float32); w = np.zeros(1, np.float32)
    d = tempfile.mkdtemp(prefix='life-'); i, o = os.path.join(d, 'i'), os.path.join(d, 'o'); L = b'' if lock is None else np.asarray(lock, np.uint8).tobytes(); head = 20 + 4 + w.nbytes + v.nbytes + a.nbytes + len(L); L += b'\0' * (-head % 4)
    with open(i, 'wb') as h: h.write(struct.pack('<5If', len(v), f.size, a.shape[1], int(target), (1 if border else 0) | (2 if lock is not None else 0), error) + w.tobytes() + v.tobytes() + a.tobytes() + L + f.tobytes())
    r = subprocess.run(['node', os.path.join(HERE, 'simplify.mjs'), i, o], capture_output=True, text=True)
    if r.returncode: raise RuntimeError(r.stderr)
    g = np.fromfile(o, np.uint32).reshape(-1, 3).astype(int); os.remove(i); os.remove(o); os.rmdir(d); print(r.stdout.strip()); keep, inv = np.unique(g, return_inverse=True); return v[keep].astype(float), inv.reshape(-1, 3), keep

def mirror(v, f, tol=1e-3):
    """Joins a left half (x >= 0) with its mirror image along x = 0; returns v, f, partner index."""
    mid = np.abs(v[:, 0]) < tol; f = f[~mid[f].all(1)]; n = len(v); m = np.arange(n); m[~mid] = n + np.arange((~mid).sum()); vv = np.vstack([v, v[~mid] * (-1, 1, 1)]); vv[:n][mid, 0] = 0; ff = np.vstack([f, m[f[:, ::-1]]])
    p = np.empty(len(vv), int); p[:n] = m; p[m] = np.arange(n); return vv, ff, p

def vertex_normals(v, f):
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]; fn = np.cross(b - a, c - a); n = np.zeros_like(v)
    for i in range(3): np.add.at(n, f[:, i], fn)
    return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-20)

def laplacian(v, f):
    """Cotangent Laplacian (positive) and lumped areas."""
    import scipy.sparse as sp
    n = len(v); I, Jj, W = [], [], []; area = np.zeros(n)
    for k in range(3):
        i, j, o = f[:, (k + 1) % 3], f[:, (k + 2) % 3], f[:, k]; a, b = v[i] - v[o], v[j] - v[o]; cr = np.linalg.norm(np.cross(a, b), axis=1) + 1e-12; ct = np.clip((a * b).sum(1) / cr, 0.02, 50) * .5; I += [i, j]; Jj += [j, i]; W += [ct, ct]; np.add.at(area, f[:, k], cr / 6)
    A = sp.coo_matrix((np.concatenate(W), (np.concatenate(I), np.concatenate(Jj))), (n, n)).tocsr(); return sp.diags(np.asarray(A.sum(1)).ravel()) - A, area

def diffuse(v, f, w, reach):
    """Smooths per-vertex values over the surface; reach = length scale (scalar or per vertex)."""
    import scipy.sparse as sp, scipy.sparse.linalg as sl
    L, a = laplacian(v, f); r = np.broadcast_to(np.asarray(reach, float), (len(v),)); M = sp.diags(a / (r * r)); s = sl.splu((M + L).tocsc()); return s.solve(M @ w)

def away_from(v, f, source, time=40.0):
    """Heat method: distance over the surface from a source vertex and the unit direction that leads away from it, per vertex."""
    import scipy.sparse as sp, scipy.sparse.linalg as sl
    L, a = laplacian(v, f); h = np.linalg.norm(v[f[:, 0]] - v[f[:, 1]], axis=1).mean(); d0 = np.zeros(len(v)); d0[source] = 1; u = sl.spsolve((sp.diags(a) + time * h * h * L).tocsc(), d0)
    A, B, C = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]; n = np.cross(B - A, C - A); ar = np.linalg.norm(n, axis=1, keepdims=True); nn = n / (ar + 1e-12); ed = [C - B, A - C, B - A]; g = sum(u[f[:, k]][:, None] * np.cross(nn, ed[k]) for k in range(3)); X = -g / (np.linalg.norm(g, axis=1, keepdims=True) + 1e-30); div = np.zeros(len(v))
    for k in range(3):  # integrated divergence with cotangent weights
        i, j, o = f[:, k], f[:, (k + 1) % 3], f[:, (k + 2) % 3]; e1, e2 = v[j] - v[i], v[o] - v[i]; c2 = ((v[i] - v[o]) * (v[j] - v[o])).sum(1) / (ar[:, 0] + 1e-12); c1 = ((v[i] - v[j]) * (v[o] - v[j])).sum(1) / (ar[:, 0] + 1e-12); np.add.at(div, i, .5 * (c2 * (e1 * X).sum(1) + c1 * (e2 * X).sum(1)))
    phi = sl.spsolve((L + sp.diags(np.full(len(v), 1e-9))).tocsc(), -div); phi -= phi[source]; F = np.zeros_like(v)
    for k in range(3): np.add.at(F, f[:, k], X * ar)
    return phi, F / (np.linalg.norm(F, axis=1, keepdims=True) + 1e-12)

def edges(f):
    """Unique edges and the two faces beside each (-1 at a border)."""
    e = np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); s = np.sort(e, 1); u, inv = np.unique(s, axis=0, return_inverse=True); inv = inv.ravel(); t = np.tile(np.arange(len(f)), 3); nb = -np.ones((len(u), 2), int)
    for k, (i, ff) in enumerate(zip(inv, t)): nb[i, 0 if nb[i, 0] < 0 else 1] = ff
    return u, nb

def unwrap(v, f, seams, method='MINIMUM_STRETCH', iterations=200):
    """UV per face corner (len(f), 3, 2) with Blender; seams = vertex pairs."""
    import bpy, bmesh
    bpy.ops.wm.read_factory_settings(use_empty=True); me = bpy.data.meshes.new('m'); me.from_pydata([tuple(p) for p in v], [], [tuple(int(i) for i in t) for t in f]); ob = bpy.data.objects.new('m', me); bpy.context.scene.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    s = {tuple(sorted((int(a), int(b)))) for a, b in seams}
    for e in me.edges: e.use_seam = tuple(sorted(e.vertices)) in s
    me.uv_layers.new(name='uv'); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    try: bpy.ops.uv.unwrap(method=method, fill_holes=True, correct_aspect=False, margin=.001, iterations=iterations, no_flip=True)
    except TypeError: bpy.ops.uv.unwrap(method='ANGLE_BASED', margin=.001)
    bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT'); u = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get('uv', u); return u.reshape(-1, 3, 2)
