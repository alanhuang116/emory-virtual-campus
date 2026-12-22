"""Second step for the birds: the coloured points of a scan (bird_scan.py) become pictures over (place along the body, angle around it).
s runs from the tip of the bill (0) to the tip of the tail (1), the angle from the back (0) over the left side to the belly (180 degrees); left and right are folded together."""
import os, sys, numpy as np
from scipy.ndimage import gaussian_filter, gaussian_filter1d, distance_transform_edt, median_filter
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '../..')); SCAN = os.path.join(ROOT, '.cache/life/birds'); BUILD = os.path.join(ROOT, '.cache/life/build')
NS, NA = 384, 96
nz = lambda v: np.asarray(v, float) / np.linalg.norm(v)

# bill and tail tip in the frame of the scan, up, length of the living bird in mm; `axis` = middle line in the side plane (forward, up) when the bird does not lie straight; `side` = the better half
SCANS = dict(
    robin=dict(scan='robin_jang', bill=(.893, -.03, -7.585), tail=(-.98, -.20, -8.08), up=(0, 1, 0), mm=250, side=-1),
    cardinal=dict(scan='card_jang', bill=(-.80, -.19, -5.37), tail=(1.50, -.05, -7.38), up=(0, 1, 0), mm=222, side=0),
    jay=dict(scan='jay_moore', bill=(-.153, -.0590, -1.270), tail=(.112, -.0600, -1.274), up=(0, 1, 0), mm=280, side=0),
    crow=dict(scan='crow_cmp', bill=(.157, 0, .190), tail=(-.150, 0, -.045), up=(0, 1, 0), mm=450, side=0),
    hawk=dict(scan='hawk_cmp', bill=(-.01, 0, .125), tail=(.02, 0, -.19), up=(0, 1, 0), mm=520, side=0),
    pigeon=dict(scan='pigeon_velvel', bill=(-230, 0, 379.7), tail=(-279, 0, 379.7), up=(0, 1, 0), mm=330, side=0),
)

def frame(c):
    b, t, u = (np.array(c[k], float) for k in ('bill', 'tail', 'up')); f = nz(b - t); u = nz(u - f * u.dot(f)); return b, t, f, u, np.cross(u, f)

def plane(name):
    """Points as (forward, up, left) from the middle between bill and tail, scan units."""
    c = SCANS[name]; d = np.load(os.path.join(SCAN, c['scan'] + '.npz')); b, t, f, u, l = frame(c); q = d['p'] - (b + t) / 2; return np.stack([q @ f, q @ u, q @ l], 1), d['c'].astype(float), c

AXIS = dict(  # bill … tail, (forward, up) as read from the side views that this file draws
    robin=[(.97, .012), (.86, .045), (.70, .085), (.55, .05), (.40, .0), (.10, -.01), (-.25, .03), (-.55, .035), (-.967, .02)],
    cardinal=[(1.56, .0), (1.38, .05), (1.2, .08), (1.0, .03), (.75, -.03), (.2, .02), (-.25, .06), (-.8, .08), (-1.56, .08)],
    jay=[(.133, .0045), (.115, .010), (.10, .0135), (.083, .009), (.06, .001), (.02, .0), (-.03, .008), (-.07, .012), (-.131, .005)],
    crow=[(.195, .003), (.185, .030), (.17, .055), (.14, .064), (.11, .060), (.07, .054), (.0, .043), (-.08, .020), (-.11, .008), (-.175, -.022)],
    hawk=[(.166, .222), (.155, .235), (.132, .236), (.115, .200), (.09, .145), (.03, .080), (-.05, .010), (-.10, -.040), (-.148, -.125)],
    pigeon=[(24.2, 49.5), (21, 51.3), (17, 52), (15, 46), (12, 38.5), (4, 31.5), (-8, 25.8), (-14, 23.2), (-24.5, 22.4)])

def curve(name, n=1200):
    """Smooth middle line: points, tangents and the place along it (0 bill … 1 tail)."""
    from scipy.interpolate import PchipInterpolator
    a = np.array(AXIS[name], float); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(a, axis=0), axis=1))]; u = np.linspace(0, t[-1], n); p = np.stack([PchipInterpolator(t, a[:, k])(u) for k in (0, 1)], 1); p = gaussian_filter1d(p, n * .03, axis=0, mode='nearest'); p[0], p[-1] = a[0], a[-1]; g = np.gradient(p, axis=0); g /= np.linalg.norm(g, axis=1, keepdims=True); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; return p, g, l

def unwrap(name, side=0, ns=NS, na=NA):
    """`unroll`, kept on disk because it reads millions of points."""
    f = os.path.join(SCAN, f'{name}_{side}.unwrap.npz')
    if not os.path.exists(f): R, I, ok = unroll(name, side, ns, na); np.savez(f, R=R, I=I, ok=ok, a=np.array(AXIS[name])); return R, I, ok
    d = np.load(f)
    if d['a'].shape != np.array(AXIS[name]).shape or np.abs(d['a'] - AXIS[name]).max() > 1e-9: os.remove(f); return unwrap(name, side, ns, na)
    return d['R'], d['I'], d['ok']

