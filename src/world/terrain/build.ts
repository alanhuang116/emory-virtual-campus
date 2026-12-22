import earcut from 'three/src/extras/lib/earcut.js';
import type { Face, FlatTile, GroundData, Soil } from './data.ts';
import type { CutCells } from './cut.ts';

/** Finished geometry of one ground tile, world coordinates. groups = how many indices belong to soft ground, paving and streets, in this order (set by chop). */
export interface TileMesh { pos: Float32Array; nrm: Int8Array; uv: Float32Array; mat: Uint8Array; mix: Uint8Array; idx: Uint32Array; sphere: [number, number, number, number]; tris: number; groups?: [number, number, number] }
/** Which of the three near programs (shader.ts) draws a material code; the kind of a marking (code >> 5) does not matter. */
export const setOf = (mat: number): 0 | 1 | 2 => { const c = mat & 31; return c === 0 || c === 6 || c === 7 || (c > 10 && c < 14) ? 0 : c === 4 || c === 5 || c === 9 || c === 10 ? 2 : 1; };
export interface Heights { data: Float32Array; cols: number; rows: number; x0: number; y1: number }

const Q = 2048; // vertices are merged on a 1/2048 m grid
const KERB = 14, BED = 6, SIDE = 2 ** 36; // vertices on a step belong to one side of it: their keys carry the number of cell and side above this bit
/** Mulch lies on the ground like a flat cushion, `e` metres from the edge of the bed (the shrubs and the grass count on the same shape); the narrow strip along a wall lies a little lower than the lawn. */
const mound = (e: number, sunk: boolean): number => { const t = Math.min(1, Math.max(0, e / (sunk ? 0.12 : 0.25))); return (sunk ? -0.025 : 0.05) * t * t * (3 - 2 * t); };
/** Materials with a firm edge that lawns wear thin against. */
const FIRM = new Set([1, 2, 3, 4, 5, 8, 9, 14, 15]);

class Out {
  n = 0; m = 0; pos = new Float32Array(3 * 65536); nrm = new Int8Array(4 * 65536); uv = new Float32Array(2 * 65536); mat = new Uint8Array(4 * 65536); mix = new Uint8Array(4 * 65536); idx = new Uint32Array(6 * 65536);
  private grow<T extends Float32Array | Int8Array | Uint8Array | Uint32Array>(a: T, need: number): T { if (need <= a.length) return a; const b = new (a.constructor as new (n: number) => T)(Math.max(need, a.length * 2)); b.set(a as never); return b; }
  vert(): number { const i = this.n++; if ((i + 1) * 4 > this.mat.length) { this.pos = this.grow(this.pos, (i + 1) * 3); this.nrm = this.grow(this.nrm, (i + 1) * 4); this.uv = this.grow(this.uv, (i + 1) * 2); this.mat = this.grow(this.mat, (i + 1) * 4); this.mix = this.grow(this.mix, (i + 1) * 4); } return i; }
  tri(a: number, b: number, c: number): void { if (a === b || b === c || a === c) return; if (this.m + 3 > this.idx.length) this.idx = this.grow(this.idx, this.m + 3); this.idx[this.m++] = a; this.idx[this.m++] = b; this.idx[this.m++] = c; }
}

/** Open-addressing map from a vertex key to an index; `clear` is free. */
class Table {
  private key = new Float64Array(1 << 16); private val = new Int32Array(1 << 16); private gen = new Int32Array(1 << 16); private g = 1;
  clear(): void { this.g++; }
  private slot(k: number): number { let h = (Math.imul((k / 131072) | 0, 73856093) ^ Math.imul(k % 131072 | 0, 19349663)) & 65535; while (this.gen[h] === this.g && this.key[h] !== k) h = (h + 1) & 65535; return h; }
  get(k: number): number { const h = this.slot(k); return this.gen[h] === this.g ? this.val[h] : -1; }
  set(k: number, v: number): void { const h = this.slot(k); this.gen[h] = this.g; this.key[h] = k; this.val[h] = v; }
}

/** Convex polygons are flat arrays with this many numbers per corner: u (east), v (south), pattern u, pattern v, edge distance, upstand. */
const S = 6;
class Poly { n = 0; d = new Float64Array(S * 24); }

/** Cut p by the line k = au + bv; the part with a smaller value goes to lo, the rest to hi. New corners are computed in a fixed end order so that neighbours agree. */
function split(p: Poly, a: number, b: number, k: number, lo: Poly, hi: Poly): void {
  lo.n = hi.n = 0; const d = p.d, L = lo.d, H = hi.d;
  for (let i = 0; i < p.n; i++) {
    const o = i * S, q = ((i + 1) % p.n) * S, s = a * d[o] + b * d[o + 1] - k, t = a * d[q] + b * d[q + 1] - k;
    if (s <= 1e-9) { const w = lo.n++ * S; for (let c = 0; c < S; c++) L[w + c] = d[o + c]; }
    if (s >= -1e-9) { const w = hi.n++ * S; for (let c = 0; c < S; c++) H[w + c] = d[o + c]; }
    if ((s < -1e-9 && t > 1e-9) || (s > 1e-9 && t < -1e-9)) {
      const flip = d[o] > d[q] || (d[o] === d[q] && d[o + 1] > d[q + 1]), A = flip ? q : o, B = flip ? o : q, sa = flip ? t : s, sb = flip ? s : t, f = sa / (sa - sb), x = lo.n++ * S, y = hi.n++ * S;
      for (let c = 0; c < S; c++) L[x + c] = d[A + c] + (d[B + c] - d[A + c]) * f;
      if (b === 0) L[x] = k / a; else if (a === 0) L[x + 1] = k / b; else if (a === 1 && b === -1) L[x + 1] = L[x] - k;
      for (let c = 0; c < S; c++) H[y + c] = L[x + c];
    }
  }
}

