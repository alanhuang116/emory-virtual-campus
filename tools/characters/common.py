"""Shared helpers for the character tools: paths, the reduced skeleton, UV islands, atlas packing, a tiny binary container."""
import glob, json, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
RAW = os.path.join(ROOT, '.cache', 'raw', 'rocketbox')
WORK = os.path.join(ROOT, '.cache', 'work', 'characters')
WARDROBE = os.path.join(WORK, 'wardrobe')   # clothes made by tailor.py
OUT = os.path.abspath(os.environ.get('CH_OUT') or os.path.join(ROOT, 'public', 'assets', 'characters'))   # CH_OUT: try things out in another folder, as encode.mjs does

# The 38 bones everybody is skinned to. Order matters: a parent always comes before its children.
_SIDE = ['Clavicle', 'UpperArm', 'Forearm', 'Hand', 'Thumb1', 'Thumb2', 'Index1', 'Index2', 'Mid1', 'Mid2']
BONES = ['Pelvis', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Head', 'Jaw', 'Lid', 'REye', 'LEye'] \
    + [f'L {b}' for b in _SIDE] + [f'R {b}' for b in _SIDE] \
    + ['L Thigh', 'L Calf', 'L Foot', 'L Toe', 'R Thigh', 'R Calf', 'R Foot', 'R Toe']
BI = {b: i for i, b in enumerate(BONES)}
_P = {'Pelvis': None, 'Spine': 'Pelvis', 'Spine1': 'Spine', 'Spine2': 'Spine1', 'Neck': 'Spine2', 'Head': 'Neck', 'Jaw': 'Head', 'Lid': 'Head', 'REye': 'Head', 'LEye': 'Head'}
for s in 'LR':
    _P.update({f'{s} Clavicle': 'Spine2', f'{s} UpperArm': f'{s} Clavicle', f'{s} Forearm': f'{s} UpperArm', f'{s} Hand': f'{s} Forearm',
               f'{s} Thumb1': f'{s} Hand', f'{s} Thumb2': f'{s} Thumb1', f'{s} Index1': f'{s} Hand', f'{s} Index2': f'{s} Index1', f'{s} Mid1': f'{s} Hand', f'{s} Mid2': f'{s} Mid1',
               f'{s} Thigh': 'Pelvis', f'{s} Calf': f'{s} Thigh', f'{s} Foot': f'{s} Calf', f'{s} Toe': f'{s} Foot'})
PARENT = [(-1 if _P[b] is None else BI[_P[b]]) for b in BONES]
# Which Rocketbox bone supplies the motion and the pivot of a reduced bone.
SOURCE = {'Pelvis': 'Pelvis', 'Jaw': 'MJaw', 'Lid': 'Head'}
for b in BONES:
    s = b[0] if b[1:2] == ' ' else ''
    t = b[2:] if s else b
    t = {'Thumb1': 'Finger0', 'Thumb2': 'Finger01', 'Index1': 'Finger1', 'Index2': 'Finger11', 'Mid1': 'Finger2', 'Mid2': 'Finger21', 'Toe': 'Toe0'}.get(t, t)
    SOURCE.setdefault(b, f'{s} {t}' if s else t)
_JAW = {'MJaw', 'MBottomLip', 'MTongue', 'LMouthBottom', 'RMouthBottom'}


def reduce_bone(name):
    """Rocketbox bone name → reduced bone that takes over its vertices."""
    n = name.replace('Bip01 ', '')
    if n == 'Bip01': return 'Pelvis'
    if n in BI and n not in ('Jaw', 'Lid'): return n
    if n in _JAW: return 'Jaw'
    s = n[0]
    if 'Finger' in n:
        d = n[n.index('Finger') + 6:]
        f, seg = d[0], len(d) > 1
        return f'{s} ' + {'0': 'Thumb', '1': 'Index'}.get(f, 'Mid') + ('2' if seg else '1')
    if 'Toe0' in n: return f'{s} Toe'
    return 'Head'


def people(path=None):
    """Everybody in cast.json.  Whoever is somebody else in other clothes ("of") has the face, the hair, the figure and the skin from there, but nothing that is about the clothes ("dress"; encode.mjs does the same)."""
    c = json.load(open(path or os.path.join(HERE, 'cast.json'), encoding='utf8')); at = {p['id']: p for p in c['people']}
    return [{**{k: v for k, v in at[p['of']].items() if k not in c['dress']}, 'head': at[p['of']].get('head') or at[p['of']]['body'], **p} if 'of' in p else p for p in c['people']]


def load_mesh(name):
    own = os.path.join(WARDROBE, name, 'body.npz'); own = own if os.path.exists(own) else None; d = np.load(own or os.path.join(WORK, 'mesh', name + '.npz'))
    m = {k: d[k] for k in d.files}
    m['bones'] = [str(b) for b in m['bones']]; m['mats'] = [str(x) for x in m['mats']]; m['morph_names'] = [str(x) for x in m['morph_names']]
    m['name'] = name; m['tex'] = os.path.dirname(own) if own else glob.glob(os.path.join(RAW, 'Avatars', '*', name, 'Textures'))[0]
    return m


def skeleton(gender):
    """Bind matrices (world, rigid) of the reduced bones. All avatars of one gender share one skeleton."""
    m = load_mesh('Male_Adult_20' if gender == 'm' else 'Female_Adult_08')
    idx = {b.replace('Bip01 ', ''): i for i, b in enumerate(m['bones'])}
    B = np.stack([m['bind'][idx[SOURCE[b]]] for b in BONES])
    eyes = 0.5 * (m['bind'][idx['LEye']][:3, 3] + m['bind'][idx['REye']][:3, 3])
    for b in ('Lid', 'REye', 'LEye', 'Jaw'):  # facial bones carry the head's axes, so that they can be posed with plain model-space rotations
        i = BI[b]; p = eyes if b == 'Lid' else B[i][:3, 3].copy(); B[i] = np.eye(4); B[i][:3, 3] = p
    return B


def islands(uv, tv, eps=1 / 8192):
    """Connected UV islands: per-triangle label. uv (n,3,2), tv (n,3) vertex ids."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    k = np.concatenate([tv.reshape(-1, 1).astype(np.int64), np.round(uv.reshape(-1, 2) / eps).astype(np.int64)], 1)
    _, inv = np.unique(k, axis=0, return_inverse=True); inv = inv.reshape(-1, 3); n = inv.max() + 1
    e = np.concatenate([inv[:, [0, 1]], inv[:, [1, 2]]])
    c, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)), directed=False)
    l = lab[inv[:, 0]]; _, l = np.unique(l, return_inverse=True)
    return l.ravel()


def pack(polys, size=2048, cell=4, gutter=1, lo=0.3, hi=1.6, steps=9, seed=0, turns=4):
    """Pack islands into a square atlas.

    polys: list of (n,3,2) triangles in 'wished' atlas pixels. Finds the largest common scale at which everything fits.
    Returns scale, [(rot, tx, ty, w0, h0)]: atlas = R(rot)·(scale·p − min) + t, rotation by rot·90° clockwise on screen.
    """
    import cv2
    from scipy import fft
    G = size // cell
    order = np.argsort([-np.prod(np.ptp(p.reshape(-1, 2), axis=0)) for p in polys])

    def mask_of(p, s, r):
        q = p * s; q = q - q.reshape(-1, 2).min(0); w, h = q.reshape(-1, 2).max(0)
        q = rot_pts(q, r, w, h); W, H = (w, h) if r % 2 == 0 else (h, w)
        gw, gh = int(np.ceil(W / cell)) + 1, int(np.ceil(H / cell)) + 1
        im = np.zeros((gh * cell, gw * cell), np.uint8)
        for t in q: cv2.fillConvexPoly(im, np.round(t * 16).astype(np.int32), 1, shift=4)
        m = im.reshape(gh, cell, gw, cell).max((1, 3)); m = np.pad(m, gutter)
        return cv2.dilate(m, np.ones((2 * gutter + 1,) * 2, np.uint8)), (w, h)

    def attempt(s):
        occ = np.zeros((G + 2 * gutter, G + 2 * gutter), np.float32); res = [None] * len(polys); F = fft.next_fast_len(G + 2 * gutter, real=True)   # no larger: a piece that lies inside the sheet cannot wrap round
        for i in order:
            best = None; fo = fft.rfft2(occ.astype(float), (F, F), workers=2)
            for r in range(turns):
                m, (w, h) = mask_of(polys[i], s, r); mh, mw = m.shape
                if mh > occ.shape[0] or mw > occ.shape[1]: continue
                c = fft.irfft2(fo * np.conj(fft.rfft2(m.astype(float), (F, F), workers=2)), (F, F), workers=2)[:occ.shape[0] - mh + 1, :occ.shape[1] - mw + 1]
                free = c < 0.5
                if not free.any(): continue
                yy, xx = np.nonzero(free); score = (yy + mh) * 1.0 + (xx + mw) * 0.35 + 0.15 * mh; j = np.argmin(score)
                if best is None or score[j] < best[0]: best = (score[j], r, xx[j], yy[j], m, w, h)
            if best is None: return None
            _, r, x, y, m, w, h = best; core = m
            occ[y:y + m.shape[0], x:x + m.shape[1]] = np.maximum(occ[y:y + m.shape[0], x:x + m.shape[1]], erode_core(core, gutter))
            res[i] = (r, x * cell, y * cell, w, h)
        return res
    good = None
    for _ in range(steps):
        mid = (lo * hi) ** 0.5; r = attempt(mid)
        if r: good = (mid, r); lo = mid
        else: hi = mid
        if hi / lo < 1.012 and good: break
    if not good: raise RuntimeError('atlas does not fit')
    return good


def erode_core(m, g):
    """The dilated mask is used for testing against undilated neighbours, so store the undilated shape."""
    import cv2
    return cv2.erode(m, np.ones((2 * g + 1,) * 2, np.uint8), borderType=cv2.BORDER_CONSTANT, borderValue=0).astype(np.float32)


def rot_pts(q, r, w, h):
    x, y = q[..., 0], q[..., 1]
    if r == 0: return np.stack([x, y], -1)
    if r == 1: return np.stack([h - y, x], -1)
    if r == 2: return np.stack([w - x, h - y], -1)
    return np.stack([y, w - x], -1)


ROT = [np.array([[1, 0], [0, 1]]), np.array([[0, -1], [1, 0]]), np.array([[-1, 0], [0, -1]]), np.array([[0, 1], [-1, 0]])]


def srgb2lin(c): return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def lin2srgb(c): c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def save_pack(path, meta, arrays):
    """JSON header + raw little-endian arrays: [u32 header length][header][padding to 8][data…]. Read by encode.mjs."""
    head = dict(meta); head['arrays'] = {}; off = 0; blobs = []
    for k, a in arrays.items():
        a = np.ascontiguousarray(a); b = a.tobytes(); head['arrays'][k] = {'type': str(a.dtype), 'shape': list(a.shape), 'offset': off}
        pad = (-len(b)) % 8; blobs.append(b + b'\0' * pad); off += len(b) + pad
    h = json.dumps(head, ensure_ascii=False).encode('utf8'); h += b' ' * ((-(len(h) + 4)) % 8)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f: f.write(np.uint32(len(h)).tobytes()); f.write(h); [f.write(b) for b in blobs]


def load_pack(path):
    """Read a file written by save_pack → (header, {name: array})."""
    b = open(path, 'rb').read(); n = int(np.frombuffer(b, '<u4', 1)[0]); head = json.loads(b[4:4 + n]); base = 4 + n; out = {}
    for k, a in head.pop('arrays').items(): c = int(np.prod(a['shape'])); out[k] = np.frombuffer(b, a['type'], c, base + a['offset']).reshape(a['shape']).copy()
    return head, out


# --- how an umbrella is carried: the fist seen from the left shoulder, the top of the canopy seen from the joint at the base of the skull
UMBRELLA_HAND, UMBRELLA_TOP, FIST = np.array([-0.02, -0.17, 0.23]), np.array([0.07, 0.385, 0.13]), ('Thumb2', 'Index1', 'Mid1', 'Index2', 'Mid2')


class Anim:
    """The baked animation file, for tools that need a pose."""
    def __init__(self, path=None):
        import gzip
        b = gzip.decompress(open(path or os.path.join(OUT, 'anim.bin.gz'), 'rb').read()); n = int(np.frombuffer(b, '<u4', 1)[0]); self.h = h = json.loads(b[4:4 + n]); F, C = h['frames'], h['channels']
        step = np.array(h.get('step') or [1] * C); use = np.nonzero(step)[0]; N = len(use); raw = np.frombuffer(b, 'u1', 2 * F * N, 4 + n).reshape(2, N, F).astype(np.int32); z = raw[0] | raw[1] << 8; d = (z >> 1) ^ -(z & 1); self.f = np.zeros((F, C)); self.clips = {}
        for c in h['clips']:
            s = slice(c['start'], c['start'] + c['frames']); e = d[:, s].copy()
            if 'step' in h: e[:, 1:] = np.cumsum(e[:, 1:], 1)   # stored is the change of the change
            self.f[s.start:s.stop][:, use] = (np.cumsum(e, 1) * step[use][:, None]).T; self.clips[c['g'] + c['name']] = c
        if 'step' in h: w = np.arange(3, C - 3, 4); self.f[:, w] = np.sqrt(np.maximum(0, h['quant'] ** 2 - self.f[:, w - 1] ** 2 - self.f[:, w - 2] ** 2 - self.f[:, w - 3] ** 2))
    def pose(self, g, clip, t):
        """Model-space rotations (n,3,3), joint positions and rest joints at t = 0…1 of a clip."""
        c = self.clips[g + clip]; f = self.f[c['start'] + int(round(t * (c['frames'] - 1)))]; J = np.array(self.h['joints'][g]); D, P = np.zeros((len(J), 3, 3)), np.zeros((len(J), 3))
        for b, u in enumerate(self.h['parent']):
            x, y, z, w = f[b * 4:b * 4 + 4] / np.linalg.norm(f[b * 4:b * 4 + 4]); R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
            if u < 0: D[b] = R; P[b] = f[-3:] / self.h['pos']
            else: D[b] = D[u] @ R; P[b] = P[u] + D[u] @ (J[b] - J[u])
        return D, P, J
