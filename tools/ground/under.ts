// The drawn ground under the floors that models bring along: slabs and landings, the gravel strip round a house, the mulch of a planter. The ground must not come through them, and its corners alone do not see to that: between a corner under
// a slab and one beside it a triangle still cuts through the slab, and one sees a shard. Here the triangles that do so are divided where the slab ends, and what lies under it goes 3 cm down.
import type { Tile } from './bake.ts';

const SIDE = 1440, K = 256;
/** Faces of models that look up and lie near the ground (rims.py, floors.gz), exactly as they are drawn. Places in metres east and south of the corner of the map. */
export class Floors {
  private readonly t: Float32Array; private readonly from = new Uint32Array(SIDE * SIDE + 1); private readonly own: Uint32Array;
  constructor(b: ArrayBuffer) {
    const n = new DataView(b).getUint32(0, true), t = (this.t = new Float32Array(b, 4, n * 9)), { from } = this, cells = (put: (cell: number, i: number) => void): void => {
      for (let i = 0; i < n; i++) {
        const o = i * 9, x = [t[o], t[o + 3], t[o + 6]], y = [t[o + 1], t[o + 4], t[o + 7]], s = Math.sign((x[1] - x[0]) * (y[2] - y[0]) - (y[1] - y[0]) * (x[2] - x[0])), low = (l: number[]): number => Math.max(0, Math.floor(Math.min(...l))), high = (l: number[]): number => Math.min(SIDE - 1, Math.floor(Math.max(...l)));
        for (let r = low(y); r <= high(y); r++) for (let c = low(x); c <= high(x); c++) { let beyond = false; for (let k = 0; k < 3 && !beyond; k++) { const j = (k + 1) % 3, ex = (x[j] - x[k]) * s, ey = (y[j] - y[k]) * s; beyond = ex * ((ex > 0 ? r + 1 : r) - y[k]) - ey * ((ey > 0 ? c : c + 1) - x[k]) < 0; } if (!beyond) put(r * SIDE + c, i); }
      }
    };
    cells((k) => { from[k + 1]++; }); for (let k = 0; k < SIDE * SIDE; k++) from[k + 1] += from[k]; const own = (this.own = new Uint32Array(from[SIDE * SIDE])), next = from.slice(); cells((k, i) => { own[next[k]++] = i; });
  }
  /** Is there any face in the square metre of this place? */
  any(u: number, v: number): boolean { const k = Math.floor(v) * SIDE + Math.floor(u); return u >= 0 && v >= 0 && u < SIDE && v < SIDE && this.from[k + 1] > this.from[k]; }
  /** The highest face over a place that lies between two heights; NaN where there is none. */
  at(u: number, v: number, lo: number, hi: number): number {
    let best = NaN; if (!this.any(u, v)) return best; const { t, from, own } = this, k = Math.floor(v) * SIDE + Math.floor(u);
    for (let j = from[k]; j < from[k + 1]; j++) {
      const o = own[j] * 9, ax = t[o], ay = t[o + 1], bx = t[o + 3] - ax, by = t[o + 4] - ay, cx = t[o + 6] - ax, cy = t[o + 7] - ay, d = bx * cy - cx * by, p = ((u - ax) * cy - cx * (v - ay)) / d, q = (bx * (v - ay) - (u - ax) * by) / d; if (!(p > -1e-4 && q > -1e-4 && p + q < 1.0001)) continue;
      const z = t[o + 2] + (t[o + 5] - t[o + 2]) * p + (t[o + 8] - t[o + 2]) * q; if (z > lo && z < hi && !(best >= z)) best = z;
    }
    return best;
  }
}

/** How far the ground goes down under a floor, and from how far above it. */
const DOWN = 0.03, REACH = 0.14;
export interface Under { /** Squares of the lattice where ground is taken down that hid a floor, m2. */ hidden: number; /** Divided edges. */ cuts: number }