/** Where a line meets the edges of the grid triangles of `s` metres, both ends included, as fractions of its length. */
function crossings(x0: number, y0: number, x1: number, y1: number, s: number): number[] {
  const ts = [0, 1], add = (a: number, b: number): void => { if (Math.abs(b - a) < 1e-9) return; const lo = Math.ceil(Math.min(a, b) / s + 1e-6), hi = Math.floor(Math.max(a, b) / s - 1e-6); for (let k = lo; k <= hi; k++) ts.push((k * s - a) / (b - a)); }; add(x0, x1); add(y0, y1); add(x0 - y0, x1 - y1); return ts.sort((a, b) => a - b);
}

export class Mesher {
  private out!: Out; private verts = new Table(); private own = new Table(); private solid = new Table(); private fr = new Float64Array(3);
  private pool: Poly[] = Array.from({ length: 16 }, () => new Poly()); private gn = new Table();
  /** 2 m cells that the coarser level draws in 1 m detail because a step runs through them; slopes of grid nodes beside a step, taken from their own side only. */
  private fines = new Uint8Array(720 * 720); private grad = new Map<number, [number, number]>();
  constructor(private ground: GroundData, private h: Heights, private soil: Soil, private cuts: CutCells | null = null) {
    if (!cuts) return; const W = h.cols, E = new Set<number>(), S = new Set<number>(), at = [0, 0, 0, 0];
    for (let k = 0; k < cuts.n; k++) {
      const c = cuts.cell[k] % 1440, r = Math.floor(cuts.cell[k] / 1440), i = r * W + c; this.fines[(r >> 1) * 720 + (c >> 1)] = 1; at.fill(-1);
      for (let t = cuts.tfirst[k]; t < cuts.tfirst[k + 1]; t++) for (let q = 0; q < 3; q++) { const w = cuts.tri[t * 3 + q], a = cuts.u[w], b = cuts.v[w]; if ((a === 0 || a === 1) && (b === 0 || b === 1)) at[b * 2 + a] = cuts.face[t]; }
      if (at[0] !== at[1]) E.add(i); if (at[2] !== at[3]) E.add(i + W); if (at[0] !== at[2]) S.add(i); if (at[1] !== at[3]) S.add(i + 1);
    }
    const slope = (i: number, d: number, X: Set<number>): number => { let g = 0, n = 0; if (!X.has(i) && i + d < h.data.length) { g += h.data[i + d] - h.data[i]; n++; } if (!X.has(i - d) && i >= d) { g += h.data[i] - h.data[i - d]; n++; } return n ? g / n : 0; }, seen = new Set<number>();
    for (const i of E) { seen.add(i); seen.add(i + 1); } for (const i of S) { seen.add(i); seen.add(i + W); } for (const i of seen) this.grad.set(i, [slope(i, 1, E), slope(i, W, S)]);
  }

  private fine(C: number, R: number): boolean { return C < 0 || R < 0 || C > 719 || R > 719 || this.fines[R * 720 + C] === 1; }
  /** Height of a grid node at the coarser level: where detail ends the nodes in between lie on the edge of the 2 m cell next to them. */
  private node(c: number, r: number): number {
    const d = this.h.data, W = this.h.cols, i = r * W + c; if ((c & 1) === (r & 1)) return d[i]; const C = c >> 1, R = r >> 1;
    return c & 1 ? (this.fine(C, R - 1) && this.fine(C, R) ? d[i] : (d[i - 1] + d[i + 1]) / 2) : this.fine(C - 1, R) && this.fine(C, R) ? d[i] : (d[i - W] + d[i + W]) / 2;
  }
  /** Height on triangle t of the cut cell in column c, row r. */
  private onStep(t: number, c: number, r: number, u: number, v: number, s: number): number { const k = this.cuts!; return k.plane(t, u - c, v - r, s === 1 ? undefined : (i) => { const a = k.u[i], b = k.v[i]; return (a === 0 || a === 1) && (b === 0 || b === 1) ? this.node(c + a, r + b) : k.h[i]; }); }

