// What one sees under one's feet carries, and nothing else does. A generator says by hand which of its floors are walked on (`collide_quad` and the like in tools/buildings/kit), and forgets some: an apron in
// front of steps, the paving of a forecourt, a pad. There the shoes sank into the drawn floor. Elsewhere such a plate lies a hand's breadth over the paving it stands for, and they hovered. So the packer looks at
// the finished models, wherever a visitor gets to:
//   - a plate of the solids that hangs three centimetres to a step over a drawn floor goes, or sinks onto it where it also spans a hole (not the ramps over stairs, not the tops of walls and rails);
//   - a drawn face that looks up and lies more than two centimetres above whatever carries there (the ground, its walks and decks, the solids of all buildings) is added to the solids, with as few triangles as
//     describe it (not the treads of stairs that have a ramp: the feet know the treads, tools/characters/treads.mjs; not strips narrower than 20 cm, water and leaves).
// The check of the result is tools/ground/floors.mjs, which walks through the finished campus.
import { MeshoptSimplifier } from 'meshoptimizer';

export const ready = MeshoptSimplifier.ready;
/** Metres along a tile; between two looks at the floors, looks along a tile; between two places where a body may stand, places along a tile. */
const SIDE = 16, C = 0.1, N = SIDE / C, S = 0.25, W = SIDE / S;
/** A leg climbs so high, and a jump; a ramp may lie this far from the treads it stands for; a floor between knees and chest would cut through whoever stands there, so it has to stop him. */
const STEP = 0.46, HOP = 1.3, RAMP = 0.37, CHEST = 1.5;
/** Lists of numbers that grow. */
class Pool { constructor(...types) { this.types = types; this.n = 0; this.a = types.map((T) => new T(1 << 16)); } push(...v) { if (this.n === this.a[0].length) this.a = this.a.map((a) => { const b = new a.constructor(a.length * 2); b.set(a); return b; }); v.forEach((x, i) => { this.a[i][this.n] = x; }); return this.n++; } }

/** Triangles in tiles, seen from above. */
class Sheet {
  p = new Float32Array(9 << 14); n = 0; tiles = new Map();
  add(P, a, b, c) {
    if (this.n * 9 === this.p.length) { const p = new Float32Array(this.p.length * 2); p.set(this.p); this.p = p; } const k = this.n * 9, { p } = this; for (let q = 0; q < 3; q++) { p[k + q] = P[a + q]; p[k + 3 + q] = P[b + q]; p[k + 6 + q] = P[c + q]; }
    const t = (v) => Math.floor(v / SIDE), x0 = t(Math.min(p[k], p[k + 3], p[k + 6])), x1 = t(Math.max(p[k], p[k + 3], p[k + 6])), z0 = t(Math.min(p[k + 2], p[k + 5], p[k + 8])), z1 = t(Math.max(p[k + 2], p[k + 5], p[k + 8])); for (let z = z0; z <= z1; z++) for (let x = x0; x <= x1; x++) { const q = `${x},${z}`, l = this.tiles.get(q); if (l) l.push(this.n); else this.tiles.set(q, [this.n]); } return this.n++;
  }
  /** put(number of the look, height, number of the triangle) for every look on every triangle of a tile, `n` looks along the tile. */
  draw(q, tx, tz, n, put) {
    const { p } = this, s = SIDE / n; for (const i of this.tiles.get(q) ?? []) {
      const k = i * 9, f = (v, o) => (v - o * SIDE) / s - 0.5, ax = f(p[k], tx), az = f(p[k + 2], tz), bx = f(p[k + 3], tx), bz = f(p[k + 5], tz), cx = f(p[k + 6], tx), cz = f(p[k + 8], tz), d = (bx - ax) * (cz - az) - (cx - ax) * (bz - az); if (Math.abs(d) < 1e-6) continue;
      const u0 = Math.max(0, Math.ceil(Math.min(ax, bx, cx) - 1e-3)), u1 = Math.min(n - 1, Math.floor(Math.max(ax, bx, cx) + 1e-3)), v0 = Math.max(0, Math.ceil(Math.min(az, bz, cz) - 1e-3)), v1 = Math.min(n - 1, Math.floor(Math.max(az, bz, cz) + 1e-3)), ay = p[k + 1], uy = p[k + 4] - ay, vy = p[k + 7] - ay;
      for (let v = v0; v <= v1; v++) for (let u = u0; u <= u1; u++) { const a = ((u - ax) * (cz - az) - (cx - ax) * (v - az)) / d, b = ((bx - ax) * (v - az) - (u - ax) * (bz - az)) / d; if (a > -1e-3 && b > -1e-3 && a + b < 1.001) put(v * n + u, ay + uy * a + vy * b, i); }
    }
  }
}
/** Twice the area, how much a triangle looks up (1: level), and how much its height changes along x and z. */
const facing = (P, a, b, c) => { const ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2], x = uy * vz - uz * vy, y = uz * vx - ux * vz, z = ux * vy - uy * vx, l = Math.hypot(x, y, z); return [l, l > 1e-9 ? y / l : 0, y ? -x / y : 0, y ? -z / y : 0]; };