/** Lowers the ground of a tile under the floors of models. `height`: the ground the browser stands on. */
export function under(T: Tile, F: Floors, height: (u: number, v: number) => number, u0: number, v1: number, size: number): Under {
  const S = size /* the lattice has 256 x 256 places, so its step in the units of a tile is the size of the tile in metres */, n0 = T.x.length, stats: Under = { hidden: 0, cuts: 0 }, area = (size / K) ** 2, fine = size === 32; let some = false; for (let v = 0; v < size && !some; v++) for (let u = 0; u < size && !some; u++) some = F.any(u0 + u + 0.5, v1 - v - 0.5); if (!some) return stats;
  // ---- the ground as it is drawn, at the middle of every square; the tops of kerbs
  const G = new Float32Array(K * K).fill(NaN), top = new Float32Array(K * K).fill(-1e9), cell = (x: number, y: number): number => Math.min(Math.max(Math.floor(y / S), 0), K - 1) * K + Math.min(Math.max(Math.floor(x / S), 0), K - 1);
  for (const f of T.faces) for (let t = 0; t < f.tri.length; t += 3) {
    const [a, b, c] = [f.tri[t], f.tri[t + 1], f.tri[t + 2]];
    if (f.flag & 4) { for (const [p, q] of [[a, b], [b, c], [c, a]]) { const n = Math.max(1, Math.ceil(Math.hypot(T.x[q] - T.x[p], T.y[q] - T.y[p]) / (S / 2))); for (let i = 0; i <= n; i++) { const w = i / n, k = cell(T.x[p] + (T.x[q] - T.x[p]) * w, T.y[p] + (T.y[q] - T.y[p]) * w); top[k] = Math.max(top[k], T.h[p] + (T.h[q] - T.h[p]) * w); } } continue; }
    over(T.x, T.y, T.h, a, b, c, S, (h, x, y) => { const k = cell(x, y); if (!(G[k] >= h)) G[k] = h; return false; });
  }
  // ---- floors: 0 none, 1 seen, 2 hidden by ground that lies up to 14 cm over it, 3 deeper in the earth
  const Z = new Float32Array(K * K).fill(NaN), deeper = new Float32Array(K * K).fill(-1e9), is = new Uint8Array(K * K); for (let j = 0; j < K; j++) for (let i = 0; i < K; i++) { const u = u0 + ((i + 0.5) * S) / 256, v = v1 - ((j + 0.5) * S) / 256; if (!F.any(u, v)) continue; const k = j * K + i, drawn = G[k] === G[k], h = drawn ? G[k] : height(u, v), z = F.at(u, v, h - REACH, h + 0.6); if (z !== z) { const d = F.at(u, v, h - 0.6, h); if (d === d) { is[k] = 3; deeper[k] = d; } continue; } Z[k] = z; is[k] = !drawn || z > h - 0.002 ? 1 : 2; }
  // only what is three squares wide, stairs as a whole: ledges and thresholds do not count, or the ground would get a ditch before every door
  const step = 0.2, round = (k: number, r: number, f: (q: number) => boolean): boolean => { const i = k % K, j = (k - i) / K; for (let y = Math.max(j - r, 0); y <= Math.min(j + r, K - 1); y++) for (let x = Math.max(i - r, 0); x <= Math.min(i + r, K - 1); x++) if (f(y * K + x)) return true; return false; };
  const core = new Uint8Array(K * K), wide = new Uint8Array(K * K); for (let k = 0; k < K * K; k++) if (Z[k] === Z[k] && !round(k, 1, (q) => !(Math.abs(Z[q] - Z[k]) < step))) core[k] = 1; for (let k = 0; k < K * K; k++) if (Z[k] === Z[k] && round(k, 2, (q) => core[q] === 1 && Math.abs(Z[q] - Z[k]) < 2 * step)) wide[k] = 1;
  /** Squares that hang together with one of them. */
  const patch = (k: number, seen: Uint8Array, same: (q: number) => boolean): number[] => { const l = [k]; seen[k] = 1; for (let i = 0; i < l.length; i++) { const p = l[i], x = p % K; for (const q of [x ? p - 1 : -1, x < K - 1 ? p + 1 : -1, p - K, p + K]) if (q >= 0 && q < K * K && !seen[q] && same(q) && Math.abs(Z[q] - Z[p]) < step) { seen[q] = 1; l.push(q); } } return l; };
  // A floor that somebody has laid is meant to be seen: ground that hides a part of it is taken down. It stays where the floor lies under it for the most part (a footing, a slab under paving), where the hiding ground is the foot of
  // a bank that goes on over the floor, and where it has a kerb: that is a walk beside the floor or an island on it.
  const M = new Uint8Array(K * K), stay = new Uint8Array(K * K), a = new Uint8Array(K * K), b = new Uint8Array(K * K); let any = false; for (let k = 0; k < K * K; k++) {
    if (!wide[k] || a[k]) continue; const all = patch(k, a, (q) => wide[q] === 1), seen = all.reduce((s, q) => s + (is[q] === 1 ? 1 : 0), 0); if (seen * area < 0.2) continue; any = true;
    for (const q of all) {
      if (is[q] === 1) { M[q] = 1; continue; } if (b[q]) continue; const l = patch(q, b, (r) => wide[r] === 1 && is[r] === 2), ring = new Map<number, boolean>(); let kerb = false; if (l.length > 4 * seen) continue;
      for (const r of l) round(r, 1, (s) => { if (is[s] !== 2 || !wide[s]) ring.set(s, ring.get(s) || (is[s] === 3 && Math.abs(deeper[s] - Z[r]) < 0.06)); if (top[s] > Z[r] + 0.02 && top[s] < Z[r] + 0.4) kerb = true; return false; }); const bank = [...ring.values()].filter((s) => s).length / Math.max(ring.size, 1), deep = l.map((r) => G[r] - Z[r]).sort((x, y) => x - y)[l.length >> 1];
      if (bank > 0.08 || (kerb && deep > 0.07)) { for (const r of l) stay[r] = 1; continue; } stats.hidden += l.length * area; for (const r of l) M[r] = 1;
    }
  }
  if (!any) return stats;
  /** The height the ground may have at a place where it would have h. */
  const lower = (x: number, y: number, h: number): number => { const k = cell(x, y); if (!round(k, 1, (q) => M[q] === 1) || round(k, 1, (q) => stay[q] === 1)) return h; const z = F.at(u0 + x / 256, v1 - y / 256, h - REACH, h + DOWN); return z === z && h > z - DOWN && round(k, 1, (q) => M[q] === 1 && Math.abs(Z[q] - z) < 0.08) ? z - DOWN : h; };
  const X = Array.from(T.x), Y = Array.from(T.y), H0 = Array.from(T.h), H = H0.map((h, v) => lower(X[v], Y[v], h)), E = Array.from(T.e), N = Array.from(T.nrm), Q = Array.from(T.s), R = Array.from(T.t), tri: number[] = [], face: number[] = []; T.faces.forEach((f, i) => { for (let t = 0; t < f.tri.length; t += 3) { tri.push(f.tri[t], f.tri[t + 1], f.tri[t + 2]); face.push(i); } });
  /** Does a triangle come through a floor? */
  const pokes = (t: number): boolean => {
    const [p, q, r] = [tri[t * 3], tri[t * 3 + 1], tri[t * 3 + 2]], wideX = Math.max(X[p], X[q], X[r]) - Math.min(X[p], X[q], X[r]), wideY = Math.max(Y[p], Y[q], Y[r]) - Math.min(Y[p], Y[q], Y[r]); if (over(X, Y, H, p, q, r, S, (h, x, y) => { const k = cell(x, y); return M[k] === 1 && h > Z[k] - 0.004 && h < Z[k] + REACH + 0.02; })) return true;
    return wideX < 12 * S && wideY < 12 * S && over(X, Y, H, p, q, r, S / 2, (h, x, y) => M[cell(x, y)] === 1 && F.at(u0 + x / 256, v1 - y / 256, h - REACH - 0.02, h + 0.3) < h + 0.004);
  };
  const len = (p: number, q: number): number => Math.hypot(X[p] - X[q], Y[p] - Y[q]), least = fine ? 56 : 160, off = 26 /* 10 cm: so far beside a floor the ground is again as it was */;
  /** Where to divide an edge: at the end of the floor, and 10 cm beside it; -1 where there is no need. */
  const border = (p: number, q: number): number => {
    const l = len(p, q); if (l < 40) return -1; const on = (w: number): boolean => { const h = H0[p] + (H0[q] - H0[p]) * w; return lower(X[p] + (X[q] - X[p]) * w, Y[p] + (Y[q] - Y[p]) * w, h) < h - 1e-6; }, n = Math.min(64, Math.ceil(l / 10)); let best = -1, was = on(0);
    for (let i = 1; i <= n; i++) { const now = on(i / n); if (now !== was) { let lo = (i - 1) / n, hi = i / n; for (let k = 0; k < 6; k++) { const m = (lo + hi) / 2; if (on(m) === was) lo = m; else hi = m; } const w = was ? lo - 2 / l : hi + 2 / l; if (w * l > 6 && (1 - w) * l > 6 && Math.abs(w - 0.5) < Math.abs(best - 0.5)) best = w; } was = now; } return best;
  };
  const drop = (v: number): boolean => H0[v] - H[v] > 0.02;
  /** The edge of a triangle that is to be divided: first corner 0 ... 2 and the place on it. */
  const need = (t: number): [number, number] | null => {
    if (T.faces[face[t]].flag & 4) return null; const e = [0, 1, 2].map((k): [number, number, number] => { const p = tri[t * 3 + k], q = tri[t * 3 + ((k + 1) % 3)]; return [k, p, q]; }).sort((x, y) => len(y[1], y[2]) - len(x[1], x[2])), bad = pokes(t);
    for (const [k, p, q] of e) { if (!bad && drop(p) === drop(q)) continue; const w = border(p, q); if (w > 0) return [k, w]; if (fine && drop(p) !== drop(q)) { const l = len(p, q); if (l > 44) return [k, drop(p) ? off / l : 1 - off / l]; } }
    return bad && len(e[0][1], e[0][2]) > least ? [e[0][0], 0.5] : null;
  };
  let todo: number[] = []; for (let t = 0; t < face.length; t++) if (need(t)) todo.push(t); const right = (): void => { for (let v = 0; v < X.length; v++) if (H[v] !== H0[v] || round(cell(X[v], Y[v]), 1, (q) => M[q] === 1)) T.fix.add(X[v] * 65536 + Y[v]); T.h = Float64Array.from(H); }; if (!todo.length) { right(); return stats; }
  // ---- divided together with whatever hangs on the same edge, or a slit would open
  const place = new Map<string, number>(), P = X.map((x, v) => { const k = `${x},${Y[v]},${Math.round(H0[v] * 1000)}`; let p = place.get(k); if (p === undefined) place.set(k, (p = place.size)); return p; }), W = 2 ** 26, key = (p: number, q: number): number => (P[p] < P[q] ? P[p] * W + P[q] : P[q] * W + P[p]), edges = new Map<number, number[]>(), hang = (p: number, q: number, t: number): void => { const k = key(p, q), l = edges.get(k); if (l) l.push(t); else edges.set(k, [t]); };
  for (let t = 0; t < face.length; t++) for (let k = 0; k < 3; k++) hang(tri[t * 3 + k], tri[t * 3 + ((k + 1) % 3)], t); let places = place.size; const turn = (p: number, q: number, r: number, x = X[r], y = Y[r]): number => (X[q] - X[p]) * (y - Y[p]) - (Y[q] - Y[p]) * (x - X[p]), stuck = new Set<number>();
  const divide = (p: number, q: number, w: number): boolean => {
    const k = key(p, q), l = edges.get(k)!, x = Math.round(X[p] + (X[q] - X[p]) * w), y = Math.round(Y[p] + (Y[q] - Y[p]) * w), h = H0[p] + (H0[q] - H0[p]) * w, low = lower(x, y, h), hit = l.map((t) => { const i = [0, 1, 2].find((c) => key(tri[t * 3 + c], tri[t * 3 + ((c + 1) % 3)]) === k)!; return [t, i]; });
    for (const [t, i] of hit) { if (T.faces[face[t]].flag & 4) continue; const c = tri[t * 3 + i], d = tri[t * 3 + ((i + 1) % 3)], r = tri[t * 3 + ((i + 2) % 3)], s = Math.sign(turn(c, d, r)); if (!(turn(r, c, r, x, y) * s > 24 && turn(d, r, d, x, y) * s > 24)) return false; } // it would turn over or be a needle
    const id = places++, made = new Map<number, number>(); edges.delete(k); for (const [t, i] of hit) {
      const c = tri[t * 3 + i], d = tri[t * 3 + ((i + 1) % 3)], r = tri[t * 3 + ((i + 2) % 3)], own = c < d ? c * W + d : d * W + c, g = P[c] === P[p] ? w : 1 - w; let m = made.get(own);
      if (m === undefined) { m = X.length; made.set(own, m); const mix = (A: number[], u: number, v: number): number => A[u] + (A[v] - A[u]) * g; X.push(x); Y.push(y); H0.push(h); H.push(low); E.push(Math.round(mix(E, c, d))); for (let j = 0; j < 3; j++) N.push(Math.round(mix(N, c * 3 + j, d * 3 + j))); Q.push(Math.round(mix(Q, c, d))); R.push(Math.round(mix(R, c, d))); P.push(id); }
      const u = face.length; face.push(face[t]); tri.push(m, d, r); tri[t * 3 + ((i + 1) % 3)] = m; const o = edges.get(key(d, r))!; o[o.indexOf(t)] = u; hang(c, m, t); hang(m, d, u); hang(m, r, t); hang(m, r, u); todo.push(t, u);
    }
    stats.cuts++; return true;
  };
  for (let turns = 0; todo.length && turns < 40000 && stats.cuts < 8000; turns++) { const t = todo.pop()!; if (stuck.has(t)) continue; const e = need(t); if (e && !divide(tri[t * 3 + e[0]], tri[t * 3 + ((e[0] + 1) % 3)], e[1]) && !(e[1] !== 0.5 && len(tri[t * 3 + e[0]], tri[t * 3 + ((e[0] + 1) % 3)]) > least && divide(tri[t * 3 + e[0]], tri[t * 3 + ((e[0] + 1) % 3)], 0.5))) stuck.add(t); }
  todo = []; T.faces.forEach((f) => { f.tri = []; }); face.forEach((i, t) => { T.faces[i].tri.push(tri[t * 3], tri[t * 3 + 1], tri[t * 3 + 2]); }); if (X.length > n0) { T.x = Int32Array.from(X); T.y = Int32Array.from(Y); T.e = Uint8Array.from(E); T.nrm = Int8Array.from(N); T.s = Int32Array.from(Q); T.t = Int32Array.from(R); } right(); return stats;
}

