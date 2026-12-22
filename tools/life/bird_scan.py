"""Turns the scan of a study skin or a posed bird into two small pictures over (place along the body, angle around it): how thick the bird is and what colour it has.
A living bird is then built from those (bird_build.py), so its proportions and its plumage are measured and only its posture is ours.  python -I bird_scan.py <name> <in.glb> <out.npz>"""
import sys, numpy as np, trimesh

def cloud(path, n=2_400_000, seed=1):
    """Points on the surface with linear colour and normal."""
    s = trimesh.load(path, process=False); rng = np.random.default_rng(seed); P, C, N = [], [], []; gs = s.dump() if isinstance(s, trimesh.Scene) else [s]; areas = [g.area for g in gs]
    for g, a in zip(gs, areas):
        m = max(1, int(n * a / sum(areas))); fi = rng.choice(len(g.faces), m, p=g.area_faces / g.area_faces.sum()); r = np.sqrt(rng.random(m)); t = rng.random(m); b = np.stack([1 - r, r * (1 - t), r * t], 1); tri = g.faces[fi]; P.append((g.vertices[tri] * b[..., None]).sum(1)); N.append(g.face_normals[fi])
        v = g.visual; img = None
        if hasattr(v, 'uv') and v.uv is not None:
            mat = v.material; img = getattr(mat, 'baseColorTexture', None) or getattr(mat, 'image', None)
        if img is not None:
            im = np.asarray(img.convert('RGB'), float) / 255; uv = (v.uv[tri] * b[..., None]).sum(1); h, w = im.shape[:2]; x = np.clip((uv[:, 0] % 1) * w, 0, w - 1).astype(int); y = np.clip((1 - uv[:, 1] % 1) * h, 0, h - 1).astype(int); c = im[y, x]
        else: c = np.full((m, 3), .5)
        C.append(np.where(c < .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4))
    return np.vstack(P), np.vstack(C), np.vstack(N)

if __name__ == '__main__':
    P, C, N = cloud(sys.argv[2]); np.savez_compressed(sys.argv[3], p=P.astype(np.float32), c=C.astype(np.float32), n=N.astype(np.float32)); print(sys.argv[1], len(P), 'min', P.min(0).round(3), 'max', P.max(0).round(3))
