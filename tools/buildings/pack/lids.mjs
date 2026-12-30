// The solids that throw a house's shadow in the distance end in a flat lid at the top of the parapet (kit/walls.py). A flat roof lies lower than that,
// so it was in the shadow of a lid nobody can see: from the drone whole roofs turned blue black between 42 and 150 m.
// Such a lid goes down until all of it is under the roof. The walls stay as high as they were, and the lid still stops the light inside the house:
// what falls on the ground is the same as before, and the parapet throws its shadow on the roof.
const FLAT = 0.98, ROOF = 0.55, NEAR = 0.4, DEEP = 15, UNDER = 0.5, CELL = 4, SLACK = 0.09; // SLACK: less than this is taken away in the shadow map itself (SUNK in src/world/buildings/material.ts)

/** Triangles that look up, in a grid: height of the highest one below y at (x, z), or null; over = something lies above y there. */
function surface(pos, idx) {
  const G = new Map(), T = []; for (let i = 0; i < idx.length; i += 3) {
    const a = idx[i] * 3, b = idx[i + 1] * 3, c = idx[i + 2] * 3, ux = pos[b] - pos[a], uy = pos[b + 1] - pos[a + 1], uz = pos[b + 2] - pos[a + 2], vx = pos[c] - pos[a], vy = pos[c + 1] - pos[a + 1], vz = pos[c + 2] - pos[a + 2], nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx, l = Math.hypot(nx, ny, nz);
    if (!(l > 1e-6) || ny / l < ROOF) continue; const t = T.length / 3; T.push(a, b, c); const x0 = Math.min(pos[a], pos[b], pos[c]), x1 = Math.max(pos[a], pos[b], pos[c]), z0 = Math.min(pos[a + 2], pos[b + 2], pos[c + 2]), z1 = Math.max(pos[a + 2], pos[b + 2], pos[c + 2]);
    for (let i = Math.floor(x0 / CELL); i <= Math.floor(x1 / CELL); i++) for (let k = Math.floor(z0 / CELL); k <= Math.floor(z1 / CELL); k++) { const q = `${i},${k}`; let L = G.get(q); if (!L) G.set(q, (L = [])); L.push(t); }
  }
  return (x, z, y) => {
    let best = null, over = false; for (const t of G.get(`${Math.floor(x / CELL)},${Math.floor(z / CELL)}`) ?? []) { const h = at(pos, T[t * 3], T[t * 3 + 1], T[t * 3 + 2], x, z); if (h === null) continue; if (h > y) over = true; else if (best === null || h > best) best = h; }
    return { best, over };
  };
}
/** Height of a triangle at (x, z), or null beside it. */
function at(p, a, b, c, x, z) {
  const d = (p[b + 2] - p[c + 2]) * (p[a] - p[c]) + (p[c] - p[b]) * (p[a + 2] - p[c + 2]); if (Math.abs(d) < 1e-9) return null; const u = ((p[b + 2] - p[c + 2]) * (x - p[c]) + (p[c] - p[b]) * (z - p[c + 2])) / d, v = ((p[c + 2] - p[a + 2]) * (x - p[c]) + (p[a] - p[c]) * (z - p[c + 2])) / d;
  return u < -1e-6 || v < -1e-6 || u + v > 1 + 1e-6 ? null : u * p[a + 1] + v * p[b + 1] + (1 - u - v) * p[c + 1];
}
/** Flat faces that look up, those that share a corner together: [[{i: first of its three indices, area}]]. */
function flats(P, I, skip) {
  const key = (v) => spot(P, v), up = [];
  for (let i = 0; i < I.length; i += 3) { if (skip?.(I[i])) continue; const a = I[i] * 3, b = I[i + 1] * 3, c = I[i + 2] * 3, ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2], nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx, l = Math.hypot(nx, ny, nz); if (l > 1e-6 && ny / l > FLAT) up.push({ i, area: l / 2 }); }
  const root = new Map(), find = (k) => { while (root.get(k) !== k) { root.set(k, root.get(root.get(k))); k = root.get(k); } return k; }; for (const t of up) { const K = [0, 1, 2].map((q) => key(I[t.i + q])); for (const k of K) if (!root.has(k)) root.set(k, k); root.set(find(K[1]), find(K[0])); root.set(find(K[2]), find(K[0])); t.k = K[0]; }
  const groups = new Map(); for (const t of up) { const g = find(t.k); let L = groups.get(g); if (!L) groups.set(g, (L = [])); L.push(t); } return [...groups.values()];
}
/** Samples f(x, z, height) all over a group, not more than some five hundred; returns their distance. */
function over(P, I, L, f) {
  const step = Math.min(3, Math.max(0.7, Math.sqrt(L.reduce((a, t) => a + t.area, 0) / 500))); for (const t of L) { const a = I[t.i] * 3, b = I[t.i + 1] * 3, c = I[t.i + 2] * 3, x0 = Math.min(P[a], P[b], P[c]), x1 = Math.max(P[a], P[b], P[c]), z0 = Math.min(P[a + 2], P[b + 2], P[c + 2]), z1 = Math.max(P[a + 2], P[b + 2], P[c + 2]);
    for (let x = Math.ceil(x0 / step) * step; x <= x1; x += step) for (let z = Math.ceil(z0 / step) * step; z <= z1; z += step) { const y = at(P, a, b, c, x + 0.013, z + 0.017); if (y !== null) f(x + 0.013, z + 0.017, y); } }
  return step;
}
/**
 * Many a flat roof of the middle level is a lid at the top of its parapet as well, and near the visitor that level throws the shadows on the finest one:
 * whole roofs under a drone stood in the shade of a lid nobody sees. Such a roof goes down to where the finest level has it. What stands on it grows
 * down with it, the walls of the house keep their height, and the parapet gets the inner side it never needed. Triangles stay in their places in the
 * list (backs.mjs counts on it); the new ones come at the end.
 * @param r a level {pos, nrm, uv, em, all}  @param fine the finest one  @param skip materials one sees through
 */
