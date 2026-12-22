"""Rocketbox FBX -> plain arrays (.cache/work/characters/mesh/<name>.npz).

  python -I -X utf8 dump_avatars.py Male_Adult_20 Female_Adult_08 …

Coordinates are converted to the game's frame: metres, Y up, the person faces +Z, feet at y = 0.
Per triangle corner we keep position index, normal, uv; per vertex up to 8 bone weights; per bone the bind matrix.
Shape keys of the *_facial.fbx file (visemes, blinks, smiles) are stored as sparse offsets when it exists.
"""
import os, sys, glob, time
import numpy as np
import bpy
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
SRC = os.path.join(ROOT, '.cache/raw/rocketbox/Avatars'); OUT = os.path.join(ROOT, '.cache/work/characters/mesh')
# Blender (x, y, z) z-up facing -y  ->  game (x, z, -y) y-up facing +z
C = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1]], float)


def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=path, use_anim=False, ignore_leaf_bones=False)
    arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    return arm, meshes


def dump(name):
    d = glob.glob(os.path.join(SRC, '*', name))[0]
    arm, meshes = load(os.path.join(d, 'Export', name + '.fbx'))
    assert len(meshes) == 1, [m.name for m in meshes]
    o = meshes[0]; me = o.data; me.calc_loop_triangles()
    nv, nt = len(me.vertices), len(me.loop_triangles)
    M = C @ np.array(o.matrix_world)
    co = np.empty(nv * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    pos = co @ M[:3, :3].T + M[:3, 3]
    tl = np.empty(nt * 3, np.int32); me.loop_triangles.foreach_get('loops', tl); tl = tl.reshape(-1, 3)
    tv = np.empty(nt * 3, np.int32); me.loop_triangles.foreach_get('vertices', tv); tv = tv.reshape(-1, 3)
    tm = np.empty(nt, np.int32); me.loop_triangles.foreach_get('material_index', tm)
    nl = len(me.loops)
    cn = np.empty(nl * 3); me.corner_normals.foreach_get('vector', cn); N = np.linalg.inv(M[:3, :3]).T
    cn = cn.reshape(-1, 3) @ N.T; cn /= np.maximum(np.linalg.norm(cn, axis=1, keepdims=True), 1e-9)
    uv = np.empty(nl * 2); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    if np.linalg.det(M[:3, :3]) < 0: tl = tl[:, ::-1]; tv = tv[:, ::-1]
    bones = [arm.name] + [b.name for b in arm.data.bones]; idx = {b: i for i, b in enumerate(bones)}
    parent = [-1] + [idx[b.parent.name] if b.parent else 0 for b in arm.data.bones]
    A = np.array(arm.matrix_world)
    bind = np.array([C @ A] + [C @ A @ np.array(b.matrix_local) for b in arm.data.bones])
    # drop the centimetre scale: keep rigid matrices
    for m in bind: m[:3, :3] /= np.linalg.norm(m[:3, :3], axis=0, keepdims=True)
    vg = {g.index: idx[g.name] for g in o.vertex_groups if g.name in idx}
    W = np.zeros((nv, 8), np.float32); J = np.zeros((nv, 8), np.int32)
    for v in me.vertices:
        g = sorted(((x.weight, vg[x.group]) for x in v.groups if x.group in vg and x.weight > 1e-4), reverse=True)[:8]
        s = sum(w for w, _ in g) or 1
        for k, (w, j) in enumerate(g): W[v.index, k] = w / s; J[v.index, k] = j
    mats = [m.name for m in me.materials]
    extra = {}
    f2 = os.path.join(d, 'Export', name + '_facial.fbx')
    if os.path.exists(f2):
        try:
            _, ms = load(f2); o2 = ms[0]; me2 = o2.data; M2 = C @ np.array(o2.matrix_world)
            if me2.shape_keys and len(me2.vertices) == nv:
                kb = me2.shape_keys.key_blocks; base = np.empty(nv * 3); kb[0].data.foreach_get('co', base)
                chk = base.reshape(-1, 3) @ M2[:3, :3].T + M2[:3, 3]
                err = np.abs(chk - pos).max()
                names = []; D = []
                for k in kb[1:]:
                    c = np.empty(nv * 3); k.data.foreach_get('co', c); d3 = (c - base).reshape(-1, 3) @ M2[:3, :3].T
                    if np.abs(d3).max() > 1e-5: names.append(k.name); D.append(d3.astype(np.float32))
                if err < 1e-3: extra = dict(morph_names=np.array(names), morphs=np.array(D, np.float32))
                else: print('  facial mesh differs', err)
            else: print('  facial mesh: vertex count differs or no keys', len(me2.vertices), nv)
        except Exception as e: print('  facial import failed', e)
    os.makedirs(OUT, exist_ok=True)
    np.savez_compressed(os.path.join(OUT, name + '.npz'), pos=pos.astype(np.float32), tri_v=tv, tri_mat=tm, nrm=cn[tl].astype(np.float32), uv=uv[tl].astype(np.float32),
                        J=J, W=W, bones=np.array(bones), parent=np.array(parent), bind=bind, mats=np.array(mats), **extra)
    print(f'{name}: {nv} verts {nt} tris, height {pos[:, 1].max():.3f}, y0 {pos[:, 1].min():.4f}, mats', {m: int((tm == i).sum()) for i, m in enumerate(mats)}, 'morphs', len(extra.get('morph_names', [])))


for n in sys.argv[1:]:
    t = time.time(); dump(n); print(f'   {time.time() - t:.1f}s')
