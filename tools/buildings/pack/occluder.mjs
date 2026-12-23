/** A box that lies wholly inside the building (from its shadow proxy): what hides behind it need not be drawn. [centre x, z, half sizes, angle, bottom, top] or nothing. */
export function occluder({ pos, idx }, angle = 0) {
  if (!idx.length) return []; const a = (angle * Math.PI) / 180, ca = Math.cos(a), sa = Math.sin(a), u = [], v = []; let u0 = 1e9, u1 = -1e9, v0 = 1e9, v1 = -1e9; // local axes: u = along angle (campus frame, y north = -z)
  for (let i = 0; i < pos.length; i += 3) { const x = pos[i], y = -pos[i + 2], p = x * ca + y * sa, q = -x * sa + y * ca; u.push(p); v.push(q); u0 = Math.min(u0, p); u1 = Math.max(u1, p); v0 = Math.min(v0, q); v1 = Math.max(v1, q); }
  const st = Math.max(0.5, Math.max(u1 - u0, v1 - v0) / 160), nu = Math.ceil((u1 - u0) / st), nv = Math.ceil((v1 - v0) / st); if (nu < 4 || nv < 4) return []; const hits = Array.from({ length: nu * nv }, () => []);
  for (let t = 0; t < idx.length; t += 3) { const [A, B, C] = [idx[t], idx[t + 1], idx[t + 2]], d = (u[B] - u[A]) * (v[C] - v[A]) - (u[C] - u[A]) * (v[B] - v[A]); if (Math.abs(d) < 1e-6) continue; const i0 = Math.max(0, Math.floor((Math.min(u[A], u[B], u[C]) - u0) / st - 0.5)), i1 = Math.min(nu - 1, Math.ceil((Math.max(u[A], u[B], u[C]) - u0) / st)), j0 = Math.max(0, Math.floor((Math.min(v[A], v[B], v[C]) - v0) / st - 0.5)), j1 = Math.min(nv - 1, Math.ceil((Math.max(v[A], v[B], v[C]) - v0) / st));
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) { const x = u0 + (i + 0.5) * st, y = v0 + (j + 0.5) * st, w1 = ((x - u[A]) * (v[C] - v[A]) - (u[C] - u[A]) * (y - v[A])) / d, w2 = ((u[B] - u[A]) * (y - v[A]) - (x - u[A]) * (v[B] - v[A])) / d; if (w1 < 0 || w2 < 0 || w1 + w2 > 1) continue; hits[j * nu + i].push(pos[A * 3 + 1] + (pos[B * 3 + 1] - pos[A * 3 + 1]) * w1 + (pos[C * 3 + 1] - pos[A * 3 + 1]) * w2); } }
  const y0 = Math.min(...Array.from({ length: pos.length / 3 }, (_, i) => pos[i * 3 + 1])), top = hits.map((h) => { if (h.length < 2) return -1e9; h.sort((p, q) => p - q); return h[0] < y0 + 4 ? h[1] : -1e9; }), levels = [...new Set(top.filter((t) => t > -1e8).map((t) => Math.round(t * 2) / 2))].sort((p, q) => p - q); let best = null;
  for (const L of levels.length > 8 ? Array.from({ length: 8 }, (_, i) => levels[Math.floor(((i + 0.5) / 8) * levels.length)]) : levels) { // largest rectangle of cells whose solid column reaches L
    const H = new Int32Array(nu); for (let j = 0; j < nv; j++) { for (let i = 0; i < nu; i++) H[i] = top[j * nu + i] >= L - 0.01 ? H[i] + 1 : 0; const s = []; for (let i = 0; i <= nu; i++) { const h = i < nu ? H[i] : 0; let from = i; while (s.length && s[s.length - 1][1] >= h) { const [f, g] = s.pop(), w = i - f; if (w > 3 && g > 3) { const V = (w - 2) * (g - 2) * (L - y0); if (!best || V > best.V) best = { V, i0: f + 1, i1: i - 1, j0: j - g + 2, j1: j, L }; } from = f; } s.push([from, h]); } }
  }
  if (!best || best.L - y0 < 2.5) return []; const cu = u0 + ((best.i0 + best.i1) / 2) * st, cv = v0 + ((best.j0 + best.j1) / 2) * st; return [cu * ca - cv * sa, -(cu * sa + cv * ca), ((best.i1 - best.i0) / 2) * st, ((best.j1 - best.j0) / 2) * st, a, y0, best.L - 0.2].map((x) => Math.round(x * 1000) / 1000);
}

/** Buildings with a way through or under them, a gallery or an open railing: found by tools/shades.mjs, which looks for what is missing behind such a box. */
const THROUGH = new Set(['cannon-chapel', 'waterhub-north-footbridge', 'g-51290850']);

/** Can one look into the box after all? Then it hides nothing. A parking deck has its floors, pillars and ramps in there; a house of which only the outside was made has next to nothing. pos, idx = the finest level. */
export function open([ox, oz, hu, hv, a, low, top], pos, idx, slug) {
  if (ox === undefined || THROUGH.has(slug)) return true; const c = Math.cos(a), s = Math.sin(a), m = 0.35, p = [0, 0, 0], e = [0, 0, 0], f = [0, 0, 0]; let area = 0;
  for (let t = 0; t < idx.length; t += 3) {
    for (let k = 0; k < 3; k++) { p[k] = pos[idx[t] * 3 + k]; e[k] = pos[idx[t + 1] * 3 + k] - p[k]; f[k] = pos[idx[t + 2] * 3 + k] - p[k]; }
    const A = Math.hypot(e[1] * f[2] - e[2] * f[1], e[2] * f[0] - e[0] * f[2], e[0] * f[1] - e[1] * f[0]) / 2, n = Math.min(16, Math.ceil(Math.sqrt(A / 2)) || 1);   // a point for every two square metres
    for (let i = 0; i < n; i++) for (let j = 0; j < 2 * i + 1; j++) { const odd = j % 2, q = (j >> 1) + (odd ? 2 / 3 : 1 / 3), r = i - (j >> 1) + (odd ? -1 / 3 : 1 / 3), x = p[0] + (e[0] * q + f[0] * r) / n - ox, y = p[1] + (e[1] * q + f[1] * r) / n, z = p[2] + (e[2] * q + f[2] * r) / n - oz; if (y > low + m && y < top - m && Math.abs(x * c - z * s) < hu - m && Math.abs(x * s + z * c) < hv - m) area += A / (n * n); }
  }
  return area > 6 * hu * hv;   // one and a half times its floor
}
