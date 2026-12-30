// One building: .cache/buildings/<slug>.npz → arrays in the runtime's vertex format, three levels of detail, cut into pieces that can be culled one by one.
import { MeshoptEncoder } from 'meshoptimizer/encoder';
import { along, tops } from './along.mjs';
import { double } from './backs.mjs';
import { apart } from './layers.mjs';
import { readNpz } from './npz.mjs';
import { lids, settle } from './lids.mjs';
import { occluder, open } from './occluder.mjs';
import { bars, code, panes, sash } from './sash.mjs';
import { encodeSheets, sheets } from './sheets.mjs';

const PIECE = [7000, 1800, 1e9]; // triangles per piece of each level
const hash = (a, b, c = 0) => { let h = (a * 374761393 + b * 668265263 + c * 2147483647) | 0; h = Math.imul(h ^ (h >>> 13), 1274126177); return (h ^ (h >>> 16)) >>> 0; };

/** Rooms, windows and panes: turns the kit's glass attributes into what the glass shader needs (see src/world/buildings/format.ts). */
function glassAttributes(F, U, tris, pos, nrm, uv, em, meta, kind, bar, L) {
  const n = pos.length / 3, parent = new Int32Array(n).fill(-1), find = (i) => { while (parent[i] !== i) i = parent[i] = parent[parent[i]]; return i; };
  for (const v of tris) if (parent[v] < 0) parent[v] = v;
  for (let t = 0; t < tris.length; t += 3) { const a = find(tris[t]), b = find(tris[t + 1]), c = find(tris[t + 2]); parent[b] = a; parent[find(c)] = a; }
  const panes = new Map();
  for (const v of new Set(tris)) { const r = find(v); let p = panes.get(r); if (!p) panes.set(r, p = { v: [], u0: 1e9, u1: -1e9, v0: 1e9, v1: -1e9, n: [0, 0, 0], y: 0, s: 0 }); p.v.push(v); }
  const list = [...panes.values()];
  for (const p of list) {
    for (const v of p.v) for (let k = 0; k < 3; k++) p.n[k] += nrm[v * 3 + k]; const l = Math.hypot(...p.n) || 1; p.n = p.n.map((x) => x / l); const T = F.uAxis(...p.n); let mu = 0, mt = 0, c = 0;
    for (const v of p.v) { mu += uv[v * 2] / p.v.length; mt += (pos[v * 3] * T[0] + pos[v * 3 + 1] * T[1] + pos[v * 3 + 2] * T[2]) / p.v.length; }
    for (const v of p.v) c += (uv[v * 2] - mu) * (pos[v * 3] * T[0] + pos[v * 3 + 1] * T[1] + pos[v * 3 + 2] * T[2] - mt); p.f = c < 0 ? -1 : 1; let fl = 0;
    for (const v of p.v) { const u = uv[v * 2] * p.f, w = uv[v * 2 + 1]; if (u < p.u0) p.u0 = u; if (u > p.u1) p.u1 = u; if (w < p.v0) p.v0 = w; if (w > p.v1) p.v1 = w; fl += (pos[v * 3 + 1] - w) / p.v.length; }
    p.floor = fl; p.seed = em[p.v[0] * 4 + 2]; p.tint = em[p.v[0] * 4 + 1]; p.mat = em[p.v[0] * 4]; p.bar = bar?.get(p.v[0]); p.key = `${p.seed}|${p.tint}|${Math.round(p.floor * 2)}|${p.f}|${Math.abs(p.n[1]) > 0.6 ? 1 : 0}`;
  }
  const out = { uv: new Float32Array(n * 2), room: new Float32Array(n * 3), em: new Uint8Array(n * 4), aux: new Uint8Array(n) }, groups = new Map(); for (const p of list) { const g = groups.get(p.key); g ? g.push(p) : groups.set(p.key, [p]); }
  const floors = (meta.floors ?? []).map((f) => f + (meta.datum ?? 0)).sort((a, b) => a - b);
  const room = (R) => { // panes of one room, sorted by u
    let u0 = 1e9, u1 = -1e9, head = 0; for (const p of R) { u0 = Math.min(u0, p.u0); u1 = Math.max(u1, p.u1); head = Math.max(head, p.v1); }
    const a = R[0], name = U.useOfTint(a.tint) ?? (kind === 'house' ? 'house' : kind === 'dorm' ? 'bedroom' : kind === 'church' ? 'hall' : ['office', 'office', 'office', 'classroom', 'lounge'][a.seed % 5]), use = U.USES[name], index = U.USE_NAMES.indexOf(name), stained = a.mat === 41;
    const span = u1 - u0, cells = Math.max(1, Math.round(span / (use.width * 1.25))), W = Math.min(cells > 1 ? span / cells : Math.max(span + 0.7, use.width), 31), mid = cells > 1 ? u0 + W / 2 : (u0 + u1) / 2;
    const above = floors.find((f) => f > a.floor + 1.6), H = Math.min(Math.max(above !== undefined ? above - a.floor - 0.45 : 2.95, head + 0.12, 2.5), 15.8);
    // windows: panes less than a mullion apart
    const win = R.map((_, i) => i), root = (i) => { while (win[i] !== i) i = win[i] = win[win[i]]; return i; };
    for (let i = 0; i < R.length; i++) for (let j = i + 1; j < R.length; j++) { const p = R[i], q = R[j]; if (q.u0 > p.u1 + 0.2) { if (q.u0 > p.u1 + 4) break; continue; } if (p.u0 < q.u1 + 0.2 && p.v0 < q.v1 + 0.2 && q.v0 < p.v1 + 0.2) win[root(j)] = root(i); }
    const W2 = new Map(); R.forEach((p, i) => { const r = root(i), w = W2.get(r); if (!w) W2.set(r, { i: W2.size, u0: p.u0, u1: p.u1, v1: p.v1 }); else { w.u0 = Math.min(w.u0, p.u0); w.u1 = Math.max(w.u1, p.u1); w.v1 = Math.max(w.v1, p.v1); } });
    R.forEach((p, i) => {
      const w = W2.get(root(i)), number = hash(a.seed, w.i, Math.round((L > 1 && !U.useOfTint(a.tint) ? a.floor + p.v0 : a.floor) * 2)) & 255, pane = p.bar?.[1] ?? hash(Math.round((p.u0 - u0) * 20), Math.round(p.v0 * 20), a.seed) & 15, c = stained ? (w.u0 + w.u1) / 2 : mid;
      for (const v of p.v) {
        const u = uv[v * 2] * p.f, h = uv[v * 2 + 1], px = Math.round((u - p.u0) / Math.max(p.u1 - p.u0, 1e-3) * 3), py = Math.round((h - p.v0) / Math.max(p.v1 - p.v0, 1e-3) * 3);
        out.uv[v * 2] = u - c; out.uv[v * 2 + 1] = h; out.room.set([W, p.bar ? Math.min(Math.max(Math.ceil(H), 1), 15) + p.bar[2] / 16 : H, Math.min(w.v1, 15.8)], v * 3); out.em.set([p.bar?.[0] ?? p.mat, index | Math.round(em[v * 4 + 3] / 17) << 4, a.seed, number], v * 4); out.aux[v] = px | py << 2 | pane << 4;
      }
    });
  };
  for (const g of groups.values()) {
    g.sort((p, q) => p.u0 - q.u0); let from = 0, end = g[0].u1;
    for (let i = 1; i <= g.length; i++) { const p = g[i], q = g[i - 1]; if (p && p.u0 < end + 3.5 && p.n[0] * q.n[0] + p.n[1] * q.n[1] + p.n[2] * q.n[2] > 0.8) { end = Math.max(end, p.u1); continue; } room(g.slice(from, i)); from = i; if (p) end = p.u1; }
  }
  return out;
}