  /** Height at u east and v south of the core's north-west corner on a grid of `s` metres, cut from north-west to south-east like TerrainData.height(). */
  height(u: number, v: number, s: number): number {
    const { data, cols, rows } = this.h;
    if (this.cuts && s < 3) {
      const c = Math.min(Math.max(Math.floor(u + 1e-7), 0), cols - 2), r = Math.min(Math.max(Math.floor(v + 1e-7), 0), rows - 2), k = this.cuts.find(c, r); if (k >= 0) return this.onStep(this.cuts.pick(k, u - c, v - r), c, r, u, v, s);
      if (s === 2 && this.fine(c >> 1, r >> 1)) { const fx = u - c, fy = v - r, a = this.node(c, r), e = this.node(c + 1, r + 1); if (fx >= fy) { const b = this.node(c + 1, r); return a + (b - a) * fx + (e - b) * fy; } const d = this.node(c, r + 1); return a + (d - a) * fy + (e - d) * fx; }
    } const c = Math.min(Math.max(Math.floor(u / s + 1e-7), 0), (cols - 1) / s - 1) * s, r = Math.min(Math.max(Math.floor(v / s + 1e-7), 0), (rows - 1) / s - 1) * s, fx = (u - c) / s, fy = (v - r) / s, i = r * cols + c, a = data[i], e = data[i + s * cols + s];
    if (fx >= fy) { const b = data[i + s]; return a + (b - a) * fx + (e - b) * fy; } const d = data[i + s * cols]; return a + (d - a) * fy + (e - d) * fx;
  }
  /** Smooth ground slope: d height / d u and d v, from the full-resolution grid whatever the level of detail; beside a step only from the side that the point lies on. */
  private slope(u: number, v: number, o: Float64Array): void {
    const { data, cols, rows } = this.h, g = (c: number, r: number): number => data[Math.min(Math.max(r, 0), rows - 1) * cols + Math.min(Math.max(c, 0), cols - 1)], t = this.on, k = this.cuts; const c = t < 0 ? Math.floor(u) : this.cc, r = t < 0 ? Math.floor(v) : this.cr, fx = u - c, fy = v - r; let gu = 0, gv = 0, sum = 0, sides = 15;
    if (t >= 0) { sides = 0; const f = k!.face[t], q = k!.find(c, r); for (let a = k!.tfirst[q]; a < k!.tfirst[q + 1]; a++) if (k!.face[a] === f) for (let i = 0; i < 3; i++) { const w = k!.tri[a * 3 + i], x = k!.u[w], y = k!.v[w]; if ((x === 0 || x === 1) && (y === 0 || y === 1)) sides |= 1 << (y * 2 + x); } }
    for (let q = 0; q < 4; q++) { if (!(sides & (1 << q))) continue; const cc = c + (q & 1), rr = r + (q >> 1), w = (q & 1 ? fx : 1 - fx) * (q >> 1 ? fy : 1 - fy) + (t < 0 ? 0 : 0.02); if (w > 0) { const m = k ? this.grad.get(rr * cols + cc) : undefined; sum += w; if (m) { gu += w * m[0]; gv += w * m[1]; } else { gu += w * (g(cc + 1, rr) - g(cc - 1, rr)) * 0.5; gv += w * (g(cc, rr + 1) - g(cc, rr - 1)) * 0.5; } } }
    if (sum > 0) { o[0] = gu / sum; o[1] = gv / sum; } else { const a = k!.plane(t, fx, fy); o[0] = k!.plane(t, fx + 1, fy) - a; o[1] = k!.plane(t, fx, fy + 1) - a; }
  }
  /** The triangle of a cut cell that is being filled (-1: plain grid), the column and row of its cell, and what its vertex keys carry. */
  private on = -1; private cc = 0; private cr = 0; private salt = 0; private drawn = new Set<number>();
  private sl = new Float64Array(2);
  private put(u: number, v: number, y: number, pu: number, pv: number, mat: number, ang: number, seed: number, flag: number, e: number, tiltU = 0, tiltV = 0): number {
    const o = this.out, i = o.vert(), s = this.soil, u0 = u, v0 = v; o.pos[i * 3] = u + this.h.x0; o.pos[i * 3 + 1] = y; o.pos[i * 3 + 2] = v - this.h.y1; this.slope(u, v, this.sl); let nx = -this.sl[0] + tiltU, nz = -this.sl[1] + tiltV, ny = 1; const l = 1 / Math.hypot(nx, ny, nz); nx *= l; ny *= l; nz *= l;
    o.nrm[i * 4] = Math.round(nx * 127); o.nrm[i * 4 + 1] = Math.round(ny * 127); o.nrm[i * 4 + 2] = Math.round(nz * 127); o.uv[i * 2] = pu; o.uv[i * 2 + 1] = pv; o.mat[i * 4] = mat; o.mat[i * 4 + 1] = ang; o.mat[i * 4 + 2] = seed; o.mat[i * 4 + 3] = flag;
    const cu = Math.min(Math.max(u0 / s.res - 0.5, 0), s.cols - 1.001), cv = Math.min(Math.max(v0 / s.res - 0.5, 0), s.rows - 1.001), c = cu | 0, r = cv | 0, fx = cu - c, fy = cv - r; o.mix[i * 4] = Math.min(255, Math.round(e * 100));
    const W = s.cols * 4; for (let k = 0; k < (mat ? 2 : 3); k++) { const q = (r * s.cols + c) * 4 + k, d = s.data, x = d[q] * (1 - fx) * (1 - fy) + d[q + 4] * fx * (1 - fy) + d[q + W] * (1 - fx) * fy + d[q + W + 4] * fx * fy; if (k < 2) o.mix[i * 4 + 1 + k] = x; else o.mat[i * 4 + 2] = x; }
    if (!mat) o.mat[i * 4 + 1] = s.data[(Math.round(cv) * s.cols + Math.round(cu)) * 4 + 3];
    const H = this.h.cols, gu = Math.min(Math.max(u0, 0), H - 1.001), gv = Math.min(Math.max(v0, 0), this.h.rows - 1.001), gc = gu | 0, gr = gv | 0, gx = gu - gc, gy = gv - gr, w = s.cols * s.rows * 4 + gr * H + gc, d = s.data;
    o.mix[i * 4 + 3] = d[w] * (1 - gx) * (1 - gy) + d[w + 1] * gx * (1 - gy) + d[w + H] * (1 - gx) * gy + d[w + H + 1] * gx * gy; return i;
  }