/** Calls f for every place of a lattice of step s (at the middle of its squares) that lies in a triangle: height, place. Ends when f says so, and tells whether it did. */
function over(X: ArrayLike<number>, Y: ArrayLike<number>, H: ArrayLike<number>, a: number, b: number, c: number, s: number, f: (h: number, x: number, y: number) => boolean): boolean {
  const ax = X[a], ay = Y[a], bx = X[b] - ax, by = Y[b] - ay, cx = X[c] - ax, cy = Y[c] - ay, d = bx * cy - cx * by; if (Math.abs(d) < 1) return false;
  const lo = (p: number, q: number, r: number): number => Math.max(0, Math.ceil(Math.min(p, q, r) / s - 0.5)), hi = (p: number, q: number, r: number): number => Math.floor(Math.max(p, q, r) / s - 0.5);
  for (let j = lo(ay, Y[b], Y[c]); j <= hi(ay, Y[b], Y[c]); j++) for (let i = lo(ax, X[b], X[c]); i <= hi(ax, X[b], X[c]); i++) { const x = (i + 0.5) * s, y = (j + 0.5) * s, p = ((x - ax) * cy - cx * (y - ay)) / d, q = (bx * (y - ay) - (x - ax) * by) / d; if (p < -1e-3 || q < -1e-3 || p + q > 1.001) continue; if (f(H[a] + (H[b] - H[a]) * p + (H[c] - H[a]) * q, x, y)) return true; }
  return false;
}