/** The building's own axes: origin near its middle (whole centimetres), turned so that walls run along x and z. */
export function frameOf(meta, pos) {
  let lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (let i = 0; i < pos.length; i++) { const k = i % 3; lo[k] = Math.min(lo[k], pos[i]); hi[k] = Math.max(hi[k], pos[i]); } const a = ((meta.angle ?? 0) * Math.PI) / 180, f = new Float32Array([Math.cos(a), Math.sin(a), Math.round(lo[0] + hi[0]) / 2, Math.round(lo[1]), Math.round(lo[2] + hi[2]) / 2]);
  return { cos: f[0], sin: f[1], x: f[2], y: f[3], z: f[4] };
}

/** Direction of u on the surface for every vertex, from the texture coordinates of the triangles round it. */
export function tangents(F, tris, pos, nrm, uv, aux) {
  const n = pos.length / 3, t = new Float32Array(n * 3), m = new Float32Array(n);
  for (let i = 0; i < tris.length; i += 3) {
    const [a, b, c] = [tris[i], tris[i + 1], tris[i + 2]], u1 = uv[b * 2] - uv[a * 2], v1 = uv[b * 2 + 1] - uv[a * 2 + 1], u2 = uv[c * 2] - uv[a * 2], v2 = uv[c * 2 + 1] - uv[a * 2 + 1], det = u1 * v2 - u2 * v1; if (Math.abs(det) < 1e-9) continue; const s = Math.sign(det);
    for (let k = 0; k < 3; k++) { const d = ((pos[b * 3 + k] - pos[a * 3 + k]) * v2 - (pos[c * 3 + k] - pos[a * 3 + k]) * v1) * s; t[a * 3 + k] += d; t[b * 3 + k] += d; t[c * 3 + k] += d; } m[a] += det; m[b] += det; m[c] += det;
  }
  for (let i = 0; i < n; i++) { const l = Math.hypot(t[i * 3], t[i * 3 + 1], t[i * 3 + 2]); if (l > 1e-12) aux[i] = F.packTangent([nrm[i * 3], nrm[i * 3 + 1], nrm[i * 3 + 2]], [t[i * 3] / l, t[i * 3 + 1] / l, t[i * 3 + 2] / l], m[i] < 0); }
}