  build(lod: 0 | 1, ix: number, iy: number): TileMesh | null {
    const T = this.ground.tile(lod, ix, iy); if (!T.nv && !T.faces.length) return null;
    const size = this.ground.table.size[lod], s = lod ? 2 : 1, u0 = ix * size, v0 = this.h.rows - 1 - (iy + 1) * size, n = size / s; const out = (this.out = new Out()); this.solid.clear(); this.drawn.clear(); this.on = -1; this.salt = 0; this.skirt = lod ? 0.6 : 0.3; this.edge = [u0, u0 + size, v0, v0 + size]; this.prepareKerbs(T, u0, v0, size);
    const key = (u: number, v: number): number => Math.round((u - u0) * Q) * 262144 + Math.round((v - v0) * Q);
    // ---- paving, beds and kerb strips: cut along the height grid with their own coordinates
    const pu = new Float64Array(T.nv), pv = new Float64Array(T.nv), P = this.pool, U = new Float64Array(T.nv), V = new Float64Array(T.nv); for (let i = 0; i < T.nv; i++) { U[i] = u0 + T.x[i]; V[i] = v0 + size - T.y[i]; }
    const pieces: { c: number; p: Float64Array }[] = [], area = new Float32Array(n * n * 2);
    const cuts = this.cuts, level = lod ? 2 : 1, plain = (q: Poly, k: number, f: (cell: number, p: Poly) => void, id: number): void => { split(q, 1, -1, k, P[5], P[6]); if (P[5].n > 2) f(id < 0 ? -1 : id * 2 + 1, P[5]); if (P[6].n > 2) f(id < 0 ? -1 : id * 2, P[6]); };
    const leaf = (q: Poly, c: number, r: number, f: (cell: number, p: Poly) => void): void => { // a 1 m cell, column c, row r of the grid: along the triangles of a cut one
      const k = cuts!.find(c, r); if (k < 0) { plain(q, c - r, f, -1); return; } const { tri, u: X, v: Y } = cuts!; this.cc = c; this.cr = r;
      for (let t = cuts!.tfirst[k]; t < cuts!.tfirst[k + 1]; t++) {
        let w = q, spare = P[12];
        for (let e = 0; e < 3 && w.n > 2; e++) {
          let a = tri[t * 3 + e], b = tri[t * 3 + ((e + 1) % 3)]; const o = tri[t * 3 + ((e + 2) % 3)]; if ((X[a] === X[b] && (X[a] === 0 || X[a] === 1)) || (Y[a] === Y[b] && (Y[a] === 0 || Y[a] === 1))) continue; if (X[a] > X[b] || (X[a] === X[b] && Y[a] > Y[b])) { const m = a; a = b; b = m; }
          const A = Y[b] - Y[a], B = X[a] - X[b], K = A * (c + X[a]) + B * (r + Y[a]), hi = A * (c + X[o]) + B * (r + Y[o]) > K; split(w, A, B, K, hi ? P[10] : spare, hi ? spare : P[10]); w = spare; spare = spare === P[12] ? P[13] : P[12];
        }
        if (w.n > 2) { this.on = t; this.salt = (((r - v0) * size + (c - u0)) * 16 + cuts!.face[t] + 1) * SIDE; this.drawn.add(t); f(-1, w); }
      }
      this.on = -1; this.salt = 0;
    };
    const cut = (f: (cell: number, p: Poly) => void, s = level): void => { // slices P[0]
      const n = size / s;
      let lo = 1e9, hi = -1e9; for (let i = 0; i < P[0].n; i++) { const a = P[0].d[i * S]; if (a < lo) lo = a; if (a > hi) hi = a; }
      const c0 = Math.min(n - 1, Math.max(0, Math.floor((lo - u0) / s + 1e-7))), c1 = Math.max(c0, Math.min(n - 1, Math.ceil((hi - u0) / s - 1e-7) - 1)); let rest = P[0], spare = P[1];
      for (let c = c0; c <= c1; c++) {
        let col = rest; if (c < c1) { split(rest, 1, 0, u0 + (c + 1) * s, P[2], spare); col = P[2]; const t = rest; rest = spare; spare = t; } if (col.n < 3) continue;
        let vl = 1e9, vh = -1e9; for (let i = 0; i < col.n; i++) { const a = col.d[i * S + 1]; if (a < vl) vl = a; if (a > vh) vh = a; }
        const r0 = Math.min(n - 1, Math.max(0, Math.floor((vl - v0) / s + 1e-7))), r1 = Math.max(r0, Math.min(n - 1, Math.ceil((vh - v0) / s - 1e-7) - 1)); let rr = col, flip = 3;
        for (let r = r0; r <= r1; r++) {
          let q = rr; if (r < r1) { split(rr, 0, 1, v0 + (r + 1) * s, P[4], P[flip]); q = P[4]; rr = P[flip]; flip = 10 - flip; } if (q.n < 3) continue;
          const C = u0 + c * s, R = v0 + r * s;
          if (cuts && s === 1 && cuts.find(C, R) >= 0) leaf(q, C, R, f);
          else if (cuts && s === 2 && C < 1440 && R >= 0 && this.fine(C >> 1, R >> 1)) { split(q, 1, 0, C + 1, P[8], P[9]); for (let i = 0; i < 2; i++) { if (P[8 + i].n < 3) continue; split(P[8 + i], 0, 1, R + 1, P[14], P[15]); if (P[14].n > 2) leaf(P[14], C + i, R, f); if (P[15].n > 2) leaf(P[15], C + i, R + 1, f); } }
          else plain(q, C - R, f, r * n + c);
        }
      }
    };
    const load = (t: number): void => { const p = P[0]; p.n = 3; for (let k = 0; k < 3; k++) { const i = T.tri[t * 3 + k], o = k * S; p.d[o] = U[i]; p.d[o + 1] = V[i]; p.d[o + 2] = pu[i]; p.d[o + 3] = pv[i]; p.d[o + 4] = T.e[i]; p.d[o + 5] = T.up[i]; } };
    let id = 0;
    for (const f of T.faces) {
      id++; const lift = f.flag & 1; if (f.mat === 0 && !lift) continue;
      let ang = 0; const bed = f.mat === BED, under = (f.flag & 4) !== 0;
      if (f.frame && !bed) {
        let mu = 0, mv = 0, c = 0, first = true; const fr = this.fr; let x = 0, y = 0;
        for (let t = f.t0 * 3; t < f.t1 * 3; t++) { const i = T.tri[t]; this.ground.frame(f.frame, u0 + T.x[i], this.h.rows - 1 - (V[i]), fr); pu[i] = fr[0]; pv[i] = fr[1]; x += Math.cos(fr[2]); y += Math.sin(fr[2]); if (first || fr[0] < mu) mu = fr[0]; if (first || fr[1] < mv) mv = fr[1]; first = false; c++; }
        const per = 13.0048, bu = Math.floor(mu / per) * per, bv = f.frame < 0 ? Math.floor(mv / per) * per : 0; const seen = this.gn; seen.clear(); for (let t = f.t0 * 3; t < f.t1 * 3; t++) { const i = T.tri[t]; if (seen.get(i) < 0) { seen.set(i, 1); pu[i] -= bu; pv[i] -= bv; } } if (c) ang = Math.atan2(y, x);
      }
      const sunk = bed && f.frame === -2, seed = bed ? (f.frame === -1 ? 255 : 0) : f.mat === 1 ? this.joints(f.frame) : (Math.imul(f.frame * 7919 + f.mat * 131, 2654435761) >>> 24) & 255, a8 = Math.round(((ang / (2 * Math.PI)) % 1 + 1) * 256) & 255, fl = (f.frame > 0 ? 1 : 0) | (f.flag & 2) | (f.frame && !bed ? 8 : 0) | (f.mat === 1 && f.frame > 0 ? this.ground.chains[f.frame - 1].v << 4 : 0); this.own.clear();
      if (under) { this.under(T, f, U, V, load, cut); continue; }
      for (let t = f.t0; t < f.t1; t++) {
        load(t); cut((_c, p) => {
          const ids: number[] = [];
          for (let i = 0; i < p.n; i++) {
            const o = i * S, u = p.d[o], v = p.d[o + 1], k0 = key(u, v), k = k0 + this.salt; let j = this.own.get(k);
            if (j < 0) { let tu = 0, tv = 0; if (f.mat === KERB && lift && p.d[o + 5] > 0.03 && p.d[o + 4] >= 0) { this.kerbTilt(u, v); tu = this.kt[0]; tv = this.kt[1]; } j = this.put(u, v, (this.on < 0 ? this.height(u, v, s) : this.onStep(this.on, this.cc, this.cr, u, v, s)) + (lift ? p.d[o + 5] : 0) + (bed && !lod ? mound(p.d[o + 4], sunk) : 0), p.d[o + 2], p.d[o + 3], f.mat, a8, seed, fl, p.d[o + 4], tu, tv); this.own.set(k, j); this.solid.set(k0, 1); } ids.push(j);
          }
          this.fan(p, ids);
        });
      }
    }
    // ---- lawn, woodland and gardens: whole grid triangles where nothing cuts them, otherwise one merged outline per grid triangle; beside a step the pieces stay as they are
    const loose: { p: Float64Array; on: number; cc: number; cr: number; salt: number }[] = [];
    for (const f of T.faces) { if (f.mat !== 0 || f.flag & 1) continue; for (let t = f.t0; t < f.t1; t++) { load(t); cut((c, p) => { if (c < 0) { const d = new Float64Array(p.n * 2); for (let i = 0; i < p.n; i++) { d[i * 2] = p.d[i * S]; d[i * 2 + 1] = p.d[i * S + 1]; } loose.push({ p: d, on: this.on, cc: this.cc, cr: this.cr, salt: this.salt }); return; } const d = new Float64Array(p.n * 2); let A = 0; for (let i = 0; i < p.n; i++) { d[i * 2] = p.d[i * S]; d[i * 2 + 1] = p.d[i * S + 1]; } for (let i = 1; i < p.n - 1; i++) A += (d[i * 2] - d[0]) * (d[i * 2 + 3] - d[1]) - (d[i * 2 + 1] - d[1]) * (d[i * 2 + 2] - d[0]); area[c] += Math.abs(A) / 2; pieces.push({ c, p: d }); }); } }
    this.own.clear(); const V0 = (u: number, v: number): number => { const k = key(u, v) + this.salt; let j = this.own.get(k); if (j < 0) { j = this.put(u, v, this.on < 0 ? this.height(u, v, s) : this.onStep(this.on, this.cc, this.cr, u, v, s), 0, 0, 0, 0, 0, 0, lod ? 2.55 : this.toEdge(u - u0, v - v0)); this.own.set(k, j); } return j; }; if (!lod) this.edges(T, U, V, u0, v0);
    pieces.sort((a, b) => a.c - b.c); const full = 0.5 * s * s - 2e-4 * s;
    for (let i = 0; i < pieces.length;) {
      const c = pieces[i].c; let j = i; while (j < pieces.length && pieces[j].c === c) j++;
      const cu = u0 + ((c >> 1) % n) * s, cv = v0 + Math.floor((c >> 1) / n) * s;
      if (area[c] >= full) { const a = V0(cu, cv), e = V0(cu + s, cv + s); if (c & 1) { const d = V0(cu, cv + s); this.face(a, d, e); } else { const b = V0(cu + s, cv); this.face(a, e, b); } } else if (area[c] > 1e-5) this.merge(pieces, i, j, V0, key, u0, v0);
      i = j;
    }
    for (const q of loose) { this.on = q.on; this.cc = q.cc; this.cr = q.cr; this.salt = q.salt; const ids: number[] = []; for (let i = 0; i < q.p.length; i += 2) ids.push(V0(q.p[i], q.p[i + 1])); this.fan(null as never, ids); } this.on = -1; this.salt = 0;
    this.kerbs(T, u0, v0, size, s); if (cuts) this.steps(u0, v0, size, s);
    if (!out.m) return null; let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9, z0 = 1e9, z1 = -1e9; for (let i = 0; i < out.n; i++) { const x = out.pos[i * 3], y = out.pos[i * 3 + 1], z = out.pos[i * 3 + 2]; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; if (z < z0) z0 = z; if (z > z1) z1 = z; }
    return { pos: out.pos.slice(0, out.n * 3), nrm: out.nrm.slice(0, out.n * 4), uv: out.uv.slice(0, out.n * 2), mat: out.mat.slice(0, out.n * 4), mix: out.mix.slice(0, out.n * 4), idx: out.idx.slice(0, out.m), tris: out.m / 3, sphere: [(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, Math.hypot(x1 - x0, y1 - y0, z1 - z0) / 2] };
  }

  /** Ground under a building: plain paving in 4 m steps, only there so that no hole can open; a curtain along its outline closes the steps to the finer ground outside. */
  private under(T: FlatTile, f: Face, U: Float64Array, V: Float64Array, load: (t: number) => void, cut: (f: (cell: number, p: Poly) => void, s?: number) => void): void {
    let near = false; if (this.cuts) { let a = 1e9, b = -1e9, c = 1e9, d = -1e9; for (let t = f.t0 * 3; t < f.t1 * 3; t++) { const i = T.tri[t]; a = Math.min(a, U[i]); b = Math.max(b, U[i]); c = Math.min(c, V[i]); d = Math.max(d, V[i]); } for (let r = Math.floor(c); r <= d && !near; r++) for (let q = Math.floor(a); q <= b; q++) if (this.cuts.find(q, r) >= 0) { near = true; break; } } // a pit or a step below the house: in full detail
    const n = T.nv, rim = new Map<number, [number, number]>(), [u0, , v0] = this.edge, at = (u: number, v: number): number => { const k = Math.round((u - u0) * Q) * 262144 + Math.round((v - v0) * Q) + this.salt; let j = this.own.get(k); if (j < 0) { j = this.put(u, v, this.on < 0 ? this.height(u, v, 1) : this.onStep(this.on, this.cc, this.cr, u, v, 1), u, v, 1, 0, 76, 0, 2.55); this.own.set(k, j); } return j; };
    for (let t = f.t0; t < f.t1; t++) { load(t); cut((_c, p) => { const ids: number[] = []; for (let i = 0; i < p.n; i++) ids.push(at(p.d[i * S], p.d[i * S + 1])); this.fan(p, ids); }, near ? 1 : 4); for (let k = 0; k < 3; k++) { const a = T.tri[t * 3 + k], b = T.tri[t * 3 + ((k + 1) % 3)], e = a < b ? a * n + b : b * n + a; if (!rim.delete(e)) rim.set(e, [a, b]); } }
    const o = this.out, d = 2e-3, seam = (u: number, v: number): number => { // two vertices at the outline: above and below whatever ground meets there
      let lo = 1e9, hi = -1e9; for (let q = 0; q < 4; q++) { const h = this.height(u + (q & 1 ? d : -d), v + (q & 2 ? d : -d), 1); lo = Math.min(lo, h); hi = Math.max(hi, h); } const j = this.put(u, v, hi + 0.045, u, v, 1, 0, 76, 0, 2.55); this.put(u, v, lo - 0.35, u, v, 1, 0, 76, 0, 2.55); return j; };
    for (const [a, b] of rim.values()) { let p = -1; for (const q of crossings(U[a], V[a], U[b], V[b], 1)) { const j = seam(U[a] + (U[b] - U[a]) * q, V[a] + (V[b] - V[a]) * q); if (p >= 0) { o.tri(p, p + 1, j); o.tri(j, p + 1, j + 1); o.tri(p, j, p + 1); o.tri(j, j + 1, p + 1); } p = j; } }
  }

  /** Upright faces of the steps inside the tile, wherever ground is drawn at their foot.  Retaining walls and copings stand in front of most of them; these see to it that no slit stays open. */
  private steps(u0: number, v0: number, size: number, s: number): void {
    const k = this.cuts!, o = this.out;
    for (let r = Math.max(v0, 0); r < v0 + size; r++) for (let c = Math.max(u0, 0); c < u0 + size; c++) {
      const q = k.find(c, r); if (q < 0) continue; const sides = new Map<number, number>();
      for (let t = k.tfirst[q]; t < k.tfirst[q + 1]; t++) for (let e = 0; e < 3; e++) {
        const a = k.tri[t * 3 + e], b = k.tri[t * 3 + ((e + 1) % 3)], pa = Math.round(k.u[a] * 128) * 129 + Math.round(k.v[a] * 128), pb = Math.round(k.u[b] * 128) * 129 + Math.round(k.v[b] * 128), id = Math.min(pa, pb) * 16641 + Math.max(pa, pb), other = sides.get(id); if (other === undefined) { sides.set(id, t); continue; } if (k.face[other] === k.face[t] || (k.face[other] ^ k.face[t]) & 128) continue;
        const ua = c + k.u[a], va = r + k.v[a], ub = c + k.u[b], vb = r + k.v[b], h = (w: number, u: number, v: number): number => this.onStep(w, c, r, u, v, s); let up = t, low = other; if (h(t, ua, va) + h(t, ub, vb) < h(other, ua, va) + h(other, ub, vb)) { up = other; low = t; } if (!this.drawn.has(low)) continue;
        const f = low * 3, mu = (k.u[k.tri[f]] + k.u[k.tri[f + 1]] + k.u[k.tri[f + 2]]) / 3 + c - ua, mv = (k.v[k.tri[f]] + k.v[k.tri[f + 1]] + k.v[k.tri[f + 2]]) / 3 + r - va, du = ub - ua, dv = vb - va, L = Math.hypot(du, dv); let nx = dv / L, nz = -du / L; const flip = nx * mu + nz * mv < 0; if (flip) { nx = -nx; nz = -nz; } // toward the lower side
        const mk = (u: number, v: number, y: number): number => { const j = this.put(u, v, y, nz * u - nx * v, y, KERB, 0, 0, 4, 2.55); o.nrm[j * 4] = Math.round(nx * 127); o.nrm[j * 4 + 1] = 6; o.nrm[j * 4 + 2] = Math.round(nz * 127); return j; };
        const a0 = mk(ua, va, h(low, ua, va) - 0.05), a1 = mk(ua, va, Math.max(h(up, ua, va), h(low, ua, va))), b0 = mk(ub, vb, h(low, ub, vb) - 0.05), b1 = mk(ub, vb, Math.max(h(up, ub, vb), h(low, ub, vb))); if (flip) { o.tri(b0, b1, a0); o.tri(a0, b1, a1); } else { o.tri(a0, a1, b0); o.tri(b0, a1, b1); }
      }
    }
  }

  /** Distance of the joints between concrete slabs in 4 cm units, by the width of the walk; an odd number means one more joint along the middle. */
  private joints(frame: number): number { const w = frame > 0 ? this.ground.chains[frame - 1].w : 9, s = w < 1.75 ? 1.52 : w < 2.3 && frame % 3 ? 1.84 : w < 3.6 ? 3.04 : 2.4; return (Math.round(s / 0.08) << 1) | (w > 3.6 ? 1 : 0); }
  private skirt = 0.3; private edge = [0, 0, 0, 0];
  /** Emit a triangle and hang a short curtain from any side that lies on the tile border, so differences between levels never show the void. */
  private face(a: number, b: number, c: number): void {
    const o = this.out; o.tri(a, b, c); const E = this.edge, X = this.h.x0, Z = this.h.y1, on = (i: number): number => { const u = o.pos[i * 3] - X, v = o.pos[i * 3 + 2] + Z, t = 1e-3; return (Math.abs(u - E[0]) < t ? 1 : 0) | (Math.abs(u - E[1]) < t ? 2 : 0) | (Math.abs(v - E[2]) < t ? 4 : 0) | (Math.abs(v - E[3]) < t ? 8 : 0); }; const A = on(a), B = on(b), C = on(c);
    if (A & B) this.curtain(a, b); if (B & C) this.curtain(b, c); if (C & A) this.curtain(c, a);
  }
  private curtain(a: number, b: number): void {
    const o = this.out, low = (i: number): number => { const j = o.vert(); o.pos[j * 3] = o.pos[i * 3]; o.pos[j * 3 + 1] = o.pos[i * 3 + 1] - this.skirt; o.pos[j * 3 + 2] = o.pos[i * 3 + 2]; for (let k = 0; k < 4; k++) { o.nrm[j * 4 + k] = o.nrm[i * 4 + k]; o.mat[j * 4 + k] = o.mat[i * 4 + k]; o.mix[j * 4 + k] = o.mix[i * 4 + k]; } o.uv[j * 2] = o.uv[i * 2]; o.uv[j * 2 + 1] = o.uv[i * 2 + 1]; return j; };
    const c = low(a), d = low(b); o.tri(a, c, b); o.tri(b, c, d);
  }
  private fan(_p: Poly, ids: number[]): void { for (let i = 1; i < ids.length - 1; i++) this.face(ids[0], ids[i], ids[i + 1]); }

  /** Pieces i..j of one grid triangle are coplanar: join them, drop corners that only came from cutting, triangulate the outline. */
  private merge(pc: { c: number; p: Float64Array }[], i: number, j: number, V0: (u: number, v: number) => number, key: (u: number, v: number) => number, u0: number, v0: number): void {
    const E = new Map<number, number[]>(); let bad = false;
    for (let k = i; k < j; k++) { const p = pc[k].p, n = p.length / 2; for (let q = 0; q < n; q++) { const a = key(p[q * 2], p[q * 2 + 1]), r = (q + 1) % n, b = key(p[r * 2], p[r * 2 + 1]); if (a === b) continue; const back = E.get(b), at = back ? back.indexOf(a) : -1; if (at >= 0) { back!.splice(at, 1); if (!back!.length) E.delete(b); } else { const l = E.get(a); if (l) l.push(b); else E.set(a, [b]); } } }
    const px = (k: number): number => u0 + Math.floor(k / 262144) / Q, py = (k: number): number => v0 + (k % 262144) / Q, loops: number[][] = [];
    while (E.size && !bad) { const s0 = E.keys().next().value as number; let a = s0; const l: number[] = []; for (let g = 0; ; g++) { const o = E.get(a); if (!o || g > 4000) { bad = true; break; } const b = o.pop()!; if (!o.length) E.delete(a); l.push(a); a = b; if (a === s0) break; } if (!bad) loops.push(l); }
    if (bad) { for (let k = i; k < j; k++) { const p = pc[k].p, ids: number[] = []; for (let q = 0; q < p.length / 2; q++) ids.push(V0(p[q * 2], p[q * 2 + 1])); this.fan(null as never, ids); } return; }
    const clean: { r: number[]; a: number }[] = [];
    for (const l of loops) {
      let r = l; for (let pass = 0; pass < 2; pass++) r = r.filter((k, q) => { if (this.solid.get(k) >= 0) return true; const a = r[(q + r.length - 1) % r.length], b = r[(q + 1) % r.length], dx = px(b) - px(a), dy = py(b) - py(a); return Math.abs((px(k) - px(a)) * dy - (py(k) - py(a)) * dx) > 7e-4 * Math.hypot(dx, dy) + 1e-7; }); if (r.length < 3) continue;
      let A = 0; for (let q = 0; q < r.length; q++) { const b = r[(q + 1) % r.length]; A += px(r[q]) * py(b) - px(b) * py(r[q]); } if (Math.abs(A) > 2e-5) clean.push({ r, a: A });
    }
    const sign = Math.sign(clean.reduce((m, l) => (Math.abs(l.a) > Math.abs(m) ? l.a : m), 0)), outer = clean.filter((l) => Math.sign(l.a) === sign), holes = clean.filter((l) => Math.sign(l.a) !== sign);
    const tri: number[] = []; let sum = 0, want = 0; for (let k = i; k < j; k++) { const p = pc[k].p; for (let q = 1; q < p.length / 2 - 1; q++) want += Math.abs((p[q * 2] - p[0]) * (p[q * 2 + 3] - p[1]) - (p[q * 2 + 1] - p[1]) * (p[q * 2 + 2] - p[0])); }
    outer.forEach((l, q) => {
      const pts: number[] = [], hi: number[] = [], all: number[] = [], add = (r: number[]): void => { for (const k of r) { pts.push(px(k), py(k)); all.push(k); } }; add(l.r); if (outer.length === 1 || q === 0) for (const h of holes) { hi.push(all.length); add(h.r); } const t = earcut(pts, hi.length ? hi : undefined, 2);
      for (let k = 0; k < t.length; k += 3) { const [a, b, c] = [t[k], t[k + 1], t[k + 2]], w = (pts[b * 2] - pts[a * 2]) * (pts[c * 2 + 1] - pts[a * 2 + 1]) - (pts[b * 2 + 1] - pts[a * 2 + 1]) * (pts[c * 2] - pts[a * 2]); sum += Math.abs(w); if (w < 0) tri.push(all[a], all[b], all[c]); else if (w > 0) tri.push(all[a], all[c], all[b]); }
    });
    if (Math.abs(sum - want) > 1e-3) { for (let k = i; k < j; k++) { const p = pc[k].p, ids: number[] = []; for (let q = 0; q < p.length / 2; q++) ids.push(V0(p[q * 2], p[q * 2 + 1])); this.fan(null as never, ids); } return; } // odd outline: draw the pieces as they are
    for (let k = 0; k < tri.length; k += 3) this.face(V0(px(tri[k]), py(tri[k])), V0(px(tri[k + 1]), py(tri[k + 1])), V0(px(tri[k + 2]), py(tri[k + 2])));
  }

  private near: number[][] = Array.from({ length: 256 }, () => []); private eseg = new Float64Array(0);
  /** Collects the lines where lawn meets paving, in 2 m buckets, so that every lawn vertex knows its distance to the walk. */
  private edges(T: FlatTile, U: Float64Array, V: Float64Array, u0: number, v0: number): void {
    const n = T.nv, hard = new Map<number, number>(), soft = new Set<number>(); for (const l of this.near) l.length = 0;
    for (const f of T.faces) { const base = f.mat === 0 && !(f.flag & 1); if (!base && !FIRM.has(f.mat)) continue; for (let t = f.t0 * 3; t < f.t1 * 3; t += 3) for (let k = 0; k < 3; k++) { const a = T.tri[t + k], b = T.tri[t + ((k + 1) % 3)], e = a < b ? a * n + b : b * n + a; if (base) soft.add(e); else hard.set(e, (hard.get(e) ?? 0) + 1); } }
    const s: number[] = []; for (const [e, c] of hard) if (c === 1 && soft.has(e)) { const a = Math.floor(e / n), b = e % n; s.push(U[a] - u0, V[a] - v0, U[b] - u0, V[b] - v0); } this.eseg = Float64Array.from(s);
    for (let i = 0; i < s.length; i += 4) { const x0 = Math.max(0, Math.floor((Math.min(s[i], s[i + 2]) - 1.6) / 2)), x1 = Math.min(15, Math.floor((Math.max(s[i], s[i + 2]) + 1.6) / 2)), y0 = Math.max(0, Math.floor((Math.min(s[i + 1], s[i + 3]) - 1.6) / 2)), y1 = Math.min(15, Math.floor((Math.max(s[i + 1], s[i + 3]) + 1.6) / 2)); for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) this.near[y * 16 + x].push(i); }
  }
  private toEdge(u: number, v: number): number {
    const s = this.eseg; let best = 1.6 * 1.6; for (const i of this.near[Math.min(15, Math.max(0, (v / 2) | 0)) * 16 + Math.min(15, Math.max(0, (u / 2) | 0))]) { const dx = s[i + 2] - s[i], dy = s[i + 3] - s[i + 1], t = Math.min(1, Math.max(0, ((u - s[i]) * dx + (v - s[i + 1]) * dy) / (dx * dx + dy * dy || 1e-9))), x = u - s[i] - t * dx, y = v - s[i + 1] - t * dy, d = x * x + y * y; if (d < best) best = d; }
    return best >= 2.55 ? 2.55 : Math.sqrt(best);
  }
  private kt = [0, 0]; private kseg: Float64Array = new Float64Array(0);
  /** Lean of the surface normal at the rounded front edge of a kerb, toward the street. */
  private kerbTilt(u: number, v: number): void { const k = this.kseg; let best = 0.02; this.kt[0] = this.kt[1] = 0; for (let i = 0; i < k.length; i += 6) { const dx = k[i + 2] - k[i], dy = k[i + 3] - k[i + 1], L = dx * dx + dy * dy, t = Math.min(1, Math.max(0, ((u - k[i]) * dx + (v - k[i + 1]) * dy) / L)), d = Math.hypot(u - k[i] - t * dx, v - k[i + 1] - t * dy); if (d < best) { best = d; const l = 0.55 / Math.sqrt(L); this.kt[0] = k[i + 4] * l; this.kt[1] = k[i + 5] * l; } } }
  private prepareKerbs(T: FlatTile, u0: number, v0: number, size: number): void { const m = T.kerbs.length / 6, k = (this.kseg = new Float64Array(m * 6)); for (let i = 0; i < m; i++) { const a = T.kerbs, j = i * 6, x0 = u0 + a[j], y0 = v0 + size - a[j + 1], x1 = u0 + a[j + 2], y1 = v0 + size - a[j + 3]; k.set([x0, y0, x1, y1, y1 - y0, -(x1 - x0)], j); } }

