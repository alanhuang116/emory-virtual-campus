"""Rocketbox animation FBX -> world rotations and positions per bone and frame (.cache/work/characters/anim/<clip>.npz).

  python -I -X utf8 dump_anims.py m_walk_neutral f_walk_neutral …      (no names = every downloaded clip that is not dumped yet)

Same frame as dump_avatars.py: metres, Y up, facing +Z. 30 frames per second.
"""
import os, sys, glob, time, contextlib, io
import numpy as np
import bpy
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
SRC = os.path.join(ROOT, '.cache/raw/rocketbox/Animations'); OUT = os.path.join(ROOT, '.cache/work/characters/anim')
C = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1]], float)


def dump(name, path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with contextlib.redirect_stdout(io.StringIO()): bpy.ops.import_scene.fbx(filepath=path)
    arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    bones = [arm.name] + [b.name for b in arm.data.bones if 'Nub' not in b.name]
    act = arm.animation_data.action; f0, f1 = (int(round(x)) for x in act.frame_range)
    sc = bpy.context.scene; M = np.empty((f1 - f0 + 1, len(bones), 4, 4))
    pb = [arm.pose.bones[b] for b in bones[1:]]
    for f in range(f0, f1 + 1):
        sc.frame_set(f); A = C @ np.array(arm.matrix_world); M[f - f0, 0] = A
        for i, b in enumerate(pb): M[f - f0, i + 1] = A @ np.array(b.matrix)
    R = M[..., :3, :3] / np.linalg.norm(M[..., :3, :3], axis=-2, keepdims=True)
    os.makedirs(OUT, exist_ok=True)
    np.savez_compressed(os.path.join(OUT, name + '.npz'), bones=np.array(bones), R=R.astype(np.float32), P=M[..., :3, 3].astype(np.float32), fps=30)
    p = M[:, 1, :3, 3]
    print(f'{name}: {len(M)} frames {len(M) / 30:.2f}s pelvis y {p[:, 1].min():.3f}..{p[:, 1].max():.3f} travel {(p[-1] - p[0]).round(3)}', flush=True)


names = sys.argv[1:]
files = {os.path.basename(p)[:-len('.max.fbx')]: p for p in glob.glob(SRC + '/*/*.fbx')}
if not names: names = [n for n in sorted(files) if not os.path.exists(os.path.join(OUT, n + '.npz'))]
for n in names: dump(n, files[n])