/** Which triangles look up and belong to a floor: together, joined at their edges, they are a surface more than 0.9 m wide on average. A long thin triangle of a terrace is not a sill, however near it lies to the wall. */
function floors(tris, pos, f) {
  const n = tris.length / 3, up = [], root = new Int32Array(n).fill(-1), find = (i) => { while (root[i] !== i) i = root[i] = root[root[i]]; return i; }, ids = new Map(), id = (v) => { const k = `${Math.round(pos[v * 3] * 250)},${Math.round(pos[v * 3 + 1] * 250)},${Math.round(pos[v * 3 + 2] * 250)}`; let i = ids.get(k); if (i === undefined) ids.set(k, (i = ids.size)); return i; }, edges = new Map(), out = new Uint8Array(n);
  for (let t = 0; t < n; t++) if (f[t * 3 + 1] > 0.9) { up.push(t); root[t] = t; }
  for (const t of up) { const v = [0, 1, 2].map((k) => id(tris[t * 3 + k])); for (let k = 0; k < 3; k++) { const a = Math.min(v[k], v[(k + 1) % 3]), b = Math.max(v[k], v[(k + 1) % 3]), p = tris[t * 3 + k] * 3, q = tris[t * 3 + (k + 1) % 3] * 3; if (a === b) continue; const e = a * 4194304 + b, o = edges.get(e); if (o) { o.n++; root[find(t)] = find(o.t); } else edges.set(e, { t, n: 1, l: Math.hypot(pos[p] - pos[q], pos[p + 1] - pos[q + 1], pos[p + 2] - pos[q + 2]) }); } }
  const area = new Map(), rim = new Map(); for (const e of edges.values()) if (e.n === 1) { const r = find(e.t); rim.set(r, (rim.get(r) ?? 0) + e.l); }
  for (const t of up) { const [p, q, r] = [0, 1, 2].map((k) => tris[t * 3 + k] * 3), g = find(t); area.set(g, (area.get(g) ?? 0) + Math.abs((pos[q] - pos[p]) * (pos[r + 2] - pos[p + 2]) - (pos[q + 2] - pos[p + 2]) * (pos[r] - pos[p])) / 2); }
  for (const t of up) { const g = find(t); if (2 * area.get(g) > 0.9 * (rim.get(g) ?? 1e-9)) out[t] = 1; }
  return out;
}

/**
 * Sills, reveals and mouldings belong to a wall; when that wall faces away from the sun they cannot be lit either, which a shadow map with texels of
 * several centimetres does not know. For every triangle: 0 = free, else where the wall's normal lies as seen from the face: 1 | 2 = ± direction of u,
 * 3 | 4 = ± horizontal part of its normal, 5 | 6 = ± horizontal part of normal × u.
 */