/** The same surface within `most` metres with fewer triangles; errors to the side count `edge` times as much. P: three numbers per vertex, I: three vertices per triangle. */
export function fewer(P, I, most, edge) {
  const seen = new Map(), pos = [], idx = []; for (const v of I) { const k = `${Math.round(P[v * 3] * 128)},${Math.round(P[v * 3 + 1] * 128)},${Math.round(P[v * 3 + 2] * 128)}`; let q = seen.get(k); if (q === undefined) { q = pos.length / 3; seen.set(k, q); pos.push(P[v * 3], P[v * 3 + 1], P[v * 3 + 2]); } idx.push(q); }
  const whole = []; for (let i = 0; i < idx.length; i += 3) if (idx[i] !== idx[i + 1] && idx[i + 1] !== idx[i + 2] && idx[i] !== idx[i + 2]) whole.push(idx[i], idx[i + 1], idx[i + 2]); if (!whole.length) return { pos: new Float32Array(0), idx: new Uint32Array(0) };
  const few = MeshoptSimplifier.simplify(Uint32Array.from(whole), Float32Array.from(pos, (v, i) => (i % 3 === 1 ? v : v * edge)), 3, 0, most, ['ErrorAbsolute'])[0], now = new Map(), out = [], ix = few.map((v) => { let q = now.get(v); if (q === undefined) { q = out.length / 3; now.set(v, q); out.push(pos[v * 3], pos[v * 3 + 1], pos[v * 3 + 2]); } return q; });
  return { pos: Float32Array.from(out), idx: Uint32Array.from(ix) };
}

/**
 * models: [{ name, pos, idx, skip(vertex): does not carry, low(vertex): instead of `low` }], places in campus metres. carries: [{ pos, idx }] everything one stands on already, except for the terrain (`ground(x, z)`); walls: what only stands in the way.
 * Lists of `carries` with `kept` are drawn as they are and stay whole. `within(x, z)`: the campus ends somewhere. `low`: less than this over what carries nobody sees. `close`, `edge`: how much the joined triangles
 * may differ from the drawn ones (see `fewer`). Returns `more`: for every model the triangles that are missing, { pos, idx }; `gone`: for every list of `carries` the numbers of the triangles that hang (a Set) or null,
 * `instead`: what takes their place, { pos, idx }, or null. `note` hears of every patch and of every plate.
 */
