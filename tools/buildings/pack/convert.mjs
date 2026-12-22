// One building: .cache/buildings/<slug>.npz → arrays in the runtime's vertex format, three levels of detail, cut into pieces that can be culled one by one.
import { MeshoptEncoder } from 'meshoptimizer/encoder';
import { readNpz } from './npz.mjs';
import { occluder } from './occluder.mjs';

const GLASS = new Set([37, 38, 39, 40, 41]), PIECE = 7000; // triangles per piece of LOD0
const hash = (a, b, c = 0) => { let h = (a * 374761393 + b * 668265263 + c * 2147483647) | 0; h = Math.imul(h ^ (h >>> 13), 1274126177); return (h ^ (h >>> 16)) >>> 0; };

/** Rooms, windows and panes: turns the kit's glass attributes into what the glass shader needs (see src/world/buildings/format.ts). */
function glassAttributes(F, U, tris, pos, nrm, uv, em, meta, kind) {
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
    p.floor = fl; p.seed = em[p.v[0] * 4 + 2]; p.tint = em[p.v[0] * 4 + 1]; p.mat = em[p.v[0] * 4]; p.key = `${p.seed}|${p.tint}|${Math.round(p.floor * 2)}|${p.f}|${Math.abs(p.n[1]) > 0.6 ? 1 : 0}`;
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
      const w = W2.get(root(i)), number = hash(a.seed, w.i, Math.round(a.floor * 2)) & 255, pane = hash(Math.round((p.u0 - u0) * 20), Math.round(p.v0 * 20), a.seed) & 15, c = stained ? (w.u0 + w.u1) / 2 : mid;
      for (const v of p.v) {
        const u = uv[v * 2] * p.f, h = uv[v * 2 + 1], px = Math.round((u - p.u0) / Math.max(p.u1 - p.u0, 1e-3) * 3), py = Math.round((h - p.v0) / Math.max(p.v1 - p.v0, 1e-3) * 3);
        out.uv[v * 2] = u - c; out.uv[v * 2 + 1] = h; out.room.set([W, H, Math.min(w.v1, 15.8)], v * 3); out.em.set([p.mat, index | Math.round(em[v * 4 + 3] / 17) << 4, a.seed, number], v * 4); out.aux[v] = px | py << 2 | pane << 4;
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

/**
 * Sills, reveals and mouldings belong to a wall; when that wall faces away from the sun they cannot be lit either, which a shadow map with texels of
 * several centimetres does not know. For every triangle: 0 = free, else where the wall's normal lies as seen from the face: 1 | 2 = ± direction of u,
 * 3 | 4 = ± horizontal part of its normal, 5 | 6 = ± horizontal part of normal × u.
 */
function parentWalls(F, tris, pos, nrm, aux) {
  const n = tris.length / 3, code = new Uint8Array(n), c = new Float32Array(n * 3), f = new Float32Array(n * 3), walls = new Map();
  for (let t = 0; t < n; t++) {
    const [p, q, r] = [tris[t * 3] * 3, tris[t * 3 + 1] * 3, tris[t * 3 + 2] * 3], e = [0, 1, 2].map((k) => pos[q + k] - pos[p + k]), g = [0, 1, 2].map((k) => pos[r + k] - pos[p + k]), m = [e[1] * g[2] - e[2] * g[1], e[2] * g[0] - e[0] * g[2], e[0] * g[1] - e[1] * g[0]], l = Math.hypot(...m) || 1;
    for (let k = 0; k < 3; k++) { c[t * 3 + k] = (pos[p + k] + pos[q + k] + pos[r + k]) / 3; f[t * 3 + k] = m[k] / l; } if (Math.abs(m[1] / l) > 0.12) continue;
    const az = Math.round(Math.atan2(m[2], m[0]) / (Math.PI / 60)), a = az * (Math.PI / 60), x = Math.cos(a), z = Math.sin(a), d = c[t * 3] * x + c[t * 3 + 2] * z, key = `${(az + 120) % 120}|${Math.round(d * 5)}`;
    let w = walls.get(key); if (!w) walls.set(key, w = { x, z, d: 0, area: 0, u0: 1e9, u1: -1e9, y0: 1e9, y1: -1e9 }); w.area += l / 2; w.d += (d * l) / 2;
    for (const v of [p, q, r]) { const u = pos[v + 2] * x - pos[v] * z; w.u0 = Math.min(w.u0, u); w.u1 = Math.max(w.u1, u); w.y0 = Math.min(w.y0, pos[v + 1]); w.y1 = Math.max(w.y1, pos[v + 1]); }
  }
  const big = [...walls.values()].filter((w) => w.area > 5 && w.y1 - w.y0 > 2.4 && w.u1 - w.u0 > 1 && w.area > 0.12 * (w.y1 - w.y0) * (w.u1 - w.u0)); for (const w of big) w.d /= w.area;
  for (let t = 0; t < n; t++) {
    const x = c[t * 3], y = c[t * 3 + 1], z = c[t * 3 + 2], nx = f[t * 3], ny = f[t * 3 + 1], nz = f[t * 3 + 2]; let best = null, near = 1e9;
    for (const w of big) { if (y > w.y1 - 0.6 || y < w.y0 - 0.3) continue; const s = x * w.x + z * w.z - w.d; if (s < -0.8 || s > 0.6 || Math.abs(s) >= near) continue; const u = z * w.x - x * w.z; if (u < w.u0 || u > w.u1) continue; near = Math.abs(s); best = w; }
    if (!best || nx * best.x + nz * best.z > 0.94) continue;
    const v = tris[t * 3], N = [nrm[v * 3], nrm[v * 3 + 1], nrm[v * 3 + 2]], a = F.uAxis(...N), b = [N[1] * a[2] - N[2] * a[1], N[2] * a[0] - N[0] * a[2], N[0] * a[1] - N[1] * a[0]], g = ((aux[v] & 127) * 2 * Math.PI) / 128, T = [0, 1, 2].map((k) => a[k] * Math.cos(g) + b[k] * Math.sin(g)), B = [N[1] * T[2] - N[2] * T[1], 0, N[0] * T[1] - N[1] * T[0]];
    let top = 0.9; for (const [k, h] of [[1, T], [3, N], [5, B]]) { const l = Math.hypot(h[0], h[2]); if (l < 0.25) continue; const d = (h[0] * best.x + h[2] * best.z) / l; if (Math.abs(d) > top) { top = Math.abs(d); code[t] = d > 0 ? k : k + 1; } }
  }
  return code;
}

/** Cut a set of triangles into pieces: by the side of the building they stand on (so that the far sides can be skipped), then by halving the longest side of the box. */
function pieces(tris, pos, limit, occ) {
  const n = tris.length / 3, c = new Float32Array(n * 3); for (let t = 0; t < n; t++) for (let k = 0; k < 3; k++) c[t * 3 + k] = (pos[tris[t * 3] * 3 + k] + pos[tris[t * 3 + 1] * 3 + k] + pos[tris[t * 3 + 2] * 3 + k]) / 3;
  const out = [], cut = (ids) => {
    if (ids.length <= limit) { if (ids.length) out.push(ids); return; } let best = 0, size = -1; const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9];
    for (const t of ids) for (let k = 0; k < 3; k++) { const v = c[t * 3 + k]; if (v < lo[k]) lo[k] = v; if (v > hi[k]) hi[k] = v; } for (let k = 0; k < 3; k++) if (hi[k] - lo[k] > size) { size = hi[k] - lo[k]; best = k; }
    const s = Array.from(ids).sort((a, b) => c[a * 3 + best] - c[b * 3 + best]), h = s.length >> 1; cut(s.slice(0, h)); cut(s.slice(h));
  };
  const side = [[], [], [], [], []], [ox, oz, hu, hv, a, , top] = occ; if (!occ.length || n < 2500) { cut(Uint32Array.from({ length: n }, (_, i) => i)); return out; }
  for (let t = 0; t < n; t++) { const x = c[t * 3] - ox, z = c[t * 3 + 2] - oz, u = (x * Math.cos(a) - z * Math.sin(a)) / hu, v = (x * Math.sin(a) + z * Math.cos(a)) / hv, eu = (Math.abs(u) - 1) * hu, ev = (Math.abs(v) - 1) * hv; side[c[t * 3 + 1] > top && Math.max(eu, ev) < 0.3 ? 4 : eu > ev ? (u > 0 ? 0 : 1) : v > 0 ? 2 : 3].push(t); }
  for (const s of side) cut(s); return out;
}

/** @returns {{meta:any, levels:{n:number,aPos:Uint16Array,aUv:Uint16Array,aNrm:Int16Array,aEm:Uint8Array,idx:Uint32Array,chunks:number[][]}[], shadow:{pos:Float32Array,idx:Uint32Array}, col:{pos:Float32Array,idx:Uint32Array}}} */
export function convert(file, F, U, ground, kindOf, move) {
  const z = readNpz(file), meta = JSON.parse(z.meta), kind = kindOf(meta), shift = (p) => { if (move) for (let i = 0; i < p.length; i += 3) { const x = p[i], q = p[i + 2]; p[i] = x * move.c - q * move.s + move.x; p[i + 2] = x * move.s + q * move.c + move.z; p[i + 1] += move.y; } return p; };
  if (move) { meta.datum = (meta.datum ?? 0) + move.y; }
  let frame = null; const soup = (k) => (z[`${k}_pos`] && z[`${k}_idx`] ? { pos: shift(Float32Array.from(z[`${k}_pos`].data)), idx: Uint32Array.from(z[`${k}_idx`].data) } : { pos: new Float32Array(0), idx: new Uint32Array(0) }), shadow = soup('shadow'); if (move) meta.angle = (meta.angle ?? 0) - (Math.atan2(move.s, move.c) * 180) / Math.PI; const occ = occluder(shadow, meta.angle ?? 0);
  const levels = [0, 1, 2].map((L) => {
    if (!z[`pos${L}`]) return null; const pos = shift(z[`pos${L}`].data), nrm = z[`nrm${L}`].data, uv = z[`uv${L}`].data, em = z[`em${L}`].data, all = z[`idx${L}`].data, n = pos.length / 3; if (move) for (let i = 0; i < nrm.length; i += 3) { const x = nrm[i], q = nrm[i + 2]; nrm[i] = x * move.c - q * move.s; nrm[i + 2] = x * move.s + q * move.c; }
    const fr = (frame ??= frameOf(meta, pos)), op = [], gl = []; for (let i = 0; i < all.length; i += 3) { const a = all[i], b = all[i + 1], c = all[i + 2]; if (a === b || b === c || a === c) continue; (GLASS.has(em[a * 4]) ? gl : op).push(a, b, c); }
    const aux = new Uint8Array(n), h = new Float32Array(n), uv2 = Float32Array.from(uv), em2 = Uint8Array.from(em); let room;
    tangents(F, op, pos, nrm, uv, aux); for (let i = 0; i < n; i++) if (Math.abs(nrm[i * 3 + 1]) < 0.7) h[i] = Math.round((ground(pos[i * 3], pos[i * 3 + 2]) + 128) * 16) / 16;
    if (gl.length) { const g = glassAttributes(F, U, gl, pos, nrm, uv, em, meta, kind); room = g.room; for (let i = 0; i < gl.length; i += 3) { const [p, q, r] = [gl[i] * 3, gl[i + 1] * 3, gl[i + 2] * 3], e = [0, 1, 2].map((k) => pos[q + k] - pos[p + k]), f = [0, 1, 2].map((k) => pos[r + k] - pos[p + k]), c = [e[1] * f[2] - e[2] * f[1], e[2] * f[0] - e[0] * f[2], e[0] * f[1] - e[1] * f[0]], l = Math.hypot(...c); if (l > 1e-9) for (const v of [p, q, r]) for (let k = 0; k < 3; k++) nrm[v + k] = c[k] / l; } for (const v of new Set(gl)) { uv2[v * 2] = g.uv[v * 2]; uv2[v * 2 + 1] = g.uv[v * 2 + 1]; aux[v] = g.aux[v]; em2.set(g.em.subarray(v * 4, v * 4 + 4), v * 4); } }
    // one record per distinct 24-byte vertex; opaque and glass vertices never mix
    const local = new Float32Array(n * 3), O2 = F.ORIGIN; for (let i = 0; i < n; i++) { const x = pos[i * 3] - fr.x, q = pos[i * 3 + 2] - fr.z; local[i * 3] = x * fr.cos - q * fr.sin + O2[0] + 2048; local[i * 3 + 1] = pos[i * 3 + 1] - fr.y + O2[1] + 4096; local[i * 3 + 2] = x * fr.sin + q * fr.cos + O2[2] + 2048; }
    const raw = { n, pos: local, nrm, uv: uv2, em: em2, aux }, a = F.encode({ ...raw, h }), b = room ? F.encode({ ...raw, room }) : a; for (let i = 0; i < n; i++) { const x = nrm[i * 3], q = nrm[i * 3 + 2]; F.oct(a.aNrm, i * 2, x * fr.cos - q * fr.sin, nrm[i * 3 + 1], x * fr.sin + q * fr.cos, 32767, 32); if (b !== a) b.aNrm.set(a.aNrm.subarray(i * 2, i * 2 + 2), i * 2); }
    const wall = L < 2 ? parentWalls(F, op, pos, nrm, aux) : null, key = new Map(), rec = [], pick = (e, v, g) => {
      const k = `${e.aPos[v * 4]},${e.aPos[v * 4 + 1]},${e.aPos[v * 4 + 2]},${e.aPos[v * 4 + 3]},${e.aUv[v * 4]},${e.aUv[v * 4 + 1]},${e.aUv[v * 4 + 2]},${e.aUv[v * 4 + 3]},${e.aNrm[v * 2]},${e.aNrm[v * 2 + 1]},${e.aEm[v * 4]},${e.aEm[v * 4 + 1]},${e.aEm[v * 4 + 2]},${e.aEm[v * 4 + 3]},${g}`;
      let r = key.get(k); if (r === undefined) { r = rec.length / 2; key.set(k, r); rec.push(v, g); } return r;
    };
    // g = 0…7 opaque with the code of its wall, 8 = glass
    const seen = Array.from({ length: 9 }, () => null), id = (v, g) => { const s = (seen[g] ??= new Int32Array(n).fill(-1)); return s[v] >= 0 ? s[v] : (s[v] = pick(g > 7 ? b : a, v, g)); }, clean = (t, code) => { const o = []; for (let i = 0; i < t.length; i += 3) { const g = code(i / 3), p = id(t[i], g), q = id(t[i + 1], g), r = id(t[i + 2], g); if (p !== q && q !== r && p !== r) o.push(p, q, r); } return o; };
    const O = clean(op, (t) => (wall ? wall[t] : 0)), G = clean(gl, () => 8), m = rec.length / 2, P = new Float32Array(m * 3); for (let i = 0; i < m; i++) for (let k = 0; k < 3; k++) P[i * 3 + k] = pos[rec[i * 2] * 3 + k];
    const every = Uint32Array.from([...O, ...G]), split = O.length / 3, odd = (t) => F.SPECIAL.has(em2[rec[every[t * 3] * 2] * 4]), parts = L === 0 ? pieces(every, P, PIECE, occ) : [Uint32Array.from({ length: every.length / 3 }, (_, i) => i)], idx = new Uint32Array(every.length), chunks = []; let at = 0;
    for (const p of parts) {
      const box = [1e9, 1e9, 1e9, -1e9, -1e9, -1e9], put = (sel) => {
        const sub = new Uint32Array(sel.length * 3); sel.forEach((t, i) => { for (let k = 0; k < 3; k++) { const v = every[t * 3 + k]; sub[i * 3 + k] = v; for (let c = 0; c < 3; c++) { box[c] = Math.min(box[c], P[v * 3 + c]); box[c + 3] = Math.max(box[c + 3], P[v * 3 + c]); } } });
        if (sub.length) { const local = new Map(), back = [], l2 = sub.map((v) => { let q = local.get(v); if (q === undefined) { q = back.length; local.set(v, q); back.push(v); } return q; }), r = MeshoptEncoder.reorderMesh(l2, true, true), inv = new Uint32Array(back.length); r[0].forEach((q, i) => { if (q !== 0xffffffff) inv[q] = back[i]; }); for (let i = 0; i < l2.length; i++) sub[i] = inv[l2[i]]; }
        idx.set(sub, at); at += sub.length; return sub.length;
      };
      // plain materials, those with patterns of their own (F.SPECIAL, another program), glass
      const s = at, o = put(p.filter((t) => t < split && !odd(t))), x = put(p.filter((t) => t < split && odd(t))), g = put(p.filter((t) => t >= split)); chunks.push([s, o, x, g, ...box]);
    }
    // vertices in the order of their first use
    const order = new Int32Array(m).fill(-1); let used = 0; for (let i = 0; i < idx.length; i++) { const v = idx[i]; if (order[v] < 0) order[v] = used++; idx[i] = order[v]; }
    const out = { n: used, aPos: new Uint16Array(used * 4), aUv: new Uint16Array(used * 4), aNrm: new Int16Array(used * 2), aEm: new Uint8Array(used * 4), idx, chunks };
    for (let i = 0; i < m; i++) { const q = order[i]; if (q < 0) continue; const v = rec[i * 2], g = rec[i * 2 + 1], e = g > 7 ? b : a; for (let k = 0; k < 4; k++) { out.aPos[q * 4 + k] = e.aPos[v * 4 + k]; out.aUv[q * 4 + k] = e.aUv[v * 4 + k]; out.aEm[q * 4 + k] = e.aEm[v * 4 + k]; } if (g < 8) out.aEm[q * 4 + 3] |= g << 5; out.aNrm[q * 2] = e.aNrm[v * 2]; out.aNrm[q * 2 + 1] = e.aNrm[v * 2 + 1]; }
    return out;
  });
  if (move) for (const k of ['doors', 'lights', 'seats', 'views']) for (const p of meta[k] ?? []) { const x = p.x; p.x = x * move.c - p.z * move.s + move.x; p.z = x * move.s + p.z * move.c + move.z; p.y += move.y; }
  return { meta, kind, frame, occ, levels, shadow, col: soup('col') };
}
export const ready = MeshoptEncoder.ready;