function parentWalls(F, tris, pos, nrm, aux) {
  const n = tris.length / 3, code = new Uint8Array(n), c = new Float32Array(n * 3), f = new Float32Array(n * 3), walls = new Map(), of = new Array(n);
  for (let t = 0; t < n; t++) {
    const [p, q, r] = [tris[t * 3] * 3, tris[t * 3 + 1] * 3, tris[t * 3 + 2] * 3], e = [0, 1, 2].map((k) => pos[q + k] - pos[p + k]), g = [0, 1, 2].map((k) => pos[r + k] - pos[p + k]), m = [e[1] * g[2] - e[2] * g[1], e[2] * g[0] - e[0] * g[2], e[0] * g[1] - e[1] * g[0]], l = Math.hypot(...m) || 1;
    for (let k = 0; k < 3; k++) { c[t * 3 + k] = (pos[p + k] + pos[q + k] + pos[r + k]) / 3; f[t * 3 + k] = m[k] / l; } if (Math.abs(m[1] / l) > 0.12) continue;
    const az = Math.round(Math.atan2(m[2], m[0]) / (Math.PI / 60)), a = az * (Math.PI / 60), x = Math.cos(a), z = Math.sin(a), d = c[t * 3] * x + c[t * 3 + 2] * z, key = `${(az + 120) % 120}|${Math.round(d * 5)}`;
    let w = walls.get(key); if (!w) walls.set(key, w = { x, z, d: 0, area: 0, u0: 1e9, u1: -1e9, y0: 1e9, y1: -1e9 }); w.area += l / 2; w.d += (d * l) / 2; of[t] = w; (w.t ??= []).push([t, l / 2, (d * l) / 2]);
    for (const v of [p, q, r]) { const u = pos[v + 2] * x - pos[v] * z; w.u0 = Math.min(w.u0, u); w.u1 = Math.max(w.u1, u); w.y0 = Math.min(w.y0, pos[v + 1]); w.y1 = Math.max(w.y1, pos[v + 1]); }
  }
  // parts of one plane more than a metre apart are walls of their own: the end of a wing and a bay at the back are not one big, almost empty wall
  for (const [key, { x, z, t: T }] of [...walls]) {
    walls.delete(key); let g = null, i = 0; const R = T.map(([t, area, d]) => { const v = [0, 1, 2].map((k) => tris[t * 3 + k] * 3), u = v.map((q) => pos[q + 2] * x - pos[q] * z), y = v.map((q) => pos[q + 1]); return { t, area, d, u0: Math.min(...u), u1: Math.max(...u), y0: Math.min(...y), y1: Math.max(...y) }; }).sort((p, q) => p.u0 - q.u0);
    for (const o of R) { if (!g || o.u0 > g.u1 + 1) walls.set(`${key}|${i++}`, (g = { x, z, d: 0, area: 0, u0: 1e9, u1: -1e9, y0: 1e9, y1: -1e9 })); g.area += o.area; g.d += o.d; g.u0 = Math.min(g.u0, o.u0); g.u1 = Math.max(g.u1, o.u1); g.y0 = Math.min(g.y0, o.y0); g.y1 = Math.max(g.y1, o.y1); of[o.t] = g; }
  }
  const big = [...walls.values()].filter((w) => w.area > 5 && w.y1 - w.y0 > 2.4 && w.u1 - w.u0 > 1 && w.area > 0.12 * (w.y1 - w.y0) * (w.u1 - w.u0)); for (const w of big) { w.d /= w.area; w.cells = new Set(); }
  // where the wall really is, in cells of 0.8 m: other things far from it may lie in its plane, for example the steps next to a tower
  const CELL = 0.8, cell = (i, j) => (i + 4096) * 8192 + j + 4096;
  for (let t = 0; t < n; t++) {
    const w = of[t]; if (!w?.cells) continue; const P = [0, 1, 2].map((k) => { const v = tris[t * 3 + k] * 3; return [(pos[v + 2] * w.x - pos[v] * w.z) / CELL, pos[v + 1] / CELL]; }), lo = [0, 1].map((k) => Math.floor(Math.min(P[0][k], P[1][k], P[2][k]))), hi = [0, 1].map((k) => Math.floor(Math.max(P[0][k], P[1][k], P[2][k])));
    const turn = Math.sign((P[1][0] - P[0][0]) * (P[2][1] - P[0][1]) - (P[1][1] - P[0][1]) * (P[2][0] - P[0][0])) || 1, E = [0, 1, 2].map((k) => { const a = P[k], b = P[(k + 1) % 3], x = -(b[1] - a[1]) * turn, y = (b[0] - a[0]) * turn; return [x, y, -(x * a[0] + y * a[1]) + Math.max(x, 0) + Math.max(y, 0)]; });
    for (let i = lo[0]; i <= hi[0]; i++) for (let j = lo[1]; j <= hi[1]; j++) if (E.every(([x, y, d]) => x * i + y * j + d >= 0)) w.cells.add(cell(i, j));
  }
  const there = (w, u, y) => { const i = Math.floor(u / CELL), j = Math.floor(y / CELL); for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) if (w.cells.has(cell(i + a, j + b))) return true; return false; };
  /** A jamb or a moulding stays near its wall with all three corners; a roof only crosses the plane of the wall. */
  const small = (t, w) => { for (let k = 0; k < 3; k++) { const v = tris[t * 3 + k] * 3, s = pos[v] * w.x + pos[v + 2] * w.z - w.d; if (s < -1.6 || s > 1.2) return false; } return true; };
  /** Height of a triangle over its longest side. */
  const wide = (t) => { const [p, q, r] = [0, 1, 2].map((k) => tris[t * 3 + k] * 3), len = (a, b) => Math.hypot(pos[a] - pos[b], pos[a + 1] - pos[b + 1], pos[a + 2] - pos[b + 2]), a = len(p, q), b = len(q, r), d = len(r, p), h = (a + b + d) / 2; return (2 * Math.sqrt(Math.max(0, h * (h - a) * (h - b) * (h - d)))) / Math.max(a, b, d, 1e-9); };
  const pick = new Array(n).fill(null), floor = floors(tris, pos, f);
  for (let t = 0; t < n; t++) {
    const x = c[t * 3], y = c[t * 3 + 1], z = c[t * 3 + 2], nx = f[t * 3], ny = f[t * 3 + 1], nz = f[t * 3 + 2]; let best = null, near = 1e9;
    // a face that lies in a big wall is that wall, even where the plane of another one comes closer
    for (const w of big) { if (y > w.y1 + 0.1 || y < w.y0 - 0.3) continue; const s = x * w.x + z * w.z - w.d; if (s < -0.8 || s > 0.6) continue; const u = z * w.x - x * w.z; if (u < w.u0 || u > w.u1) continue; if (Math.abs(s) < 0.15 && nx * w.x + nz * w.z > 0.94) { best = null; break; } if (!small(t, w)) continue; if (y <= w.y1 - 0.6 && Math.abs(s) < near && there(w, u, y)) { near = Math.abs(s); best = w; } }
    if (!best || floor[t] || nx * best.x + nz * best.z > 0.94 || wide(t) > 0.9 || (nx * best.x + nz * best.z < -0.3 && (of[t]?.area ?? 0) > 2.5)) continue;   // a terrace, a landing, the back of a parapet: the sun finds them without this wall
    pick[t] = best;
  }
  const whole = new Set(big), votes = new Map(), size = (t) => { const [p, q, r] = [0, 1, 2].map((k) => tris[t * 3 + k] * 3), e = [0, 1, 2].map((k) => pos[q + k] - pos[p + k]), g = [0, 1, 2].map((k) => pos[r + k] - pos[p + k]); return Math.hypot(e[1] * g[2] - e[2] * g[1], e[2] * g[0] - e[0] * g[2], e[0] * g[1] - e[1] * g[0]); };
  for (let t = 0; t < n; t++) { const w = of[t]; if (!w || whole.has(w)) continue; let v = votes.get(w); if (!v) votes.set(w, (v = new Map())); v.set(pick[t], (v.get(pick[t]) ?? 0) + size(t)); }
  for (const [w, v] of votes) w.vote = [...v].reduce((a, b) => (b[1] > a[1] ? b : a))[0];
  for (let t = 0; t < n; t++) {
    const w = of[t], best = w && !whole.has(w) ? w.vote : pick[t]; if (!best) continue;
    const v = tris[t * 3], N = [nrm[v * 3], nrm[v * 3 + 1], nrm[v * 3 + 2]], a = F.uAxis(...N), b = [N[1] * a[2] - N[2] * a[1], N[2] * a[0] - N[0] * a[2], N[0] * a[1] - N[1] * a[0]], g = ((aux[v] & 127) * 2 * Math.PI) / 128, T = [0, 1, 2].map((k) => a[k] * Math.cos(g) + b[k] * Math.sin(g)), B = [N[1] * T[2] - N[2] * T[1], 0, N[0] * T[1] - N[1] * T[0]];
    let top = 0.9; for (const [k, h] of [[1, T], [3, N], [5, B]]) { const l = Math.hypot(h[0], h[2]); if (l < 0.25) continue; const d = (h[0] * best.x + h[2] * best.z) / l; if (Math.abs(d) > top) { top = Math.abs(d); code[t] = d > 0 ? k : k + 1; } }
  }
  return code;
}