  /** Upright kerb faces: street on the left of each segment as seen from above. */
  private kerbs(T: FlatTile, u0: number, v0: number, size: number, s: number): void {
    const o = this.out;
    for (let i = 0; i < T.kerbs.length; i += 6) {
      const [ax, ay, bx, by, ha, hb] = T.kerbs.subarray(i, i + 6), x0 = u0 + ax, y0 = v0 + size - ay, x1 = u0 + bx, y1 = v0 + size - by, dx = x1 - x0, dy = y1 - y0, L = Math.hypot(dx, dy); if (L < 0.01) continue; const ts = crossings(x0, y0, x1, y1, s);
      const nx = dy / L, nz = -dx / L; let pb = -1, pt = -1, last = -1; // toward the street
      for (const t of ts) {
        if (t - last < 1e-6) continue; last = t; const u = x0 + dx * t, v = y0 + dy * t, h = this.height(u, v, s), up = ha + (hb - ha) * t, mk = (y: number, tilt: number): number => { const j = this.put(u, v, y, L * t, y, KERB, 0, 0, 4, 2.55); const l = 1 / Math.hypot(1, tilt); o.nrm[j * 4] = Math.round(nx * l * 127); o.nrm[j * 4 + 1] = Math.round(tilt * l * 127); o.nrm[j * 4 + 2] = Math.round(nz * l * 127); return j; };
        const b = mk(h - 0.01, 0.05), tp = mk(h + up, 0.9); if (pb >= 0) { o.tri(pb, pt, b); o.tri(b, pt, tp); } pb = b; pt = tp;
      }
    }
  }
}