export function settle(r, fine, skip = new Set()) {
  const P = r.pos, I = r.all, groups = flats(P, I, (v) => skip.has(r.em[v * 4])), from = [], down = [], steep = [], more = [], out = Uint32Array.from(I); let see = null, upright = null, sunk = 0;
  /* does an upright face that looks towards (nx, nz) run through this point? */ const wall = (x, y, z, nx, nz) => { upright ??= walls(P, I); for (const w of upright.get(`${Math.floor(x / CELL)},${Math.floor(z / CELL)}`) ?? []) if (w.n[0] * nx + w.n[2] * nz > 0.95 && Math.abs(w.n[0] * x + w.n[1] * y + w.n[2] * z - w.d) < 0.04 && inside(P, w, x, y, z)) return true; return false; };
  for (const L of groups) {
    if (L.reduce((a, t) => a + t.area, 0) < 3) continue; see ??= surface(fine.pos, fine.all.filter((_, i) => !skip.has(fine.em[fine.all[i - (i % 3)] * 4]))); const H = []; let all = 0;
    const step = over(P, I, L, (x, z, y) => { const q = see(x, z, y + 0.02); if (q.over || q.best === null) return; all++; if (y - q.best > SLACK && y - q.best < 1.5) H.push(y - q.best); }); if (H.length * step * step < 2.5 || H.length < all * 0.05) continue;
    H.sort((a, b) => a - b); const deep = H[Math.floor(H.length * 0.9)] + 0.02, mine = new Set(L.map((t) => t.i)), to = new Map(), low = (v, wall) => { let w = to.get(v); if (w === undefined) { to.set(v, (w = P.length / 3 + from.length)); from.push(v); down.push(deep); steep.push(wall); } return w; }; let y0 = 1e9, y1 = -1e9; sunk++;
    for (const t of L) for (let q = 0; q < 3; q++) { const v = I[t.i + q]; y0 = Math.min(y0, P[v * 3 + 1]); y1 = Math.max(y1, P[v * 3 + 1]); out[t.i + q] = low(v, false); }
    const on = (x, z) => { for (const t of L) { const h = at(P, I[t.i] * 3, I[t.i + 1] * 3, I[t.i + 2] * 3, x, z); if (h !== null) return h; } return null; };
    for (let i = 0; i < I.length; i += 3) {
      if (mine.has(i)) continue; const V = [I[i] * 3, I[i + 1] * 3, I[i + 2] * 3], Y = V.map((v) => P[v + 1]), y = Math.min(...Y); if (y < y0 - 0.02 || y > y1 + 0.02 || Math.max(...Y) < y + 0.05) continue;
      const [a, b, c] = V, ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2], nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx, l = Math.hypot(nx, ny, nz); if (!(l > 1e-9) || Math.abs(ny) > 0.5 * l) continue; const mx = (P[a] + P[b] + P[c]) / 3, mz = (P[a + 2] + P[b + 2] + P[c + 2]) / 3;
      V.forEach((v, q) => { if (Y[q] > y + 0.02) return; const h = on(P[v] + (nx / l) * 0.08 + (mx - P[v]) * 0.1, P[v + 2] + (nz / l) * 0.08 + (mz - P[v + 2]) * 0.1); if (h !== null && Math.abs(h - Y[q]) < 0.03) out[i + q] = low(I[i + q], true); }); /* a wall that stands on the lid and looks onto it */
    }
    const rim = new Map(); for (const t of L) for (let q = 0; q < 3; q++) { const a = I[t.i + q], b = I[t.i + ((q + 1) % 3)], ka = spot(P, a), kb = spot(P, b), k = ka < kb ? `${ka}|${kb}` : `${kb}|${ka}`; rim.has(k) ? rim.set(k, null) : rim.set(k, [a, b]); }
    for (const e of rim.values()) {
      if (!e) continue; const [a, b] = e, dx = P[b * 3] - P[a * 3], dz = P[b * 3 + 2] - P[a * 3 + 2], l = Math.hypot(dx, dz); if (l < 0.05) continue; const nx = dz / l, nz = -dx / l, x = (P[a * 3] + P[b * 3]) / 2, y = (P[a * 3 + 1] + P[b * 3 + 1]) / 2, z = (P[a * 3 + 2] + P[b * 3 + 2]) / 2;
      if (wall(x, y - deep / 2, z, nx, nz) || wall(x, y + 0.04, z, nx, nz)) continue;
      const u = (v) => (P[v * 3] * dx + P[v * 3 + 2] * dz) / l, far = r.em[a * 4] >= 200 && Math.max(Math.abs(u(a)), Math.abs(u(b))) > 250 ? Math.round((u(a) + u(b)) / 192) * 96 : 0; /* beyond 256 m the short program takes a material from 200 on for a pane (format.ts) */
      for (const [v, d] of [[a, 0], [b, 0], [b, deep], [a, deep]]) more.push([v, d, nx, nz, u(v) - far]);
    }
  }
  if (!from.length) return r; const n = P.length / 3, m = n + from.length, every = [...from, ...more.map((q) => q[0])], grow = (a, c) => { const b = new a.constructor(a.length + every.length * c); b.set(a); every.forEach((v, i) => b.set(a.subarray(v * c, v * c + c), a.length + i * c)); return b; }, all = new Uint32Array(I.length + (more.length / 4) * 6), o = { ...r, pos: grow(P, 3), nrm: grow(r.nrm, 3), uv: grow(r.uv, 2), em: grow(r.em, 4), all, sunk, sides: more.length / 4 };
  from.forEach((_, i) => { o.pos[(n + i) * 3 + 1] -= down[i]; if (steep[i]) o.uv[(n + i) * 2 + 1] -= down[i]; }); all.set(out);
  more.forEach(([, d, nx, nz, u], i) => { const v = m + i; o.pos[v * 3 + 1] -= d; o.nrm.set([nx, 0, nz], v * 3); o.uv.set([u, o.pos[v * 3 + 1]], v * 2); }); for (let i = 0; i < more.length / 4; i++) { const v = m + i * 4; all.set([v, v + 1, v + 2, v, v + 2, v + 3], I.length + i * 6); } return o;
}
const spot = (P, v) => `${Math.round(P[v * 3] * 50)},${Math.round(P[v * 3 + 1] * 50)},${Math.round(P[v * 3 + 2] * 50)}`;
/** Upright triangles in a grid. */
function walls(P, I) {
  const G = new Map(); for (let i = 0; i < I.length; i += 3) { const v = [I[i] * 3, I[i + 1] * 3, I[i + 2] * 3], [a, b, c] = v, e = [0, 1, 2].map((k) => P[b + k] - P[a + k]), f = [0, 1, 2].map((k) => P[c + k] - P[a + k]), x = [e[1] * f[2] - e[2] * f[1], e[2] * f[0] - e[0] * f[2], e[0] * f[1] - e[1] * f[0]], l = Math.hypot(...x); if (!(l > 1e-9) || Math.abs(x[1]) > 0.3 * l) continue; const nn = x.map((q) => q / l), w = { v, n: nn, d: nn[0] * P[a] + nn[1] * P[a + 1] + nn[2] * P[a + 2] };
    const lo = (k) => Math.floor((Math.min(P[a + k], P[b + k], P[c + k]) - 0.05) / CELL), hi = (k) => Math.floor((Math.max(P[a + k], P[b + k], P[c + k]) + 0.05) / CELL); for (let p = lo(0); p <= hi(0); p++) for (let q = lo(2); q <= hi(2); q++) { const k = `${p},${q}`; let M = G.get(k); if (!M) G.set(k, (M = [])); M.push(w); } }
  return G;
}
/** Is the point, which lies in the plane of the upright triangle, inside it? */
function inside(P, w, x, y, z) {
  const ux = w.n[2], uz = -w.n[0], S = w.v.map((v) => [P[v] * ux + P[v + 2] * uz, P[v + 1]]), p = [x * ux + z * uz, y], side = (a, b) => (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]), d = [side(S[0], S[1]), side(S[1], S[2]), side(S[2], S[0])]; return d.every((q) => q > -1e-3) || d.every((q) => q < 1e-3);
}
/** @param s the solids {pos, idx}  @param pos @param idx the house one sees  @returns the solids with their lids under the roofs; `sunk` = [square metres, metres] of every lid that moved */
export function lids(s, pos, idx) {
  const P = s.pos, I = s.idx, sunk = []; if (!I.length || !idx?.length) return { ...s, sunk }; const groups = flats(P, I); if (!groups.length) return { ...s, sunk };
  /* where the wall under a corner of a lid ends: by the triangles of the same solid, for its neighbours often share the corner */ const foot = new Map(); for (let i = 0; i < I.length; i += 3) for (let q = 0; q < 3; q++) for (let r = 0; r < 3; r++) { const v = I[i + q], w = I[i + r]; if (P[w * 3 + 1] < P[v * 3 + 1] - 0.5 && Math.abs(P[v * 3] - P[w * 3]) < 0.02 && Math.abs(P[v * 3 + 2] - P[w * 3 + 2]) < 0.02) foot.set(v, Math.max(foot.get(v) ?? -1e9, P[w * 3 + 1])); }
  let see = null; const more = [], out = Uint32Array.from(I); let n = P.length / 3;
  for (const L of groups) {
    const area = L.reduce((a, t) => a + t.area, 0); if (area < 3) continue; see ??= surface(pos, idx); const V = new Set(); for (const t of L) for (let q = 0; q < 3; q++) V.add(I[t.i + q]);
    const H = []; let all = 0; const step = over(P, I, L, (x, z, y) => { all++; const r = see(x, z, y + 0.35); if (!r.over && r.best !== null && y - r.best > NEAR && y - r.best < DEEP) H.push(y - r.best); });
    if (H.length < 2 || H.length * step * step < 2.5 || H.length < all * 0.004) continue; H.sort((a, b) => b - a); const deep = H[Math.floor(H.length * 0.01)] + UNDER; /* a lid that follows a sloping deck goes down as a whole */
    const to = new Map(); for (const v of V) { to.set(v, n++); more.push(P[v * 3], Math.max(P[v * 3 + 1] - deep, (foot.get(v) ?? -1e9) + 0.2), P[v * 3 + 2]); } for (const t of L) for (let q = 0; q < 3; q++) out[t.i + q] = to.get(I[t.i + q]); sunk.push([Math.round(H.length * step * step), +(deep - UNDER).toFixed(2)]);
  }
  if (!more.length) return { ...s, sunk }; const q = new Float32Array(P.length + more.length); q.set(P); q.set(more, P.length); return { pos: q, idx: out, sunk };
}
/** Square metres of roof (faces that look up, seen from above) that a lid between lift and DEEP metres above them keeps in the dark. */
export function dark(s, pos, idx, lift = 0.55, step = 1.5) {
  if (!s.idx.length || !idx?.length) return 0; const lid = surface(s.pos, s.idx), see = surface(pos, idx); let x0 = 1e9, x1 = -1e9, z0 = 1e9, z1 = -1e9; for (let i = 0; i < s.pos.length; i += 3) { x0 = Math.min(x0, s.pos[i]); x1 = Math.max(x1, s.pos[i]); z0 = Math.min(z0, s.pos[i + 2]); z1 = Math.max(z1, s.pos[i + 2]); }
  let n = 0; for (let x = x0; x < x1; x += step) for (let z = z0; z < z1; z += step) { const r = see(x + 0.013, z + 0.017, 1e6).best; if (r === null) continue; const l = lid(x + 0.013, z + 0.017, 1e6).best; if (l !== null && l - r > lift && l - r < DEEP) n++; } return Math.round(n * step * step);
}
