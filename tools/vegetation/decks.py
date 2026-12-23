"""Trees beside bridges: where leaves would hang over the deck lower than one can walk (2.2 m), the crown starts higher, becomes narrower, or the tree stands a little farther away.  Trees that would come up through a deck are felled.  Prints the lists "crown" and "felled" for edits.json (planted.py) and, with --write, puts them there.

  python -X utf8 tools/vegetation/decks.py [--write]        after a change of the bridges (.cache/buildings/*bridge*.npz), then woods.py
"""
import glob, json, os, sys
import numpy as np, shapely

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import planted as P_; from maps import ground
P_.EDITS.pop('crown', None); P_.EDITS.pop('felled', None); T = P_.planted(); C = T['C']; x, z, h, r, m, M = (T[k] for k in ('x', 'z', 'h', 'r', 'model', 'M')); base, foot = T['base'] / 255, np.where(np.arange(T['N']) < C, ground(x, -z), T['y']) + T['lift']; out, felled = {}, []
B = os.path.join(P_.ROOT, '.cache', 'buildings'); names = sorted({os.path.basename(f).replace('_dev-', '').lstrip('_')[:-4] for f in glob.glob(os.path.join(B, '*bridge*.npz'))})
for n in names:
    f = next(p for p in (os.path.join(B, n + '.npz'), os.path.join(B, '_dev-' + n + '.npz'), os.path.join(B, '_' + n + '.npz')) if os.path.exists(p)); D = np.load(f, allow_pickle=True)
    if 'col_pos' not in D.files: continue
    V = D['col_pos'].astype(float); t = V[D['col_idx']]; lo, hi = V.min(0), V.max(0); w = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); L = np.linalg.norm(w, axis=1); t = t[(L > 1e-6) & (np.abs(w[:, 1]) > .8 * L)]
    if not len(t): continue
    flat = [shapely.Polygon(q[:, [0, 2]]) for q in t]; y = t[:, :, 1].max(1)
    for i in np.flatnonzero((m != 255) & (np.hypot(np.clip(x, lo[0], hi[0]) - x, np.clip(z, lo[2], hi[2]) - z) < r)):
        d = shapely.distance(shapely.Point(x[i], z[i]), flat); k = (d < r[i] * .95) & (y < foot[i] + h[i] - .5) & (y > foot[i] - 3)
        if not k.any(): continue
        top = y[k].max() + 2.2 - foot[i]; j = np.flatnonzero(k)[d[k].argmin()]; near = d[j]; best = None
        if near < .3 and y[j] > foot[i] + 1: felled.append([round(float(T['ax'][i]), 1), round(float(T['az'][i]), 1)]); print(f"{n:28} {M[m[i]]['id']:16} h {h[i]:5.1f} stands under the deck {y[j] - foot[i]:.1f} m above its foot: felled"); m[i] = 255; continue
        for up in np.arange(0, .32, .02):  # the smallest change that is enough: crown higher, narrower, or the tree farther away
            low = base[i] + up
            if up and low > .68: break
            for f_ in np.arange(1, .62, -.05):
                for s in np.arange(0, 2.6, .25):
                    rr, e = r[i] * f_, near + s; b = .72 * low * h[i]; free = 1e9 if e > rr - .1 else b + (1 - np.sqrt(1 - (e / rr) ** 2)) * .35 * (h[i] - b); cost = 2.5 * up + (1 - f_) + .25 * s  # the runtime takes away what hangs below 0.72 of the crown base; the crown is widest a third of the way up
                    if free >= top and (best is None or cost < best[0]): best = (cost, low, rr, s)
        if best is None: print('no way:', n, M[m[i]]['id'], round(x[i], 1), round(z[i], 1)); continue
        cost, low, rr, s = best
        if cost == 0: continue
        q = shapely.shortest_line(shapely.Point(x[i], z[i]), flat[j]); a = np.array(q.coords)[1] - [x[i], z[i]]
        if near < .05: a = np.array(flat[j].centroid.coords[0]) - [x[i], z[i]]
        a = a / max(np.hypot(*a), 1e-6); u, v = x[i] - a[0] * s, z[i] - a[1] * s
        print(f"{n:28} {M[m[i]]['id']:16} h {h[i]:5.1f} r {r[i]:4.1f} -> {rr:4.1f}  crown from {base[i]:.2f} -> {low:.2f}  moved {np.hypot(u - x[i], v - z[i]):.1f}"); q = out.get(i); e = [round(float(T['ax'][i]), 1), round(float(T['az'][i]), 1), round(float(u), 1), round(float(v), 1), round(float(rr), 1), round(float(low), 2)]
        out[i] = e if q is None or e[4] < q[4] or e[5] > q[5] else q
if '--write' in sys.argv:
    f = P_._f; e = json.load(open(f, encoding='utf8')); e['crown'], e['felled'] = [v for i, v in out.items() if m[i] != 255], felled
    open(f, 'w', encoding='utf8', newline='\n').write('{\n' + ',\n'.join(f'  "{k}": {json.dumps(v)}' for k, v in e.items()) + '\n}\n'); print(len(e['crown']), 'crowns changed,', len(felled), 'trees felled')