/** The same code for the turned copy w of a vertex v (backs.mjs): it belongs to the same wall, but its own directions are others. */
function turned(F, code, v, w, nrm, aux) {
  if (!code) return 0; const k = (code - 1) >> 1, dir = (i) => { const N = [nrm[i * 3], nrm[i * 3 + 1], nrm[i * 3 + 2]], a = F.uAxis(...N), b = [N[1] * a[2] - N[2] * a[1], N[2] * a[0] - N[0] * a[2], N[0] * a[1] - N[1] * a[0]], g = ((aux[i] & 127) * 2 * Math.PI) / 128, T = [0, 1, 2].map((q) => a[q] * Math.cos(g) + b[q] * Math.sin(g)); return [T, N, [N[1] * T[2] - N[2] * T[1], 0, N[0] * T[1] - N[1] * T[0]]][k]; };
  const p = dir(v), q = dir(w), same = p[0] * q[0] + p[2] * q[2] > 0; return 2 * k + (same === (code % 2 === 1) ? 1 : 2);
}

/** Cut a set of triangles into pieces: by the side of the building they stand on (so that the far sides can be skipped), then by halving the longest side of the box. */
function pieces(tris, pos, limit, occ) {
  const n = tris.length / 3, c = new Float32Array(n * 3); for (let t = 0; t < n; t++) for (let k = 0; k < 3; k++) c[t * 3 + k] = (pos[tris[t * 3] * 3 + k] + pos[tris[t * 3 + 1] * 3 + k] + pos[tris[t * 3 + 2] * 3 + k]) / 3;
  const out = [], cut = (ids) => {
    if (ids.length <= limit) { if (ids.length) out.push(Uint32Array.from(ids).sort()); return; } let best = 0, size = -1; const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9];
    for (const t of ids) for (let k = 0; k < 3; k++) { const v = c[t * 3 + k]; if (v < lo[k]) lo[k] = v; if (v > hi[k]) hi[k] = v; } for (let k = 0; k < 3; k++) if (hi[k] - lo[k] > size) { size = hi[k] - lo[k]; best = k; }
    const s = Array.from(ids).sort((a, b) => c[a * 3 + best] - c[b * 3 + best]), h = s.length >> 1; cut(s.slice(0, h)); cut(s.slice(h));
  };
  const side = [[], [], [], [], []], [ox, oz, hu, hv, a, , top] = occ; if (!occ.length || n < 2500) { cut(Uint32Array.from({ length: n }, (_, i) => i)); return out; }
  for (let t = 0; t < n; t++) { const x = c[t * 3] - ox, z = c[t * 3 + 2] - oz, u = (x * Math.cos(a) - z * Math.sin(a)) / hu, v = (x * Math.sin(a) + z * Math.cos(a)) / hv, eu = (Math.abs(u) - 1) * hu, ev = (Math.abs(v) - 1) * hv; side[c[t * 3 + 1] > top && Math.max(eu, ev) < 0.3 ? 4 : eu > ev ? (u > 0 ? 0 : 1) : v > 0 ? 2 : 3].push(t); }
  for (const s of side) cut(s); return out;
}