def unroll(name, side=0, ns=NS, na=NA):
    """Radius (mm) and linear colour over (s, angle). side: 0 both halves, 1 left, -1 right."""
    from scipy.spatial import cKDTree
    P, C, c = plane(name); p, g, l = curve(name); L = l[-1]; k = c['mm'] / L; lat = np.array([np.median(P[np.abs(P[:, 0] - x) < L * .02, 2]) if (np.abs(P[:, 0] - x) < L * .02).any() else 0 for x in np.linspace(P[:, 0].min(), P[:, 0].max(), 60)])
    if name in ('robin', 'cardinal', 'jay'): P[:, 2] -= np.interp(P[:, 0], np.linspace(P[:, 0].min(), P[:, 0].max(), 60), gaussian_filter1d(lat, 4))
    _, i = cKDTree(p).query(P[:, :2]); d = P[:, :2] - p[i]; up = d[:, 0] * g[i, 1] - d[:, 1] * g[i, 0]; r = np.hypot(up, P[:, 2]) * k; th = np.arctan2(np.abs(P[:, 2]), up); m = r < c['mm'] * .24; m &= (side == 0) | (P[:, 2] * (side or 1) > 0)
    a = (l[i] / L * ns).clip(0, ns - 1).astype(int); b = (th / np.pi * na).clip(0, na - 1).astype(int); q = (a * na + b)[m]; r, C = r[m], C[m]; o = np.lexsort((r, q)); q, r, C = q[o], r[o], C[o]; e = np.searchsorted(q, np.arange(ns * na), 'right'); s0 = np.searchsorted(q, np.arange(ns * na), 'left'); n = e - s0; ok = n > 3
    R = np.zeros(ns * na); R[ok] = r[(s0 + n * .92).astype(int)[ok]]; w = (r > R[q] * .90).astype(float); W = np.bincount(q, w, ns * na); I = np.stack([np.bincount(q, w * C[:, j], ns * na) for j in range(3)], 1) / np.maximum(W, 1e-9)[:, None]; R, I, ok = R.reshape(ns, na), I.reshape(ns, na, 3), ok.reshape(ns, na)
    if (~ok).any(): j = distance_transform_edt(~ok, return_distances=False, return_indices=True); R, I = R[tuple(j)], I[tuple(j)]
    return R, I, ok

def srgb(x): x = np.clip(x, 0, 1); return np.where(x < .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055)

if __name__ == '__main__':
    import cv2
    if sys.argv[2] == 'unwrap':
        rows = []
        for n in sys.argv[3:]:
            row = []
            for sd in (1, -1):
                R, I, _ = unwrap(n, sd); im = (srgb(I) * 255).astype(np.uint8).transpose(1, 0, 2)[:, :, ::-1]; h = (R.T / R.max() * 255).astype(np.uint8); im = np.vstack([im, cv2.cvtColor(h, cv2.COLOR_GRAY2BGR)]); im = cv2.resize(im, None, fx=2.4, fy=2.4, interpolation=cv2.INTER_NEAREST)
                for t in range(0, 11): X = int(t / 10 * (im.shape[1] - 1)); cv2.line(im, (X, 0), (X, 8), (0, 255, 255), 1); cv2.putText(im, f'.{t}', (X + 2, 20), 0, .4, (0, 255, 255), 1)
                cv2.putText(im, f'{n} {sd} Rmax {R.max():.0f}', (300, 40), 0, .5, (0, 255, 255), 1); row.append(im)
            rows.append(np.hstack(row))
        cv2.imwrite(sys.argv[1], np.vstack(rows)); sys.exit()
    ims = []
    for n in sys.argv[2:]:
        P, C, c = plane(n); W, H = 900, 640; a, b, l = P.T; lo = np.array([a.min(), b.min()]); s = min((W - 60) / np.ptp(a), (H - 50) / np.ptp(b)); x = ((a - lo[0]) * s + 50).astype(int); y = (H - 25 - (b - lo[1]) * s).astype(int); o = np.argsort(l); im = np.full((H, W, 3), .25); im[y[o], x[o]] = C[o]; im = (np.clip(im, 0, 1) ** .45 * 255).astype(np.uint8)[:, :, ::-1].copy()
        for t in np.linspace(a.min(), a.max(), 13): X = int((t - lo[0]) * s) + 50; cv2.line(im, (X, 0), (X, H), (90, 90, 90), 1); cv2.putText(im, f'{t:.3g}', (X - 14, H - 6), 0, .4, (255, 255, 255), 1)
        for t in np.linspace(b.min(), b.max(), 9): Y = int(H - 25 - (t - lo[1]) * s); cv2.line(im, (0, Y), (W, Y), (90, 90, 90), 1); cv2.putText(im, f'{t:.3g}', (2, Y), 0, .4, (255, 255, 255), 1)
        q = curve(n)[0]; cv2.polylines(im, [np.stack([(q[:, 0] - lo[0]) * s + 50, H - 25 - (q[:, 1] - lo[1]) * s], 1).astype(np.int32)], False, (0, 255, 0), 1); cv2.putText(im, n, (60, 20), 0, .7, (0, 255, 255), 2); ims.append(im)
    while len(ims) % 2: ims.append(np.zeros_like(ims[0]))
    cv2.imwrite(sys.argv[1], np.vstack([np.hstack(ims[i:i + 2]) for i in range(0, len(ims), 2)]))
