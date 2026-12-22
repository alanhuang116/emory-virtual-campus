"""CC0 clips on the Mesh2Motion rig → turns relative to our own rest pose."""
import json, os
import numpy as np
from common import *

_ARM = {'Clavicle': 'clavicle', 'UpperArm': 'upperarm', 'Forearm': 'lowerarm', 'Hand': 'hand'}


def qmat(q):
    q = q / np.linalg.norm(q, axis=-1, keepdims=True); x, y, z, w = np.moveaxis(q, -1, 0)
    return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], -1), np.stack([2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], -1), np.stack([2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1)], -2)


def sample(name, fps=30):
    m = json.load(open(os.path.join(WORK, 'm2m', name + '.json'), encoding='utf8')); N = m['nodes']; n = int(round(m['end'] * fps)) + 1; t = np.arange(n) / fps
    T = {i: np.repeat(np.array(x['t'], float)[None], n, 0) for i, x in enumerate(N)}; R = {i: np.repeat(np.array(x['r'], float)[None], n, 0) for i, x in enumerate(N)}
    for k in m['tracks']:
        tt, V = np.array(k['times']), np.array(k['values'], float)
        if k['path'] == 'rotation':
            for i in range(1, len(V)):
                if V[i] @ V[i - 1] < 0: V[i] *= -1
        if k['path'] in ('rotation', 'translation'): (R if k['path'] == 'rotation' else T)[k['node']] = np.stack([np.interp(t, tt, V[:, c]) for c in range(V.shape[1])], 1)
    W = {}
    def g(i):
        if i in W: return W[i]
        M = qmat(R[i]); p = N[i]['parent']
        if p < 0: W[i] = (M, T[i])
        else: PR, PP = g(p); W[i] = (PR @ M, PP + (PR @ T[i][..., None])[..., 0])
        return W[i]
    return {x['name']: g(i) for i, x in enumerate(N)}


def turn(a, b):
    """Smallest rotation taking direction a to direction b."""
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b); v = np.cross(a, b); c = a @ b; K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / (1 + c)


def frame(p, s): z = p / np.linalg.norm(p); y = np.cross(z, s); y /= np.linalg.norm(y); return np.stack([np.cross(y, z), y, z], 1)


def load_m2m(name, g, J, fps=30):
    """Model-space turns D (f, bones, 3, 3) and pelvis positions (f, 3) for our skeleton of gender g (rest joints J)."""
    rest = {k: (v[0][0], v[1][0]) for k, v in sample('rest-pose').items()}; W = sample(name, fps); n = len(W['pelvis'][0]); D = np.zeros((n, len(BONES), 3, 3)); src = lambda b: W[b][0] @ rest[b][0].T; rp = lambda b: rest[b][1]
    simple = {'Pelvis': 'pelvis', 'Spine': 'spine_01', 'Spine1': 'spine_02', 'Spine2': 'spine_03', 'Neck': 'neck_01', 'Head': 'head', 'Jaw': 'head', 'Lid': 'head', 'REye': 'head', 'LEye': 'head'}
    for b, s in simple.items(): D[:, BI[b]] = src(s)
    for S in 'LR':
        e = '_' + S.lower(); j = lambda b: J[BI[f'{S} {b}']]
        chain = {'UpperArm': ('upperarm', 'Forearm', 'lowerarm'), 'Forearm': ('lowerarm', 'Hand', 'hand'), 'Thigh': ('thigh', 'Calf', 'calf'), 'Calf': ('calf', 'Foot', 'foot')}
        for b, (s, cb, cs) in chain.items(): D[:, BI[f'{S} {b}']] = src(s + e) @ turn(j(cb) - j(b), rp(cs + e) - rp(s + e))
        D[:, BI[f'{S} Clavicle']] = src('clavicle' + e)
        # hand: middle finger direction plus the line across the knuckles
        across = j('Index1') - j('Mid1'); hs = rp('index_01' + e) - rp('pinky_01' + e); A = frame(rp('middle_01' + e) - rp('hand' + e), hs) @ frame(j('Mid1') - j('Hand'), across).T; D[:, BI[f'{S} Hand']] = src('hand' + e) @ A
        for b, (l, nx) in {'Index1': ('index_01', 'index_02'), 'Index2': ('index_02', 'index_03'), 'Thumb1': ('thumb_01', 'thumb_02'), 'Thumb2': ('thumb_02', 'thumb_03'), 'Mid1': ('middle_01', 'middle_02'), 'Mid2': ('middle_02', 'middle_03')}.items(): D[:, BI[f'{S} {b}']] = src(l + e) @ A
        D[:, BI[f'{S} Foot']] = src('foot' + e); D[:, BI[f'{S} Toe']] = src('ball' + e)
    k = (J[BI['L Thigh']][1] - J[BI['L Foot']][1]) / (rp('thigh_l')[1] - rp('foot_l')[1])
    hips = lambda W_, i=None: 0.5 * (W_['thigh_l'][1] + W_['thigh_r'][1]); root = J[BI['Pelvis']] + (hips(W) - hips(rest)) * k
    return D, root
