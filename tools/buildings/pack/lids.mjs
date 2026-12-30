// The solids that throw a house's shadow in the distance end in a flat lid at the top of the parapet (kit/walls.py). A flat roof lies lower than that,
// so it was in the shadow of a lid nobody can see: from the drone whole roofs turned blue black between 42 and 150 m.
// Such a lid goes down until all of it is under the roof. The walls stay as high as they were, and the lid still stops the light inside the house:
// what falls on the ground is the same as before, and the parapet throws its shadow on the roof.
const FLAT = 0.98, ROOF = 0.55, NEAR = 0.4, DEEP = 15, UNDER = 0.5, CELL = 4;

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
/** @param s the solids {pos, idx}  @param pos @param idx the house one sees  @returns the solids with their lids under the roofs; `sunk` = [square metres, metres] of every lid that moved */
export function lids(s, pos, idx) {
  const P = s.pos, I = s.idx, key = (v) => `${Math.round(P[v * 3] * 50)},${Math.round(P[v * 3 + 1] * 50)},${Math.round(P[v * 3 + 2] * 50)}`, up = [], sunk = []; if (!I.length || !idx?.length) return { ...s, sunk };
  for (let i = 0; i < I.length; i += 3) { const a = I[i] * 3, b = I[i + 1] * 3, c = I[i + 2] * 3, ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2], nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx, l = Math.hypot(nx, ny, nz); if (l > 1e-6 && ny / l > FLAT) up.push({ i, area: l / 2 }); }
  if (!up.length) return { ...s, sunk };
  // lids: flat triangles that share a corner
  const root = new Map(), find = (k) => { while (root.get(k) !== k) { root.set(k, root.get(root.get(k))); k = root.get(k); } return k; }; for (const t of up) { const K = [0, 1, 2].map((q) => key(I[t.i + q])); for (const k of K) if (!root.has(k)) root.set(k, k); root.set(find(K[1]), find(K[0])); root.set(find(K[2]), find(K[0])); t.k = K[0]; }
  const groups = new Map(); for (const t of up) { const g = find(t.k); let L = groups.get(g); if (!L) groups.set(g, (L = [])); L.push(t); }
  /* where the wall under a corner of a lid ends: by the triangles of the same solid, for its neighbours often share the corner */ const foot = new Map(); for (let i = 0; i < I.length; i += 3) for (let q = 0; q < 3; q++) for (let r = 0; r < 3; r++) { const v = I[i + q], w = I[i + r]; if (P[w * 3 + 1] < P[v * 3 + 1] - 0.5 && Math.abs(P[v * 3] - P[w * 3]) < 0.02 && Math.abs(P[v * 3 + 2] - P[w * 3 + 2]) < 0.02) foot.set(v, Math.max(foot.get(v) ?? -1e9, P[w * 3 + 1])); }
  let see = null; const more = [], out = Uint32Array.from(I); let n = P.length / 3;
  for (const L of groups.values()) {
    const area = L.reduce((a, t) => a + t.area, 0); if (area < 3) continue; see ??= surface(pos, idx); const V = new Set(); for (const t of L) for (let q = 0; q < 3; q++) V.add(I[t.i + q]);
    const step = Math.min(3, Math.max(0.7, Math.sqrt(area / 500))), H = []; let all = 0; for (const t of L) { const a = I[t.i] * 3, b = I[t.i + 1] * 3, c = I[t.i + 2] * 3, x0 = Math.min(P[a], P[b], P[c]), x1 = Math.max(P[a], P[b], P[c]), z0 = Math.min(P[a + 2], P[b + 2], P[c + 2]), z1 = Math.max(P[a + 2], P[b + 2], P[c + 2]);
      for (let x = Math.ceil(x0 / step) * step; x <= x1; x += step) for (let z = Math.ceil(z0 / step) * step; z <= z1; z += step) { const y = at(P, a, b, c, x + 0.013, z + 0.017); if (y === null) continue; all++; const r = see(x + 0.013, z + 0.017, y + 0.35); if (!r.over && r.best !== null && y - r.best > NEAR && y - r.best < DEEP) H.push(y - r.best); } }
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
