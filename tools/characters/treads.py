"""Where the steps of the outdoor stairs really are.  The visitor walks up a smooth ramp (the collision of a stair); his feet should stand on the treads one sees.
Every finished model has both: the ramp in its collision mesh, the treads as level faces of its finest version.   Output: public/assets/characters/treads.json
  python -I -X utf8 tools/characters/treads.py [--show]
{ramps: [[x, z, ux, uz, half, s0, h0, s1, h1, …]]}: a point at the foot of the flight, the way up, half the width, then for every tread where it begins (metres from the point) and how high it lies; the first entry is the ground before it."""
import glob, json, os, sys
import numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')); OUT = os.environ.get('CH_OUT') or os.path.join(ROOT, 'public', 'assets', 'characters')


def groups(p, n):
    """Triangles that touch each other and lie in one plane."""
    key = {}; parent = list(range(len(p)))
    def find(a):
        while parent[a] != a: parent[a] = parent[parent[a]]; a = parent[a]
        return a
    for i, t in enumerate(p):
        for v in t:
            k = tuple(np.round(v, 2))
            for j in key.get(k, ()):
                if n[i] @ n[j] > 0.999 and abs((p[j][0] - t[0]) @ n[i]) < 0.03: parent[find(i)] = find(j)
            key.setdefault(k, []).append(i)
    g = {}
    for i in range(len(p)): g.setdefault(find(i), []).append(i)
    return list(g.values())


def normals(t): n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); a = np.linalg.norm(n, axis=1); return n / np.maximum(a, 1e-9)[:, None], a / 2


def flights(f):
    d = np.load(f, allow_pickle=False)
    if 'col_idx' not in d.files or not len(d['col_idx']): return []
    c = d['col_pos'].astype(float)[d['col_idx']]; n, a = normals(c); n = np.where(n[:, 1:2] < 0, -n, n); k = (n[:, 1] > 0.74) & (n[:, 1] < 0.975) & (a > 0.05); c, n, a = c[k], n[k], a[k]
    if not len(c): return []
    v = d['pos0'].astype(float)[d['idx0']]; m, b = normals(v); k = (np.abs(m[:, 1]) > 0.985) & (b > 0.0004); v, b = v[k], b[k]; mid = v.mean(1); out = []
    for g in groups(c, n):
        A = a[g].sum(); N = n[g[0]]; up = -np.array([N[0], N[2]]); up /= np.linalg.norm(up); tan = np.hypot(N[0], N[2]) / N[1]; q = c[g].reshape(-1, 3); s, t = q[:, [0, 2]] @ up, q[:, [0, 2]] @ [-up[1], up[0]]; s0, s1, t0, t1 = s.min(), s.max(), t.min(), t.max()
        if A < 0.25 or t1 - t0 < 0.6 or s1 - s0 < 0.25: continue
        y0 = q[s.argmin(), 1]; M = v[..., [0, 2]] @ up, v[..., [0, 2]] @ [-up[1], up[0]]; ms, mt = mid[:, [0, 2]] @ up, mid[:, [0, 2]] @ [-up[1], up[0]]; line = y0 + (ms - s0) * tan; k = (ms > s0 - 0.45) & (ms < s1 + 0.45) & (mt > t0 - 0.1) & (mt < t1 + 0.1) & (mid[:, 1] < line + 0.12) & (mid[:, 1] > line - 0.42)
        if k.sum() < 2: continue
        h, S, T, B = mid[k, 1], M[0][k], M[1][k], b[k]; o = np.argsort(h); h, S, T, B = h[o], S[o], T[o], B[o]; cut = np.r_[0, np.nonzero(np.diff(h) > 0.02)[0] + 1, len(h)]; L = []
        for i, j in zip(cut[:-1], cut[1:]):
            w = T[i:j].max() - T[i:j].min(); r = S[i:j].max() - S[i:j].min()
            if w > 0.6 * (t1 - t0) and r > 0.12 and B[i:j].sum() > 0.3 * min(w, t1 - t0) * min(r, 0.3): L.append((S[i:j].min(), np.average(h[i:j], weights=B[i:j]), S[i:j].max()))
        L = [x for x in L if s0 - 0.6 < x[0] < s1 + 0.5]; keep = []
        for x in L:   # upwards every tread begins behind the one below
            if not keep or (x[0] > keep[-1][0] + 0.18 and x[1] > keep[-1][1] + 0.05): keep.append(x)
            elif x[2] - x[0] > keep[-1][2] - keep[-1][0] + 0.2 and x[1] > keep[-1][1]: keep[-1] = x
        if len(keep) < 2: continue
        rises = np.diff([x[1] for x in keep]); runs = np.diff([x[0] for x in keep])
        if rises.max() > 0.3 or runs.max() > 1.2 or runs.min() < 0.18: continue
        if keep[0][0] > s0 - 0.12: keep.insert(0, (keep[0][0] - 1.0, keep[0][1] - np.median(rises), 0))   # the ground before the first riser
        else: keep[0] = (min(keep[0][0], s0 - 0.5), keep[0][1], 0)
        base = keep[0][0]; tm = (t0 + t1) / 2; o = up * base + np.array([-up[1], up[0]]) * tm; out.append(([round(float(x), 3) for x in (o[0], o[1], up[0], up[1], (t1 - t0) / 2, *sum(([x[0] - base, x[1]] for x in keep), []))], float(np.median(rises)), float(np.median(runs)), len(keep) - 1))
    return out


if __name__ == '__main__':
    R = []; names = bad = 0
    for f in sorted(glob.glob(os.path.join(ROOT, '.cache', 'buildings', '*.npz'))):
        b = os.path.basename(f)
        if b[0] == '_' or '.' in b[:-4]: continue
        try: F = flights(f)
        except Exception as e: print('  unreadable', b, e); bad += 1; continue
        if F and '--show' in sys.argv: print(b[:-4], ' | '.join(f'{n} steps {100 * r:.0f}/{100 * w:.0f} at {x[0]:.0f},{x[1]:.0f}' for x, r, w, n in F)[:260])
        names += bool(F); R += [x for x, *_ in F]
    R.sort(key=lambda x: (x[0], x[1])); p = os.path.join(OUT, 'treads.json'); text = json.dumps({'ramps': R}, separators=(',', ':'))
    if len(R) < 120 or bad: sys.exit(f'only {len(R)} flights, {bad} models unreadable: {p} is left as it was')
    with open(p + '.new', 'w', encoding='utf8') as f: f.write(text)
    os.replace(p + '.new', p); print(len(R), 'flights in', names, 'models,', sum((len(x) - 5) // 2 - 1 for x in R), 'steps,', os.path.getsize(p), 'bytes')