/** The arrays of one level. A triangle has one material: corners that say something else get vertices of their own. */
function one(z, L) {
  const r = { pos: z[`pos${L}`].data, nrm: z[`nrm${L}`].data, uv: z[`uv${L}`].data, em: z[`em${L}`].data, all: z[`idx${L}`].data }, odd = []; for (let i = 0; i < r.all.length; i += 3) for (let k = 1; k < 3; k++) if (r.em[r.all[i + k] * 4] !== r.em[r.all[i] * 4]) odd.push(i + k, i);
  if (!odd.length) return r; const n = r.pos.length / 3, grow = (a, c) => { const b = new a.constructor(a.length + (odd.length / 2) * c); b.set(a); for (let i = 0; i < odd.length; i += 2) b.set(a.subarray(r.all[odd[i]] * c, r.all[odd[i]] * c + c), a.length + (i / 2) * c); return b; };
  const o = { pos: grow(r.pos, 3), nrm: grow(r.nrm, 3), uv: grow(r.uv, 2), em: grow(r.em, 4), all: Uint32Array.from(r.all) }; for (let i = 0; i < odd.length; i += 2) { o.em[(n + i / 2) * 4] = r.em[r.all[odd[i + 1]] * 4]; o.all[odd[i]] = n + i / 2; } return o;
}