export function underfoot(models, { carries, walls, ground, within, note, low: LOW = 0.02, close = 0.012, edge = 0.3 }) {
  const floor = new Sheet(), drawn = new Sheet(), wet = new Sheet(), level = [], whose = [], nth = [], tilt = [], lean = [], of = [], own = [], lows = [], stop = new Sheet();
  carries.forEach(({ pos: P, idx: I }, k) => { for (let i = 0; i < I.length; i += 3) { const a = I[i] * 3, b = I[i + 1] * 3, c = I[i + 2] * 3; if (!within(P[a], P[a + 2])) continue; const [, y, sx, sz] = facing(P, a, b, c), up = Math.abs(y); if (up > 0.3) { level.push(up > 0.985); whose.push(k); nth.push(i / 3); tilt.push(sx, sz); floor.add(P, a, b, c); } if (up < 0.7) stop.add(P, a, b, c); } });
  for (const { pos: P, idx: I } of walls) for (let i = 0; i < I.length; i += 3) if (within(P[I[i] * 3], P[I[i] * 3 + 2])) stop.add(P, I[i] * 3, I[i + 1] * 3, I[i + 2] * 3);
  models.forEach((m, k) => { const { pos: P, idx: I } = m; for (let i = 0; i < I.length; i += 3) { const a = I[i] * 3, b = I[i + 1] * 3, c = I[i + 2] * 3; if (!within(P[a], P[a + 2])) continue; const [l, y, sx, sz] = facing(P, a, b, c); if (y < 0.5 || l < 1e-7) continue; if (m.skip?.(I[i])) { wet.add(P, a, b, c); continue; } lean.push(sx, sz); of.push(k); own.push(i); lows.push(m.low?.(I[i]) ?? LOW); drawn.add(P, a, b, c); } });
  // ---- where a body may stand: the ground and every floor, places a quarter of a metre apart. Drawn floors count here, for they will carry
  const tiles = new Map(), F = new Pool(Float32Array, Uint8Array, Int32Array, Uint8Array), B = new Pool(Float32Array, Float32Array, Int32Array), list = []; for (const q of new Set([...floor.tiles.keys(), ...drawn.tiles.keys(), ...stop.tiles.keys()])) { const [x, z] = q.split(',').map(Number); tiles.set(q, list.length); list.push({ q, x, z, g: new Float32Array(W * W), on: new Uint8Array(W * W), f: new Int32Array(W * W).fill(-1), b: new Int32Array(W * W).fill(-1), next: null }); }
  for (const t of list) t.next = [[1, 0], [-1, 0], [0, 1], [0, -1]].map(([a, b]) => tiles.get(`${t.x + a},${t.z + b}`) ?? -1);
  for (const t of list) {
    for (let c = 0; c < W * W; c++) t.g[c] = ground(t.x * SIDE + ((c % W) + 0.5) * S, t.z * SIDE + (Math.floor(c / W) + 0.5) * S);
    const put = (kind) => (c, h) => { for (let j = t.f[c]; j >= 0; j = F.a[2][j]) if (Math.abs(F.a[0][j] - h) < 0.04) { if (kind) F.a[3][j] = 1; return; } t.f[c] = F.push(h, 0, t.f[c], kind); }; floor.draw(t.q, t.x, t.z, W, put(1)); drawn.draw(t.q, t.x, t.z, W, put(0));
    // walls: every place nearer than a quarter of a metre, with the heights between which the wall stands there
    const { p } = stop, X = t.x * SIDE, Z = t.z * SIDE; for (const i of stop.tiles.get(t.q) ?? []) {
      const v = [0, 3, 6].map((c) => [p[i * 9 + c], p[i * 9 + c + 1], p[i * 9 + c + 2]]); let far = -1, A, D; for (let a = 0; a < 3; a++) { const b = (a + 1) % 3, l = Math.hypot(v[a][0] - v[b][0], v[a][2] - v[b][2]); if (l > far) { far = l; A = v[a]; D = v[b]; } }
      const n = Math.max(1, Math.ceil(far / 0.2)), dx = (D[0] - A[0]) / n, dz = (D[2] - A[2]) / n, s = v.map((q) => (far < 1e-6 ? 0 : ((q[0] - A[0]) * (D[0] - A[0]) + (q[2] - A[2]) * (D[2] - A[2])) / (far * far)) * n);
      for (let k = 0; k <= n; k++) {
        const x = (A[0] + dx * k - X) / S - 0.5, z = (A[2] + dz * k - Z) / S - 0.5; if (x < -1 || z < -1 || x > W || z > W) continue; let lo = Infinity, hi = -Infinity;
        for (let a = 0; a < 3; a++) { const b = (a + 1) % 3, s0 = Math.min(s[a], s[b]), s1 = Math.max(s[a], s[b]), k0 = Math.max(s0, k - 0.5), k1 = Math.min(s1, k + 0.5); if (k0 > k1) continue; if (s1 - s0 < 1e-6) { lo = Math.min(lo, v[a][1], v[b][1]); hi = Math.max(hi, v[a][1], v[b][1]); } else for (const e of [k0, k1]) { const y = v[a][1] + ((e - s[a]) / (s[b] - s[a])) * (v[b][1] - v[a][1]); lo = Math.min(lo, y); hi = Math.max(hi, y); } } if (lo > hi) continue;
        for (let b = Math.max(0, Math.ceil(z - 1)); b <= Math.min(W - 1, Math.floor(z + 1)); b++) for (let a = Math.max(0, Math.ceil(x - 1)); a <= Math.min(W - 1, Math.floor(x + 1)); a++) { if ((a - x) ** 2 + (b - z) ** 2 > 1) continue; const c = b * W + a, j = t.b[c]; if (j >= 0 && B.a[0][j] <= hi + 0.05 && B.a[1][j] >= lo - 0.05) { B.a[0][j] = Math.min(B.a[0][j], lo); B.a[1][j] = Math.max(B.a[1][j], hi); } else t.b[c] = B.push(lo, hi, j); }
      }
    }
  }
  const free = (t, c, h) => { for (let j = t.b[c]; j >= 0; j = B.a[2][j]) if (B.a[1][j] > h + STEP && B.a[0][j] < h + 1.6) return false; for (let j = t.f[c]; j >= 0; j = F.a[2][j]) if (F.a[3][j] && F.a[0][j] > h + STEP + 0.05 && F.a[0][j] < h + 1.6) return false; return t.g[c] < h + STEP + 0.05 || t.g[c] > h + 1.6; };
  const T = new Pool(Int32Array, Int32Array, Float32Array), beside = (n, c, s) => { const u = c % W, v = (c - u) / W; if (s === 0 ? u < W - 1 : s === 1 ? u > 0 : s === 2 ? v < W - 1 : v > 0) return n * W * W + c + (s === 0 ? 1 : s === 1 ? -1 : s === 2 ? W : -W); const o = list[n].next[s]; return o < 0 ? -1 : o * W * W + (s === 0 ? c - W + 1 : s === 1 ? c + W - 1 : s === 2 ? u : (W - 1) * W + u); };
  /** Whoever stands `from` high beside this place gets to every level of it that is no more than `up` higher or a step lower, or else falls on the highest one. Says whether he gets anywhere. */
  const go = (n, c, from, up) => {
    const t = list[n], y = t.g[c]; let best = y < from + up ? y : -1e9; for (let j = t.f[c]; j >= 0; j = F.a[2][j]) if (F.a[0][j] < from + up && F.a[0][j] > best) best = F.a[0][j]; if (best < -1e8) return false; const low = best > from - STEP ? from - STEP : best - 0.1; let any = false;
    if (y < from + up && y >= low) { if (t.on[c]) any = true; else if (free(t, c, y)) { any = true; t.on[c] = 1; T.push(n, c, y); } } for (let j = t.f[c]; j >= 0; j = F.a[2][j]) { const h = F.a[0][j]; if (h >= from + up || h < low) continue; if (F.a[1][j]) any = true; else if (free(t, c, h)) { any = true; F.a[1][j] = 1; T.push(n, c, h); } } return any;
  };
  const high = (t, c, h) => { if (t.g[c] > h) return true; for (let j = t.b[c]; j >= 0; j = B.a[2][j]) if (B.a[1][j] > h && B.a[0][j] < h + 1.6) return true; return false; };
  list.forEach((t, n) => t.next.forEach((o, s) => { if (o < 0) for (let i = 0; i < W; i++) { const c = s === 0 ? i * W + W - 1 : s === 1 ? i * W : s === 2 ? (W - 1) * W + i : i; go(n, c, t.g[c], STEP); } })); // open ground, where there is nothing, is all around
  while (T.n) { // to all four sides; where one cannot stand beside a low wall, over it or onto it
    const i = --T.n, n = T.a[0][i], c = T.a[1][i], h = T.a[2][i]; for (let s = 0; s < 4; s++) { let q = beside(n, c, s); if (q < 0 || go(Math.floor(q / (W * W)), q % (W * W), h, STEP)) continue; for (let k = 0; k < 3; k++) { const m = Math.floor(q / (W * W)), e = q % (W * W); if (high(list[m], e, h + HOP) || go(m, e, h, HOP)) break; q = beside(m, e, s); if (q < 0) break; } }
  }
  const L = new Pool(Float32Array, Int32Array, Int32Array), head = new Int32Array(N * N), top = new Int32Array(N * N), D = new Pool(Float32Array, Int32Array, Int32Array), at = (t, k) => [(t.x + ((k % N) + 0.5) / N) * SIDE, (t.z + (Math.floor(k / N) + 0.5) / N) * SIDE];
  /** Does somebody stand near this look, between these heights? */
  const reach = (t, k, lo, hi) => { const x = ((k % N) + 0.5) * C / S - 0.5, z = (Math.floor(k / N) + 0.5) * C / S - 0.5; for (let b = Math.max(0, Math.ceil(z - 0.85)); b <= Math.min(W - 1, Math.floor(z + 0.85)); b++) for (let a = Math.max(0, Math.ceil(x - 0.85)); a <= Math.min(W - 1, Math.floor(x + 0.85)); a++) { const c = b * W + a; if ((a - x) ** 2 + (b - z) ** 2 > 0.72) continue; if (t.on[c] && t.g[c] > lo && t.g[c] < hi) return true; for (let j = t.f[c]; j >= 0; j = F.a[2][j]) if (F.a[1][j] && F.a[0][j] > lo && F.a[0][j] < hi) return true; } return false; };
  // ---- plates of the solids that hang over a drawn floor. Triangles of one solid that touch in one plane are one plate
  const root = Int32Array.from({ length: floor.n }, (_, i) => i), find = (i) => { while (root[i] !== i) i = root[i] = root[root[i]]; return i; }, near = new Map(), gone = carries.map(() => null), off = new Uint8Array(floor.n);
  for (let i = 0; i < floor.n; i++) { if (carries[whose[i]].kept) continue; for (let c = 0; c < 3; c++) { const v = i * 9 + c * 3, s = `${whose[i]},${Math.round(floor.p[v] * 64)},${Math.round(floor.p[v + 1] * 64)},${Math.round(floor.p[v + 2] * 64)}`, l = near.get(s); if (!l) { near.set(s, [i]); continue; } for (const j of l) if (Math.hypot(tilt[i * 2] - tilt[j * 2], tilt[i * 2 + 1] - tilt[j * 2 + 1]) < 0.03) root[find(i)] = find(j); l.push(i); } } near.clear();
  const all = new Int32Array(floor.n), hang = new Int32Array(floor.n), hole = new Int32Array(floor.n), deep = new Float32Array(floor.n), broad = new Uint8Array(floor.n), instead = carries.map(() => null);
  /** Every look on the plates (`which`: only on some) that somebody gets to: tell(plate, look, its height, what is drawn there, 0 on it, 1 under it, 2 nothing or stairs). */
  const looks = (t, which, tell) => {
    head.fill(-1); L.n = 0; floor.draw(t.q, t.x, t.z, N, (k, h, i) => { head[k] = L.push(h, i, head[k]); }); top.fill(-1); D.n = 0; drawn.draw(t.q, t.x, t.z, N, (k, h, i) => { top[k] = D.push(h, i, top[k]); }); wet.draw(t.q, t.x, t.z, N, (k, h) => { top[k] = D.push(h, -1, top[k]); });
    for (let k = 0; k < N * N; k++) for (let j = head[k]; j >= 0; j = L.a[2][j]) {
      const h = L.a[0][j], i = L.a[1][j], sx = tilt[i * 2], sz = tilt[i * 2 + 1], s = Math.hypot(sx, sz); if (carries[whose[i]].kept || s > 1.02) continue; const r = find(i); if ((which && !which.has(r)) || !reach(t, k, h - 0.05 - 0.21 * s, h + 0.05 + 0.21 * s)) continue;
      let best = -1e9, on = false, stairs = false; const see = (y, step) => { if (y >= h + 0.06 || y <= best) return; best = y; on = y > h - 0.03; stairs = step && !on; }; if (s < 0.15) see(ground(...at(t, k)), false);
      for (let q = top[k]; q >= 0; q = D.a[2][q]) { const d = D.a[1][q]; see(D.a[0][q], d >= 0 && Math.hypot(lean[d * 2] - sx, lean[d * 2 + 1] - sz) > 0.1); } for (let q = head[k]; q >= 0; q = L.a[2][q]) if (carries[whose[L.a[1][q]]].kept) see(L.a[0][q], false);
      tell(r, k, h, best, on ? 0 : stairs || h - best > STEP ? 2 : 1);
    }
  };
  for (const t of list) if (floor.tiles.has(t.q)) looks(t, null, (r, k, h, y, kind) => {
    all[r]++; if (kind === 2) hole[r]++; if (kind !== 1) return; hang[r]++; deep[r] = Math.max(deep[r], h - y); if (broad[r]) return; const u = k % N, v = Math.floor(k / N); if (u < 2 || v < 2 || u >= N - 2 || v >= N - 2) return;
    for (let b = -2; b <= 2; b++) for (let a = -2; a <= 2; a++) { let mine = false; for (let j = head[k + b * N + a]; j >= 0 && !mine; j = L.a[2][j]) mine = find(L.a[1][j]) === r; if (!mine) return; } broad[r] = 1;
  });
  const wrong = new Map(); for (let i = 0; i < floor.n; i++) { const r = find(i); if (broad[r] && hang[r] * C * C >= 0.12 && (hang[r] >= 0.15 * all[r] || hang[r] * C * C >= 0.5)) { const l = wrong.get(r); if (l) l.push(i); else wrong.set(r, [i]); } }
  const sink = new Map(); for (const r of wrong.keys()) if (hole[r] > 0.02 * all[r] + 3) sink.set(r, { x0: floor.p[r * 9], z0: floor.p[r * 9 + 2], m: new Float64Array(9), l: [] }); if (sink.size) for (const t of list) if (floor.tiles.has(t.q)) looks(t, sink, (r, k, h, y, kind) => { if (kind !== 2) { const [x, z] = at(t, k), o = sink.get(r); o.l.push(x - o.x0, z - o.z0, h - y); } });
  for (const [r, l] of wrong) {
    const o = sink.get(r); let how = 'goes', fit = null; if (o) { // the plane that says best how far it hangs, if one does
      let a = 0, b = 0, c = 0, d = 0, e = 0, n = 0, p = 0, q = 0, w = 0; for (let i = 0; i < o.l.length; i += 3) { const x = o.l[i], z = o.l[i + 1], y = o.l[i + 2]; n++; a += x; b += z; c += x * x; d += x * z; e += z * z; p += y; q += x * y; w += z * y; } const D3 = n * (c * e - d * d) - a * (a * e - d * b) + b * (a * d - c * b);
      if (Math.abs(D3) > 1e-6 && hang[r] > 0.5 * (all[r] - hole[r])) { const f0 = (p * (c * e - d * d) - a * (q * e - d * w) + b * (q * d - c * w)) / D3, f1 = (n * (q * e - d * w) - p * (a * e - d * b) + b * (a * w - q * b)) / D3, f2 = (n * (c * w - q * d) - a * (a * w - q * b) + p * (a * d - c * b)) / D3; let bad = 0; for (let i = 0; i < o.l.length; i += 3) if (Math.abs(f0 + f1 * o.l[i] + f2 * o.l[i + 1] - o.l[i + 2]) > 0.02) bad++; if (bad < 0.1 * n) fit = (x, z) => f0 + f1 * (x - o.x0) + f2 * (z - o.z0); } how = fit ? 'sinks' : 'stays';
    }
    note?.({ plate: how, k: whose[r], area: all[r] * C * C, hang: hang[r] * C * C, hole: hole[r] * C * C, most: deep[r], x: floor.p[r * 9], y: floor.p[r * 9 + 1], z: floor.p[r * 9 + 2] }); if (how === 'stays') continue;
    for (const i of l) { const k = whose[i]; (gone[k] ??= new Set()).add(nth[i]); if (!fit) { off[i] = 1; continue; } const to = (instead[k] ??= { pos: [], idx: [] }); for (let c = 0; c < 9; c += 3) { const v = i * 9 + c; floor.p[v + 1] -= fit(floor.p[v], floor.p[v + 2]); to.idx.push(to.pos.length / 3); to.pos.push(floor.p[v], floor.p[v + 1], floor.p[v + 2]); } }
  }
  // ---- which looks at the drawn floors lie too high above what carries, where a foot gets to
  const need = new Uint16Array(drawn.n), good = new Uint16Array(drawn.n), most = new Float32Array(drawn.n);
  for (const t of list) {
    if (!drawn.tiles.has(t.q)) continue; head.fill(-1); L.n = 0; floor.draw(t.q, t.x, t.z, N, (k, h, i) => { if (!off[i]) head[k] = L.push(h, level[i] ? 0 : 1, head[k]); });
    top.fill(-1); const seen = []; drawn.draw(t.q, t.x, t.z, N, (k, h, i) => {
      const g = ground(...at(t, k)); let best = g < h + 1.6 ? g : -1e9, ramp = false; for (let j = head[k]; j >= 0; j = L.a[2][j]) { const c = L.a[0][j]; if (L.a[1][j] && Math.abs(c - h) < RAMP) ramp = true; if (c < h + STEP && c > best) best = c; } // what carries higher up hides this one
      seen.push([k, h, i, !ramp && h - best > lows[i], h - best, top[k]]); top[k] = seen.length - 1;
    });
    const same = (k, h) => { for (let j = top[k]; j >= 0; j = seen[j][5]) if (Math.abs(seen[j][1] - h) < 0.08) return true; return false; };
    for (const [k, h, i, low, d] of seen) {
      if (!low) { good[i]++; continue; } const u = k % N, v = Math.floor(k / N); let wide = false;
      for (const a of [0, -1]) for (const b of [0, -1]) if (!wide) { let ok = true; for (const c of [0, 1]) for (const e of [0, 1]) { const x = u + a + c, z = v + b + e; if (x >= 0 && z >= 0 && x < N && z < N && !same(z * N + x, h)) ok = false; } wide = ok; } if (wide && reach(t, k, h - CHEST, h + 0.1)) { need[i]++; most[i] = Math.max(most[i], d); }
    }
  }
  // ---- whole patches of them, model by model; triangles too small for a look come along
  const more = models.map(() => ({ pos: new Float32Array(0), idx: new Uint32Array(0) })); let i0 = 0; models.forEach((m, k) => {
    const first = i0; while (i0 < drawn.n && of[i0] === k) i0++; const last = i0; let any = false; for (let i = first; i < last; i++) if (need[i]) { any = true; break; } if (!any) return;
    const by = new Map(), corner = (i, c) => { const v = i * 9 + c * 3; return `${Math.round(drawn.p[v] * 64)},${Math.round(drawn.p[v + 1] * 64)},${Math.round(drawn.p[v + 2] * 64)}`; }; for (let i = first; i < last; i++) for (let c = 0; c < 3; c++) { const s = corner(i, c), l = by.get(s); if (l) l.push(i); else by.set(s, [i]); }
    const mark = new Uint8Array(last - first), take = []; for (let i = first; i < last; i++) {
      if (!need[i] || mark[i - first]) continue; const g = [i]; mark[i - first] = 1; let looks = 0, up = 0, steep = 0; for (let h = 0; h < g.length; h++) { const j = g[h]; looks += need[j]; if (Math.hypot(lean[j * 2], lean[j * 2 + 1]) > 1) steep += need[j]; up = Math.max(up, most[j]); for (let c = 0; c < 3; c++) for (const t of by.get(corner(j, c))) if (!mark[t - first] && (need[t] || !good[t])) { mark[t - first] = 1; g.push(t); } }
      if (looks * C * C < (steep > 0.5 * looks ? 0.3 : 0.08)) continue; /* flanks steeper than 45 degrees only where they are more than a chamfer */ take.push(...g); note?.({ model: m.name, k, area: looks * C * C, most: up, first: own[g[0]], x: drawn.p[g[0] * 9], y: drawn.p[g[0] * 9 + 1], z: drawn.p[g[0] * 9 + 2], n: g.length });
    }
    if (take.length) more[k] = fewer(drawn.p, Uint32Array.from(take.flatMap((i) => [i * 3, i * 3 + 1, i * 3 + 2])), close, edge);
  });
  return { more, gone, instead };
}

