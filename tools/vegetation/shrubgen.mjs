// Shrubs: twigs on two shells (an outer one that makes the outline, an inner one that closes the view into the plant),
// a few stems from the ground, and the same light bake as the trees.
import { light, rng } from './treegen.mjs';
const norm = (v) => { const l = Math.hypot(...v) || 1; return v.map((x) => x / l); }, cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];

export function makeShrub(sp, seed) {
  const R = rng(seed), { H, card } = sp, cards = [], segs = [], push = (p, d, n, size) => { d = norm(d); n = norm(n.map((v, k) => v - d[k] * dot(n, d))); cards.push({ p, d, n, size, v: R() < 0.5 ? 0 : 1, flip: R() < 0.5 ? 1 : 0, rnd: R() }); };
  if (sp.shape === 'carpet') for (let i = 0; i < sp.K; i++) { const a = i * 2.39996, r = Math.sqrt((i + 0.5) / sp.K) * sp.R * 0.72, t = R.u(0, 6.283), s = card * R.u(0.85, 1.15), d = [Math.cos(t), R.u(0.02, 0.2), Math.sin(t)]; push([Math.cos(a) * r - d[0] * s * 0.5, R.u(0.03, 0.1), Math.sin(a) * r - d[2] * s * 0.5], d, [R.g(0.22), 1, R.g(0.22)], s); }
  else {
    const W = sp.W ?? sp.R, block = sp.shape === 'block', cushion = sp.shape === 'cushion', mound = sp.shape === 'mound' || cushion, low = mound ? 0.0 : 0.12, cy = block ? H * 0.5 : cushion ? H * 0.42 : mound ? H * 0.3 : H * 0.5, outer = Math.round(sp.K * 0.72), sph = Math.PI * (3 - Math.sqrt(5)), lumps = Array.from({ length: 7 }, () => [norm([R.g(1), R.g(0.7), R.g(1)]), R.u(-0.10, 0.12)]);
    for (let i = 0; i < sp.K; i++) {
      const out = i < outer, n0 = out ? outer : sp.K - outer, k = out ? i : i - outer; let n, p;
      if (block) { // points on the box faces by area, without the underside
        const L = sp.R, A = [2 * L * 2 * W, 2 * L * H, 2 * L * H, 2 * W * H, 2 * W * H], tot = A.reduce((a, b) => a + b); let q = ((k + 0.5) / n0) * tot, f = 0; while (f < 4 && q > A[f]) q -= A[f++]; const u = (k * 0.7549) % 1, v = (k * 0.5698 + 0.3) % 1;
        [n, p] = [[[0, 1, 0], [(2 * u - 1) * L, H, (2 * v - 1) * W]], [[0, 0, 1], [(2 * u - 1) * L, H * v, W]], [[0, 0, -1], [(2 * u - 1) * L, H * v, -W]], [[1, 0, 0], [L, H * v, (2 * u - 1) * W]], [[-1, 0, 0], [-L, H * v, (2 * u - 1) * W]]][f]; const s = out ? 1 - card * 0.18 / Math.min(W, H / 2) : 0.55; p = [p[0] - n[0] * (1 - s) * L * (Math.abs(n[0]) ? W / L : 0) , cy + (p[1] - cy) * s, p[2] * s];
      } else {
        const y = 1 - ((k + 0.5) / n0) * (mound ? 1.32 : 1.72), r = Math.sqrt(Math.max(0, 1 - y * y)), a = k * sph + R.g(0.15); n = norm([Math.cos(a) * r, y, Math.sin(a) * r]); let bump = 1, q = n; if (cushion) { const e = 3.4; bump = (Math.hypot(n[0], n[2]) ** e + Math.abs(n[1]) ** e) ** (-1 / e); const h = Math.hypot(n[0], n[2]) || 1e-6; q = norm([(n[0] / h) * h ** (e - 1), Math.sign(n[1]) * Math.abs(n[1]) ** (e - 1), (n[2] / h) * h ** (e - 1)]); } if (sp.tight < 0.6) for (const [l, h] of lumps) bump += h * Math.max(0, dot(l, n)) ** 6;
        const s = (out ? R.u(0.86, 1.0) : R.u(0.42, 0.62)) * bump - card * 0.25 / sp.R; p = [n[0] * sp.R * s, Math.max(0.03, cy + n[1] * (n[1] > 0 ? H - cy : cy - low * H) * s), n[2] * W * s]; n = q;
      }
      // sheared plants show leaves lying in the surface, natural ones shoots that point outward and up
      const t = norm(cross(n, norm([R.g(1), R.g(1), R.g(1)]))), up = [0, 1, 0], w = sp.tight, d = norm(n.map((v, j) => v * (1 - w) * 0.9 + t[j] * (0.35 + 0.9 * w) + up[j] * (block ? 0.25 : 0.42))), size = card * R.u(0.85, 1.15) * (out ? 1 : 1.2); push(p.map((v, j) => v - d[j] * size * 0.5 + n[j] * size * 0.06), d, n.map((v) => v + R.g(0.3)), size);
    }
    for (let i = 0; i < 9; i++) { const a = (i / 9) * 6.283 + R.g(0.3), r0 = R.u(0.02, 0.12), x = block ? R.u(-0.8, 0.8) * sp.R : 0, h = H * R.u(0.45, 0.7), A = [x + Math.cos(a) * r0, -0.1, Math.sin(a) * r0], B = [x + Math.cos(a) * W * 0.5, h, Math.sin(a) * W * 0.5], M = [x + Math.cos(a) * (r0 + W * 0.2), h * 0.5, Math.sin(a) * (r0 + W * 0.2)], rr = 0.012 + 0.008 * H; for (const [p, q, ra, rb] of [[A, M, rr, rr * 0.75], [M, B, rr * 0.75, rr * 0.4]]) { const d = norm(q.map((v, j) => v - p[j])); segs.push({ a: p, b: q, ra, rb, ta: d, tb: d, va: 0, vb: 0.5, lvl: 1, phase: R(), big: rr }); } }
  }
  const T = { sp: { ...sp, R: Math.max(sp.R, sp.W ?? 0), vox: Math.max(0.06, sp.R / 9), cover: 0.42, sigma: 0.8 }, segs, cards, H, base: 0, crownH: H }; light(T); T.sp = sp; return T;
}