/** @returns {{meta:any, levels:{n:number,aPos:Uint16Array,aUv:Uint16Array,aNrm:Int16Array,aEm:Uint8Array,idx:Uint32Array,chunks:number[][]}[], shadow:{pos:Float32Array,idx:Uint32Array}, col:{pos:Float32Array,idx:Uint32Array}}} */
export function convert(file, F, U, ground, kindOf, move, backs) {
  const z = readNpz(file), meta = JSON.parse(z.meta), kind = kindOf(meta), shift = (p) => { if (move) for (let i = 0; i < p.length; i += 3) { const x = p[i], q = p[i + 2]; p[i] = x * move.c - q * move.s + move.x; p[i + 2] = x * move.s + q * move.c + move.z; p[i + 1] += move.y; } return p; };
  if (move) { meta.datum = (meta.datum ?? 0) + move.y; }
  let frame = null; const soup = (k) => (z[`${k}_pos`] && z[`${k}_idx`] ? { pos: shift(Float32Array.from(z[`${k}_pos`].data)), idx: Uint32Array.from(z[`${k}_idx`].data) } : { pos: new Float32Array(0), idx: new Uint32Array(0) }), solid = soup('shadow'), shadow = solid.idx.length && z.pos0 ? lids(solid, shift(Float32Array.from(z.pos0.data)), z.idx0.data) : solid; if (move) meta.angle = (meta.angle ?? 0) - (Math.atan2(move.s, move.c) * 180) / Math.PI; const occ = occluder(solid, meta.angle ?? 0); let finest = null, fine = null, free = null, doubled = null, airy = false, roofs = null;
  const levels = [0, 1, 2].map((L) => {
    if (!z[`pos${L}`]) return null; let plain = one(z, L); for (let k = 0, elsewhere = new Set([F.CLEAR, ...F.WATER]); k < 2 && apart(plain, elsewhere, false, [1, 4, 8][L]).pairs; k++);   // faces in one plane; the second time for what the first one brought together
    if (L === 0) finest = move ? { ...plain, pos: Float32Array.from(plain.pos) } : plain; else if (L === 1 && finest) plain = settle(plain, finest, new Set([F.CLEAR]));
    const twin = backs?.[L]?.length ? double(plain, backs[L]) : null, own = twin ?? plain, pos = shift(own.pos), { nrm, uv, em, all } = own, n = pos.length / 3; if (move) for (let i = 0; i < nrm.length; i += 3) { const x = nrm[i], q = nrm[i + 2]; nrm[i] = x * move.c - q * move.s; nrm[i + 2] = x * move.s + q * move.c; }
    const fr = (frame ??= frameOf(meta, pos)), op = [], gl = [], wa = [], base = twin ? all.subarray(0, twin.first) : all, spot = twin ? new Int32Array(base.length / 3).fill(-1) : null, { drop, keep } = sheets(F, pos, em, base); if (L === 0) airy = open(occ, pos, base, meta.slug); if (keep.length) free ??= encodeSheets(F, { pos, nrm, em, all: base }, keep, fr);   // see-through panes leave all levels
    for (let i = 0; i < base.length; i += 3) { const a = all[i], b = all[i + 1], c = all[i + 2]; if (a === b || b === c || a === c || drop.has(i)) continue; if (spot) spot[i / 3] = op.length / 3; if (L > 0 && em[a * 4] === F.WATER[1] && em[a * 4 + 1] + em[b * 4 + 1] + em[c * 4 + 1] < 300) continue; (F.GLASS.has(em[a * 4]) ? gl : L === 0 && F.WATER.includes(em[a * 4]) ? wa : op).push(a, b, c); }
    // turned copies (backs.mjs) go the same way as the originals, but apart from them: they are no walls, no second panes and no bars of windows
    const op2 = [], gl2 = [], of = []; if (twin) { twin.from.forEach((t, k) => { const i = twin.first + k * 3, m = em[all[i] * 4]; if (spot[t] < 0 || F.WATER.includes(m)) return; if (F.GLASS.has(m)) gl2.push(all[i], all[i + 1], all[i + 2]); else { op2.push(all[i], all[i + 1], all[i + 2]); of.push(spot[t]); } }); doubled ??= { faces: 0, had: 0, moved: 0 }; doubled.faces += (op2.length + gl2.length) / 3; doubled.had += twin.had; doubled.moved += twin.moved; }
    if (gl.length && wa.length) throw new Error('water and windows need a model each'); const fall = (t) => em[wa[t * 3] * 4] === F.WATER[1], W = Array.from({ length: wa.length / 3 }, (_, t) => t).sort((a, b) => fall(a) - fall(b)).flatMap((t) => wa.slice(t * 3, t * 3 + 3));   // from afar: opaque, without the thin parts; near: level water first, so that falling water shows it
    const aux = new Uint8Array(n); if (L === 0) roofs = tops(pos, nrm, uv, em, op); else if (roofs) { const t = ((meta.angle ?? 0) * Math.PI) / 180; along(F, roofs, pos, nrm, uv, em, op, [Math.cos(t), 0, -Math.sin(t)], (v, d) => { aux[v] = F.packTangent([nrm[v * 3], nrm[v * 3 + 1], nrm[v * 3 + 2]], d, false); }); }
    const h = new Float32Array(n), uv2 = Float32Array.from(uv), em2 = Uint8Array.from(em); let room;
    tangents(F, W.length ? [...op, ...W] : op, pos, nrm, uv, aux); if (op2.length) tangents(F, op2, pos, nrm, uv, aux); for (let i = 0; i < n; i++) if (Math.abs(nrm[i * 3 + 1]) < 0.7) h[i] = Math.round((ground(pos[i * 3], pos[i * 3 + 2]) + 128) * 16) / 16;
    for (let i = 0; i < n; i++) if (F.PLAIN.has(em[i * 4])) { uv2[i * 2] = -F.U0; uv2[i * 2 + 1] = -F.V0; aux[i] = 0; }   // the shader takes them from the position
    if (L === 0) fine = { panes: panes(pos, gl), bars: bars(pos, em, op) }; const bar = new Map(); if (L > 0 && fine?.panes.length && gl.length) { const here = bars(pos, em, op); for (const p of panes(pos, gl)) { const c = code(F, em[[...p.v][0] * 4], sash(p, fine.panes, fine.bars, here), (id) => F.ALBEDO[id]); if (c) for (const v of p.v) bar.set(v, c); } }
    for (const T of [gl, gl2]) if (T.length) { const g = glassAttributes(F, U, T, pos, nrm, uv, em, meta, kind, T === gl ? bar : null, L); if (T === gl) room = g.room; else for (const v of new Set(T)) room.set(g.room.subarray(v * 3, v * 3 + 3), v * 3); for (let i = 0; i < T.length; i += 3) { const [p, q, r] = [T[i] * 3, T[i + 1] * 3, T[i + 2] * 3], e = [0, 1, 2].map((k) => pos[q + k] - pos[p + k]), f = [0, 1, 2].map((k) => pos[r + k] - pos[p + k]), c = [e[1] * f[2] - e[2] * f[1], e[2] * f[0] - e[0] * f[2], e[0] * f[1] - e[1] * f[0]], l = Math.hypot(...c); if (l > 1e-9) for (const v of [p, q, r]) for (let k = 0; k < 3; k++) nrm[v + k] = c[k] / l; } for (const v of new Set(T)) { uv2[v * 2] = g.uv[v * 2]; uv2[v * 2 + 1] = g.uv[v * 2 + 1]; aux[v] = g.aux[v]; em2.set(g.em.subarray(v * 4, v * 4 + 4), v * 4); } }
    // one record per distinct 24-byte vertex; opaque and glass vertices never mix
    const local = new Float32Array(n * 3), O2 = F.ORIGIN; for (let i = 0; i < n; i++) { const x = pos[i * 3] - fr.x, q = pos[i * 3 + 2] - fr.z; local[i * 3] = x * fr.cos - q * fr.sin + O2[0] + 2048; local[i * 3 + 1] = pos[i * 3 + 1] - fr.y + O2[1] + 4096; local[i * 3 + 2] = x * fr.sin + q * fr.cos + O2[2] + 2048; }
    const raw = { n, pos: local, nrm, uv: uv2, em: em2, aux }, a = F.encode({ ...raw, h }), b = room ? F.encode({ ...raw, room }) : a; for (let i = 0; i < n; i++) { const x = nrm[i * 3], q = nrm[i * 3 + 2]; F.oct(a.aNrm, i * 2, x * fr.cos - q * fr.sin, nrm[i * 3 + 1], x * fr.sin + q * fr.cos, 32767, 32); if (b !== a) b.aNrm.set(a.aNrm.subarray(i * 2, i * 2 + 2), i * 2); }
    const wall = L < 2 ? parentWalls(F, op, pos, nrm, aux) : null, key = new Map(), rec = [], pick = (e, v, g) => {
      const k = `${e.aPos[v * 4]},${e.aPos[v * 4 + 1]},${e.aPos[v * 4 + 2]},${e.aPos[v * 4 + 3]},${e.aUv[v * 4]},${e.aUv[v * 4 + 1]},${e.aUv[v * 4 + 2]},${e.aUv[v * 4 + 3]},${e.aNrm[v * 2]},${e.aNrm[v * 2 + 1]},${e.aEm[v * 4]},${e.aEm[v * 4 + 1]},${e.aEm[v * 4 + 2]},${e.aEm[v * 4 + 3]},${g}`;
      let r = key.get(k); if (r === undefined) { r = rec.length / 2; key.set(k, r); rec.push(v, g); } return r;
    };
    // g = 0…7 opaque with the code of its wall, 8 = glass
    const seen = Array.from({ length: 9 }, () => null), id = (v, g) => { const s = (seen[g] ??= new Int32Array(n).fill(-1)); return s[v] >= 0 ? s[v] : (s[v] = pick(g > 7 ? b : a, v, g)); }, clean = (t, code) => { const o = []; for (let i = 0; i < t.length; i += 3) { const g = code(i / 3), p = id(t[i], g), q = id(t[i + 1], g), r = id(t[i + 2], g); if (p !== q && q !== r && p !== r) o.push(p, q, r); } return o; };
    const O = clean(op, (t) => (wall ? wall[t] : 0)), backO = op2.length ? clean(op2, (t) => (wall ? turned(F, wall[of[t]], op[of[t] * 3], op2[t * 3], nrm, aux) : 0)) : [], G = W.length ? clean(W, () => 0) : clean(gl, () => 8), backG = gl2.length ? clean(gl2, () => 8) : [], m = rec.length / 2, P = new Float32Array(m * 3); for (let i = 0; i < m; i++) for (let k = 0; k < 3; k++) P[i * 3 + k] = pos[rec[i * 2] * 3 + k];
    const every = Uint32Array.from([...O, ...backO, ...G, ...backG]), split = (O.length + backO.length) / 3, odd = (t) => F.SPECIAL.has(em2[rec[every[t * 3] * 2] * 4]), parts = L === 0 || (L === 1 && every.length > 7200) ? pieces(every, P, PIECE[L], occ) : [Uint32Array.from({ length: every.length / 3 }, (_, i) => i)], idx = new Uint32Array(every.length), chunks = []; let at = 0;
    for (const p of parts) {
      const box = [1e9, 1e9, 1e9, -1e9, -1e9, -1e9], put = (sel) => {
        const sub = new Uint32Array(sel.length * 3); sel.forEach((t, i) => { for (let k = 0; k < 3; k++) { const v = every[t * 3 + k]; sub[i * 3 + k] = v; for (let c = 0; c < 3; c++) { box[c] = Math.min(box[c], P[v * 3 + c]); box[c + 3] = Math.max(box[c + 3], P[v * 3 + c]); } } });
        if (sub.length) { const local = new Map(), back = [], l2 = sub.map((v) => { let q = local.get(v); if (q === undefined) { q = back.length; local.set(v, q); back.push(v); } return q; }), r = MeshoptEncoder.reorderMesh(l2, true, true), inv = new Uint32Array(back.length); r[0].forEach((q, i) => { if (q !== 0xffffffff) inv[q] = back[i]; }); for (let i = 0; i < l2.length; i++) sub[i] = inv[l2[i]]; }
        idx.set(sub, at); at += sub.length; return sub.length;
      };
      // plain materials, those with patterns of their own (F.SPECIAL, another program), glass
      const s = at, o = put(p.filter((t) => t < split && !odd(t))), x = put(p.filter((t) => t < split && odd(t))), g = W.length ? put(p.filter((t) => t >= split && em2[rec[every[t * 3] * 2] * 4] !== F.WATER[1])) + put(p.filter((t) => t >= split && em2[rec[every[t * 3] * 2] * 4] === F.WATER[1])) : put(p.filter((t) => t >= split)); chunks.push([s, o, x, g, ...box]);
    }
    // vertices in the order of their first use
    const order = new Int32Array(m).fill(-1); let used = 0; for (let i = 0; i < idx.length; i++) { const v = idx[i]; if (order[v] < 0) order[v] = used++; idx[i] = order[v]; }
    const out = { n: used, aPos: new Uint16Array(used * 4), aUv: new Uint16Array(used * 4), aNrm: new Int16Array(used * 2), aEm: new Uint8Array(used * 4), idx, chunks, water: wa.length > 0 };
    for (let i = 0; i < m; i++) { const q = order[i]; if (q < 0) continue; const v = rec[i * 2], g = rec[i * 2 + 1], e = g > 7 ? b : a; for (let k = 0; k < 4; k++) { out.aPos[q * 4 + k] = e.aPos[v * 4 + k]; out.aUv[q * 4 + k] = e.aUv[v * 4 + k]; out.aEm[q * 4 + k] = e.aEm[v * 4 + k]; } if (g < 8) out.aEm[q * 4 + 3] |= g << 5; out.aNrm[q * 2] = e.aNrm[v * 2]; out.aNrm[q * 2 + 1] = e.aNrm[v * 2 + 1]; }
    return out;
  });
  if (move) for (const k of ['doors', 'lights', 'seats', 'views']) for (const p of meta[k] ?? []) { const x = p.x; p.x = x * move.c - p.z * move.s + move.x; p.z = x * move.s + p.z * move.c + move.z; p.y += move.y; }
  return { meta, kind, frame, occ: airy ? [] : occ, levels, panes: free, shadow: { pos: shadow.pos, idx: shadow.idx }, ...(z.col_idx?.data.length ? {} : { solid }), col: soup('col'), ...(doubled ? { backs: doubled } : {}) };
}
export const ready = MeshoptEncoder.ready;
