// Turns the flat ground mesh into finished tiles with heights: cut along the height grid (mesher.ts), simplified with a bound on the error, coded for the browser (src/world/terrain/data.ts reads it).
// Runs through bake.mjs, which gives every thread some of the pieces.
//
// A piece of 128 x 128 m: u32 length of a JSON text, the text {"sections": {name: {at, n, w}}, "soil": [first column, first row, columns, rows], "hollow": [the same]}, then the sections, byte plane after byte plane.
//   tile   per tile: vertices, faces, triangles, given normals, vertex codes, given coordinates (s and t), curtains, vertices in curtains, edges in curtains of the three programs
//   face   mat, ang, seed, flag (vertex attribute aMat, src/world/terrain/shader.ts), kind (paving coordinates: 0 none, 1 s and t, 2 s, t is the height), nv, nt; sorted by program
//   op vx  triangles, walked from neighbour to neighbour: op 0-2 = share that edge of the triangle before and add one vertex, 3 = three new corners; a vertex code counts back from the next unused vertex, 0 is the next new one
//   x y    1/256 m from the tile's south-west corner, as difference to the parallelogram over the shared edge, or to the vertex before;  s t  paving coordinates, 1/256 m, in the same way inside a face
//   e      distance to the nearest soft edge in cm (255 = far);  dh = height above the measured ground there, mm;  nk = 1 where a normal is given (nx, ny, nz), else it follows from the slope of the ground
//   sk sn sv  curtains: depth in cm, number of vertices, vertices (differences) along edges behind which something could be missing: the border of the tile, houses
//   soil, hollow  the maps of soil.py round the piece
import { gzipSync } from 'node:zlib';
import { MeshoptSimplifier as MS } from 'meshoptimizer';
import type { GroundData, Soil } from './flat.ts';
import { UNDER, UPRIGHT, type FullMesh, type Mesher } from './mesher.ts';
import { under, type Floors } from './under.ts';

/** eps: how far the ground may lie from the exact one, in metres; tilt: change of the normal that counts as much; run: distortion of the paving that does; edge: of the distance to the edge; soil: of litter, wear and hollows. */
export const LEVELS = [{ size: 32, eps: 0.015, tilt: 0.16, run: 0.03, edge: 0.12, soil: 0.4, border: 30 }, { size: 64, eps: 0.035, tilt: 0.24, run: 0.06, edge: 0.25, soil: 0.5, border: 60 }].map((l) => { const o = JSON.parse(process.env.BAKE ?? '{}') as Record<string, number>; for (const [k, v] of Object.entries(o)) if (k.endsWith(l.size === 32 ? '0' : '1')) (l as Record<string, number>)[k.slice(0, -1)] = v; return l; });
export const PIECE = 128;
const PER = 13.0048;
/** Which program draws a material: 0 soft ground, 1 paving, 2 streets and sports surfaces. */
export const setOf = (k: number, c = k & 31): 0 | 1 | 2 => (c === 0 || c === 6 || c === 7 || (c > 10 && c < 14) ? 0 : c === 4 || c === 5 || c === 9 || c === 10 ? 2 : 1);
const zz = (v: number): number => ((v << 1) ^ (v >> 31)) >>> 0;

interface FaceOut { mat: number; ang: number; seed: number; flag: number; kind: number; tri: number[] }
export interface Tile { x: Int32Array; y: Int32Array; h: Float64Array; e: Uint8Array; nrm: Int8Array; s: Int32Array; t: Int32Array; faces: FaceOut[]; /** Places (x * 65536 + y) whose height has to be right to the millimetre: at the floors of models. */ fix: Set<number>; /** Corners of marks: the three corners of the triangle they lie on, and the shares of the second and the third. */ on: Map<number, [number, number, number, number, number]>; stats: { before: number; after: number; holes: number } }

/** The triangle (number + 1, 0 = none) over every point of a grid of SIDE x SIDE points in a tile; upright faces do not count. */
const SIDE = 640;
function cover(t: ArrayLike<number>, pos: Float32Array, flat: (i: number) => boolean, size: number): Int32Array {
  const g = new Int32Array(SIDE * SIDE), s = SIDE / size;
  for (let i = 0; i < t.length; i += 3) {
    if (!flat(t[i])) continue; const a = t[i] * 3, b = t[i + 1] * 3, c = t[i + 2] * 3, ax = pos[a] * s - 0.5, ay = pos[a + 2] * s - 0.5, bx = pos[b] * s - 0.5, by = pos[b + 2] * s - 0.5, cx = pos[c] * s - 0.5, cy = pos[c + 2] * s - 0.5, d = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay); if (Math.abs(d) < 1e-7) continue;
    const x0 = Math.max(0, Math.ceil(Math.min(ax, bx, cx) - 1e-3)), x1 = Math.min(SIDE - 1, Math.floor(Math.max(ax, bx, cx) + 1e-3)), y0 = Math.max(0, Math.ceil(Math.min(ay, by, cy) - 1e-3)), y1 = Math.min(SIDE - 1, Math.floor(Math.max(ay, by, cy) + 1e-3));
    for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) { const p = ((x - ax) * (cy - ay) - (cx - ax) * (y - ay)) / d, q = ((bx - ax) * (y - ay) - (x - ax) * (by - ay)) / d; if (p > -1e-3 && q > -1e-3 && p + q < 1.001) g[y * SIDE + x] = i / 3 + 1; }
  }
  return g;
}

/** One tile: welded, simplified. x east, y north in 1/256 m. */
export function make(mesher: Mesher, lod: 0 | 1, ix: number, iy: number): Tile | null {
  const L = LEVELS[lod], m = mesher.build(lod, ix, iy); if (!m) return null; const u0 = ix * L.size, v1 = 1440 - iy * L.size;
  // ---- one vertex per place, face and side; upright faces also by their direction
  const nv = m.pos.length / 3, map = new Int32Array(nv), at = new Map<string, number>(), from: number[] = [], X: number[] = [], Y: number[] = [], H: number[] = [];
  for (let i = 0; i < nv; i++) {
    const x = Math.round((m.pos[i * 3] - u0) * 256), y = Math.round((v1 - m.pos[i * 3 + 2]) * 256), h = Math.round(m.pos[i * 3 + 1] * 1000), up = m.face[i] >= UPRIGHT, k = `${m.face[i]},${x},${y},${h}${up ? `,${m.nrm[i * 4 + 1] >> 4},${Math.round(m.uv[i * 2] * 64)}` : ''}`; let j = at.get(k);
    if (j === undefined) { j = from.length; at.set(k, j); from.push(i); X.push(x); Y.push(y); H.push(m.pos[i * 3 + 1]); } map[i] = j;
  }
  const n = from.length, idx: number[] = [], P = (i: number): number => (X[i] * 65536 + Y[i]) * 65536 + (Math.round(H[i] * 1000) & 65535); // all of the height: with its last six bits only, kerbs of exactly 12.8 cm were taken for folded triangles and left holes
  for (let t = 0; t < m.idx.length; t += 3) { const a = map[m.idx[t]], b = map[m.idx[t + 1]], c = map[m.idx[t + 2]]; if (P(a) !== P(b) && P(b) !== P(c) && P(c) !== P(a)) idx.push(a, b, c); }
  const pos = new Float32Array(n * 3), att = new Float32Array(n * 8), base = Math.round(H.reduce((a, b) => a + b, 0) / Math.max(n, 1));
  for (let j = 0; j < n; j++) {
    const i = from[j], up = m.face[i] >= UPRIGHT; pos[j * 3] = X[j] / 256; pos[j * 3 + 1] = Math.round((H[j] - base) * 1000) / 1000; pos[j * 3 + 2] = Y[j] / 256;
    if (m.mat[i * 4 + 3] & UNDER && !up) { att.set([m.nrm[i * 4] / 508, m.nrm[i * 4 + 2] / 508, 0, 0, 0, 0, 0, 0], j * 8); continue; } // ground inside a building: plain and in the shade, its shape alone counts
    att.set([m.nrm[i * 4] / 127, m.nrm[i * 4 + 2] / 127, Math.min(m.mix[i * 4] / 100, 1.2), m.mix[i * 4 + 1] / 255, m.mix[i * 4 + 2] / 255, m.mix[i * 4 + 3] / 255, up ? 0 : m.uv[i * 2], up ? 0 : m.uv[i * 2 + 1]], j * 8);
  }
  const { eps } = L, before = idx.length / 3, soft = eps / L.soil, simpler = (lock: Uint8Array | null): ArrayLike<number> => MS.simplifyWithAttributes(new Uint32Array(idx), pos, 3, att, 8, [eps / L.tilt, eps / L.tilt, eps / L.edge, soft, soft, soft, eps / L.run, eps / L.run], lock, 0, eps, ['ErrorAbsolute', 'Prune'])[0]; let out: ArrayLike<number> = idx, holes = 0;
  if (idx.length > 3) { // now and then the simplifier eats the corner beside a step or a narrow strip, up to 0.7 m2, and one would look through the ground: the triangles that were there are held, and it is done again
    out = simpler(null); const lock = new Uint8Array(n), flat = (i: number): boolean => m.face[from[i]] < UPRIGHT, full = cover(idx, pos, flat, L.size);
    for (let turn = 0; turn < 8; turn++) {
      const now = cover(out, pos, flat, L.size); let k = 0; for (let y = 0; y + 1 < SIDE; y++) for (let x = 0; x + 1 < SIDE; x++) { const a = y * SIDE + x, b = a + SIDE; if (now[a] || now[a + 1] || now[b] || now[b + 1] || !full[a] || !full[a + 1] || !full[b] || !full[b + 1]) continue; k++; for (const q of [a, a + 1, b, b + 1]) for (let c = 0; c < 3; c++) lock[idx[(full[q] - 1) * 3 + c]] = 1; }
      if (!k) break; if (!turn) holes = k * (L.size / SIDE) ** 2; out = simpler(lock);
    }
  }
  // ---- by face, in the order of the programs
  const faces = new Map<number, FaceOut>(); for (let t = 0; t < out.length; t += 3) {
    const i = from[out[t]], f = m.face[i], c = m.mat; let q = faces.get(f); if (!q) { const flag = c[i * 4 + 3]; q = { mat: c[i * 4], ang: f ? c[i * 4 + 1] : 0, seed: f ? c[i * 4 + 2] : 0, flag, kind: flag & 4 ? 2 : flag & 8 ? 1 : 0, tri: [] }; faces.set(f, q); } q.tri.push(out[t], out[t + 1], out[t + 2]);
  }
  const list = [...faces.values()].sort((a, b) => setOf(a.mat) - setOf(b.mat) || a.mat - b.mat || a.ang - b.ang), e = new Uint8Array(n), nrm = new Int8Array(n * 3), s = new Int32Array(n), t = new Int32Array(n);
  for (let j = 0; j < n; j++) { const i = from[j]; e[j] = m.mix[i * 4]; for (let k = 0; k < 3; k++) nrm[j * 3 + k] = m.nrm[i * 4 + k]; s[j] = Math.round(m.uv[i * 2] * 256); t[j] = Math.round(m.uv[i * 2 + 1] * 256); }
  // the coordinates of a face start near 0; the patterns repeat after PER
  for (const f of list) if (f.kind) { const own = new Set(f.tri); let lo = 1e9; for (const j of own) lo = Math.min(lo, s[j]); lo = Math.round(Math.floor(lo / 256 / PER) * PER * 256); for (const j of own) s[j] -= lo; }
  return { x: Int32Array.from(X), y: Int32Array.from(Y), h: Float64Array.from(H), e, nrm, s, t, faces: list, fix: new Set(), on: new Map(), stats: { before, after: out.length / 3, holes } };
}

/** Triangles in an order in which most share an edge with the one before: [op, corners] (the shared edge comes first). */
function walk(tri: number[]): [number, number, number, number][] {
  const n = tri.length / 3, E = new Map<number, number>(), K = 2 ** 24; for (let t = 0; t < n; t++) for (let k = 0; k < 3; k++) E.set(tri[t * 3 + k] * K + tri[t * 3 + ((k + 1) % 3)], t);
  const seen = new Uint8Array(n), out: [number, number, number, number][] = [], free = (a: number, b: number, c: number): number => { let q = 0; for (const [u, v] of [[b, a], [c, b], [a, c]]) { const j = E.get(u * K + v); if (j !== undefined && !seen[j]) q++; } return q; }; let last: number[] | null = null, left = 0;
  for (;;) {
    let best = 9, pick: [number, number, number, number, number] | null = null;
    if (last) for (let k = 0; k < 3; k++) { const a: number = last[k], b: number = last[(k + 1) % 3], j = E.get(b * K + a); if (j === undefined || seen[j]) continue; const q = [0, 1, 2].find((i) => tri[j * 3 + i] === b && tri[j * 3 + ((i + 1) % 3)] === a)!, c = tri[j * 3 + ((q + 2) % 3)], f = free(b, a, c); if (f < best) { best = f; pick = [k, j, b, a, c]; } }
    if (!pick) { while (left < n && seen[left]) left++; if (left === n) break; pick = [3, left, tri[left * 3], tri[left * 3 + 1], tri[left * 3 + 2]]; }
    const [k, j, a, b, c] = pick; seen[j] = 1; out.push([k, a, b, c]); last = [a, b, c];
  }
  return out;
}

/** Marks on the streets, and on the lawn and the running track of the stadium (markings.py): strips and filled shapes, laid on the triangles of a finished tile, so that they always lie in the plane of what is drawn. */
export interface Mark { k: number; a: number; w?: number; p?: [number, number][]; f?: [number, number][]; /** 1: on the lawn and on the running track instead of the streets. */ s?: number }
interface Shape { mat: number; ang: number; flag: number; field: boolean; /** Corners: metres east and south of the corner of the map, distance to the middle of the line. */ q: number[][]; box: [number, number, number, number] }
const HALF = [0, 0.025, 0.05, 0.075, 0.1, 0.15, 0.225, 0.3];
export class Marks {
  private readonly at: Map<string, Shape[]>[] = [new Map(), new Map()];
  constructor(marks: Mark[], x0: number, y1: number) {
    for (const lod of [0, 1]) { // seen from afar a line fades out over a wider strip
      const size = LEVELS[lod].size, wide = lod ? 0.2 : 0.03; const put = (m: Mark, q: number[][], flag: number): void => { const u = q.map((c) => c[0]), v = q.map((c) => c[1]), box: Shape['box'] = [Math.min(...u), Math.min(...v), Math.max(...u), Math.max(...v)], s: Shape = { mat: 32 * m.k + (m.k === 4 ? 3 : 0), ang: m.a, flag, field: m.s === 1, q, box }; for (let i = Math.floor(box[0] / size); i * size < box[2]; i++) for (let j = Math.floor((1440 - box[3]) / size); j * size < 1440 - box[1]; j++) { const k = `${i},${j}`, l = this.at[lod].get(k); if (l) l.push(s); else this.at[lod].set(k, [s]); } };
      for (const m of marks) {
        if (lod && m.k === 7 && m.a > 199) continue; if (m.f) { put(m, m.f.map(([x, y]) => [x - x0, y1 - y, 0]), 0); continue; } const p = m.p!.map(([x, y]) => [x - x0, y1 - y]), w = m.w ?? 0, h = HALF[w] + wide, n = p.length, side: number[][] = [];
        for (let i = 0; i < n; i++) { const a = p[Math.max(i - 1, 0)], b = p[i], c = p[Math.min(i + 1, n - 1)], la = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, lc = Math.hypot(c[0] - b[0], c[1] - b[1]) || 1, d1 = [(b[0] - a[0]) / la, (b[1] - a[1]) / la], d2 = [(c[0] - b[0]) / lc, (c[1] - b[1]) / lc]; let x = d1[0] + d2[0], y = d1[1] + d2[1]; const l = Math.hypot(x, y) || 1; x /= l; y /= l; const e = i ? d1 : d2, k = h / Math.max(Math.abs(x * e[0] + y * e[1]), 0.6); side.push([-y * k, x * k]); }
        for (let i = 0; i + 1 < n; i++) { const a = p[i], b = p[i + 1], s = side[i], t = side[i + 1]; put(m, [[a[0] + s[0], a[1] + s[1], h], [a[0] - s[0], a[1] - s[1], -h], [b[0] - t[0], b[1] - t[1], -h], [b[0] + t[0], b[1] + t[1], h]], (w + (lod ? 8 : 0)) << 4); }
      }
    }
  }
  /** Adds what lies on the streets of a tile to it. */
  lay(T: Tile, lod: 0 | 1, ix: number, iy: number, normal: (u: number, v: number) => [number, number, number]): void {
    const shapes = this.at[lod].get(`${ix},${iy}`); if (!shapes) return; const size = LEVELS[lod].size, u0 = ix * size, v1 = 1440 - iy * size, X: number[] = [], Y: number[] = [], H: number[] = [], E: number[] = [], Q: number[] = [], N: number[] = [], faces = new Map<string, FaceOut>(), base = T.x.length;
    for (const f of [...T.faces]) {
      const street = f.mat === 4 || f.mat === 5, lawn = f.mat === 0, field = lawn || f.mat === 9; if (!(street || field || f.mat === 15 || f.mat === 1 || f.mat === 2 || f.mat === 3) || f.flag & (UNDER | 4)) continue;
      for (let t = 0; t < f.tri.length; t += 3) {
        const [a, b, c] = [f.tri[t], f.tri[t + 1], f.tri[t + 2]], ax = u0 + T.x[a] / 256, ay = v1 - T.y[a] / 256, bx = u0 + T.x[b] / 256, by = v1 - T.y[b] / 256, cx = u0 + T.x[c] / 256, cy = v1 - T.y[c] / 256, det = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax); if (Math.abs(det) < 1e-6) continue; const s = Math.sign(det), lo = [Math.min(ax, bx, cx), Math.min(ay, by, cy)], hi = [Math.max(ax, bx, cx), Math.max(ay, by, cy)];
        for (const m of shapes) {
          if (m.field !== field || m.box[0] >= hi[0] || m.box[2] <= lo[0] || m.box[1] >= hi[1] || m.box[3] <= lo[1]) continue; let p = m.q;
          for (const [px, py, qx, qy] of [[ax, ay, bx, by], [bx, by, cx, cy], [cx, cy, ax, ay]]) { const o: number[][] = [], d = p.map((z) => s * ((qx - px) * (z[1] - py) - (qy - py) * (z[0] - px))); for (let i = 0; i < p.length; i++) { const j = (i + 1) % p.length; if (d[i] >= 0) o.push(p[i]); if (d[i] >= 0 !== d[j] >= 0) { const w = d[i] / (d[i] - d[j]); o.push(p[i].map((z, k) => z + (p[j][k] - z) * w)); } } p = o; if (p.length < 3) break; }
          if (p.length < 3) continue; let area = 0; for (let i = 1; i + 1 < p.length; i++) area += (p[i][0] - p[0][0]) * (p[i + 1][1] - p[0][1]) - (p[i][1] - p[0][1]) * (p[i + 1][0] - p[0][0]); if (Math.abs(area) < 1e-3) continue; if (area > 0 !== det > 0) p = [...p].reverse();
          const code = m.mat & 31 ? m.mat : m.mat + (street || field ? f.mat : 4), ang = lawn ? f.ang : m.ang, seed = lawn ? f.seed : 0, key = `${code},${ang},${m.flag},${seed}`; let q = faces.get(key); if (!q) { q = { mat: code, ang, seed, flag: m.flag, kind: 1, tri: [] }; faces.set(key, q); } const first = base + X.length; let n = 0, was = '';
          for (const [u, v, w] of p) { const kb = ((u - ax) * (cy - ay) - (v - ay) * (cx - ax)) / det, kc = ((bx - ax) * (v - ay) - (by - ay) * (u - ax)) / det, x = Math.min(Math.max(Math.round((u - u0) * 256), 0), size * 256), y = Math.min(Math.max(Math.round((v1 - v) * 256), 0), size * 256); if (`${x},${y}` === was) continue; was = `${x},${y}`; T.on.set(base + X.length, [a, b, c, kb, kc]); X.push(x); Y.push(y); H.push(T.h[a] + (T.h[b] - T.h[a]) * kb + (T.h[c] - T.h[a]) * kc + 0.002); E.push(Math.min(255, Math.max(0, Math.round(T.e[a] + (T.e[b] - T.e[a]) * kb + (T.e[c] - T.e[a]) * kc)))); Q.push(Math.round(w * 256)); N.push(...normal(u, v).map((z) => Math.round(z * 127))); n++; }
          for (let i = 1; i + 1 < n; i++) q.tri.push(first, first + i, first + i + 1);
        }
      }
    }
    if (!X.length) return; const join = <A extends Int32Array | Float64Array | Uint8Array | Int8Array>(a: A, b: number[]): A => { const r = new (a.constructor as new (n: number) => A)(a.length + b.length); r.set(a); r.set(b, a.length); return r; };
    T.x = join(T.x, X); T.y = join(T.y, Y); T.h = join(T.h, H); T.e = join(T.e, E); T.nrm = join(T.nrm, N); T.s = join(T.s, X.map(() => 0)); T.t = join(T.t, Q); T.faces.push(...[...faces.values()].filter((q) => q.tri.length).sort((a, b) => a.mat - b.mat || a.flag - b.flag));
  }
}

/** Streets (lanes.py), the most important first: which way they run, so that wheels leave tracks along the lanes. */
export interface Street { /** Centre line, campus metres. */ p: [number, number][]; w: number; /** Lanes. */ n: number; /** How much traffic keeps to them, 0 ... 255. */ k: number; r: number }
export class Streets {
  private readonly cell = new Map<number, number[]>(); private readonly line: { q: Street; u: number[]; v: number[]; at: number[] }[];
  constructor(streets: Street[], x0: number, y1: number) {
    this.line = streets.map((q, i) => { const u = q.p.map((c) => c[0] - x0), v = q.p.map((c) => y1 - c[1]), at = [0], own = new Set<number>(); for (let k = 1; k < u.length; k++) { at.push(at[k - 1] + Math.hypot(u[k] - u[k - 1], v[k] - v[k - 1])); const r = q.w / 2 + 0.6; for (let a = Math.floor((Math.min(u[k - 1], u[k]) - r) / 16); a * 16 <= Math.max(u[k - 1], u[k]) + r; a++) for (let b = Math.floor((Math.min(v[k - 1], v[k]) - r) / 16); b * 16 <= Math.max(v[k - 1], v[k]) + r; b++) own.add(a * 4096 + b); } for (const c of own) { const l = this.cell.get(c); if (l) l.push(i); else this.cell.set(c, [i]); } return { q, u, v, at }; });
  }
  /** Metres along and to the right of a street, straight on beyond its ends, and the distance to it. */
  private place(i: number, x: number, y: number): [number, number, number] {
    const { u, v, at } = this.line[i], n = u.length; let best = 1e9, s = 0, t = 0;
    for (let k = 1; k < n; k++) { const dx = u[k] - u[k - 1], dy = v[k] - v[k - 1], l = Math.hypot(dx, dy); if (l < 1e-6) continue; const f = ((x - u[k - 1]) * dx + (y - v[k - 1]) * dy) / (l * l), g = Math.max(0, Math.min(1, f)), d = Math.hypot(x - u[k - 1] - g * dx, y - v[k - 1] - g * dy); if (d < best - 1e-9) { const far = (f < 0 && k === 1) || (f > 1 && k === n - 1), side = ((x - u[k - 1]) * -dy + (y - v[k - 1]) * dx) / l; best = d; s = at[k - 1] + (far ? f : g) * l; t = far ? side : Math.sign(side) * d; } }
    return [s, t, best];
  }
  /** Splits the asphalt of a tile by streets: s along, t = 64 * lanes + metres to the right of the middle. What belongs to no street stays as it is. */
  guide(T: Tile, size: number, ix: number, iy: number): void {
    const u0 = ix * size, v1 = 1440 - iy * size, from: number[] = [], S: number[] = [], Q: number[] = [], base = T.x.length, faces: FaceOut[] = [];
    for (const f of T.faces) {
      if ((f.mat !== 4 && f.mat !== 5) || f.flag & (UNDER | 4)) { faces.push(f); continue; } const rest: number[] = [], by = new Map<number, { face: FaceOut; own: Map<number, number> }>();
      for (let t = 0; t < f.tri.length; t += 3) {
        const c = [f.tri[t], f.tri[t + 1], f.tri[t + 2]], x = u0 + (T.x[c[0]] + T.x[c[1]] + T.x[c[2]]) / 768, y = v1 - (T.y[c[0]] + T.y[c[1]] + T.y[c[2]]) / 768; let pick = -1, rank = -1, near = 1e9;
        for (const i of this.cell.get(Math.floor(x / 16) * 4096 + Math.floor(y / 16)) ?? []) { const { q } = this.line[i]; if (q.r < rank) continue; const d = this.place(i, x, y)[2]; if (d > q.w / 2 + 0.3 || (q.r === rank && d >= near)) continue; pick = i; rank = q.r; near = d; }
        if (pick < 0) { rest.push(...c); continue; } const { q } = this.line[pick]; let g = by.get(pick); if (!g) { g = { face: { mat: f.mat, ang: q.k, seed: Math.round(Math.min(Math.max(q.w / q.n, 2.6), 4.6) * 50), flag: f.flag | 8, kind: 1, tri: [] }, own: new Map() }; by.set(pick, g); }
        for (const j of c) { let k = g.own.get(j); if (k === undefined) { const [a, b] = this.place(pick, u0 + T.x[j] / 256, v1 - T.y[j] / 256); k = base + from.length; g.own.set(j, k); from.push(j); S.push(Math.round((a + 40) * 256)); Q.push(Math.round((b + 64 * q.n) * 256)); } g.face.tri.push(k); }
      }
      if (rest.length) faces.push({ ...f, tri: rest }); faces.push(...[...by.values()].map((g) => g.face));
    }
    if (!from.length) return; const more = <A extends Int32Array | Float64Array | Uint8Array | Int8Array>(a: A, b: number[]): A => { const r = new (a.constructor as new (n: number) => A)(a.length + b.length); r.set(a); r.set(b, a.length); return r; };
    T.x = more(T.x, from.map((j) => T.x[j])); T.y = more(T.y, from.map((j) => T.y[j])); T.h = more(T.h, from.map((j) => T.h[j])); T.e = more(T.e, from.map((j) => T.e[j])); T.nrm = more(T.nrm, from.flatMap((j) => [T.nrm[j * 3], T.nrm[j * 3 + 1], T.nrm[j * 3 + 2]])); T.s = more(T.s, S); T.t = more(T.t, Q); T.faces = faces;
  }
}

/** Earth of a planter inside a ring of a model: outline in metres from the corner of the map (east, south), height. */
export interface Level { p: [number, number][]; z: number; box: [number, number, number, number] }
/** Planters lie level; and the ground is kept 3 cm under the floors that models lay on it, or it would come through them. */
function sink(T: Tile, c: Context, u0: number, v1: number): void {
  const up = new Set<number>(); for (const f of T.faces) if (f.mat > 31 || f.mat === 14 && f.flag & 4) for (const v of f.tri) up.add(v);
  for (let v = 0; v < T.x.length; v++) {
    if (up.has(v)) continue; const x = u0 + T.x[v] / 256, y = v1 - T.y[v] / 256, z = c.over?.at(x, y) ?? NaN; if (T.h[v] > z - 0.03 && T.h[v] < z + 0.14) T.h[v] = z - 0.03; // not what lies above the wall beside the floor
    for (const q of c.levels ?? []) if (x > q.box[0] && x < q.box[2] && y > q.box[1] && y < q.box[3] && inside(q.p, x, y)) { T.h[v] = q.z; T.nrm[v * 3] = T.nrm[v * 3 + 2] = 0; T.nrm[v * 3 + 1] = 127; }
  }
}
function inside(p: [number, number][], x: number, y: number): boolean { let r = false; for (let i = 0, j = p.length - 1; i < p.length; j = i++) if (p[i][1] > y !== p[j][1] > y && x < ((p[j][0] - p[i][0]) * (y - p[i][1])) / (p[j][1] - p[i][1]) + p[i][0]) r = !r; return r; }

export interface Context { over?: Rims; /** The floors themselves: `over` and `rims` say where they count. */ floors?: Floors; levels?: Level[]; rims?: Rims; marks?: Marks; streets?: Streets; mesher: Mesher; ground: GroundData; soil: Soil; side: number; /** Height and slope of the ground (grid and cut cells). */ height: (u: number, v: number) => number; /** The height in the browser: its grid is a small copy, up to 1 cm off on paving, 2 cm on lawn and 4 cm in woods and private gardens (heights_small.py). */ shown?: (u: number, v: number) => number; normal: (u: number, v: number) => [number, number, number] }
export interface Stats { before: number; after: number; /** Holes of the simplified mesh that were mended, m2. */ holes: number; verts: number; under: number; /** Curtain vertices. */ hem: number; /** Vertices of marks. */ marks: number; /** Ground taken down that hid a part of a floor, m2, and the edges divided for it. */ hidden: number; cuts: number }

/** The tiles of a piece, ready to be written. */
export function piece(c: Context, lod: 0 | 1, px: number, py: number): { data: Buffer; stats: Stats } {
  const L = LEVELS[lod], m = PIECE / L.size, S: Record<string, number[]> = {}, names = ['tile', 'mat', 'ang', 'seed', 'flag', 'kind', 'nv', 'nt', 'op', 'vx', 'x', 'y', 's', 't', 'e', 'dh', 'nk', 'nx', 'ny', 'nz', 'sk', 'sn', 'sv', 'soil', 'hollow']; for (const k of names) S[k] = [];
  const side = Math.ceil(1440 / L.size), S1 = L.size * 256, near = new Map<number, Plan>(), stats: Stats = { before: 0, after: 0, holes: 0, verts: 0, under: 0, hem: 0, marks: 0, hidden: 0, cuts: 0 };
  for (let j = 0; j < m; j++) for (let i = 0; i < m; i++) {
    const ix = px * m + i, iy = py * m + j, T = ix < side && iy < side ? make(c.mesher, lod, ix, iy) : null; if (!T) { S.tile.push(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0); continue; } stats.before += T.stats.before; stats.after += T.stats.after; stats.holes += T.stats.holes; sink(T, c, ix * L.size, 1440 - iy * L.size); if (c.floors) { const q = under(T, c.floors, c.height, ix * L.size, 1440 - iy * L.size, L.size); stats.hidden += q.hidden; stats.cuts += q.cuts; } c.streets?.guide(T, L.size, ix, iy); const plain = T.x.length; c.marks?.lay(T, lod, ix, iy, c.normal); stats.marks += T.x.length - plain;
    const u0 = ix * L.size, v1 = 1440 - iy * L.size, U = (a: number): number => u0 + T.x[a] / 256, V = (a: number): number => v1 - T.y[a] / 256, edge = (p: number, q: number): boolean => p === q && (p === 0 || p === 1440);
    let own: Plan | null = null; // the tile itself as it is drawn, its neighbours as they lie flat
    const laid = (x: number, y: number): boolean => {
      const a = Math.floor(x / S1), b = Math.floor(y / S1); if (!a && !b) return (own ??= new Plan(T.x, T.y, T.faces.flatMap((f) => (f.mat < 32 ? f.tri : [])), L.size)).at(x, y); const p = ix + a, q = iy + b, k = q * side + p; if (p < 0 || q < 0 || p >= side || q >= side) return false; let n = near.get(k);
      if (!n) { const F = c.ground.tile(lod, p, q); near.set(k, (n = new Plan(F.x.map((v) => v * 256), F.y.map((v) => v * 256), F.tri, L.size))); } return n.at(x - a * S1, y - b * S1);
    };
    const beyond: Beyond = { laid, ground: (x, y) => c.height(u0 + x / 256, v1 - y / 256), floor: (x, y) => c.rims?.at(u0 + x / 256, v1 - y / 256) ?? NaN, exact: (x, y, lo, hi) => c.floors?.at(u0 + x / 256, v1 - y / 256, lo, hi) ?? NaN, core: (a, b) => edge(U(a), U(b)) || edge(V(a), V(b)) }, open = openEdges(T), shut = risers(T, open, beyond);
    const order = new Int32Array(T.x.length).fill(-1), seq: number[] = [], pred: number[] = [], codes = S.vx.length, given0 = S.nx.length, uv0 = S.s.length; let nt = 0;
    for (const f of T.faces) {
      const first = seq.length; let k = 0, last = [0, 0, 0]; if (f.mat < 32 && f.flag & UNDER) stats.under += f.tri.length / 3;
      for (const [op, a, b, d] of walk(f.tri)) {
        S.op.push(op); k++; const o = last[(op + 2) % 3]; const code = (v: number, across: boolean): void => {
          if (order[v] >= 0) { S.vx.push(seq.length - order[v]); return; } S.vx.push(0); order[v] = seq.length; const q = seq.length ? seq[seq.length - 1] : -1, r = seq.length > first ? q : -1, g = (l: Int32Array, w: number): number => (across ? l[a] + l[b] - l[o] : w < 0 ? 0 : l[w]);
          pred.push(g(T.x, q), g(T.y, q)); seq.push(v); if (f.kind) S.s.push(zz(T.s[v] - g(T.s, r))); if (f.kind === 1) S.t.push(zz(T.t[v] - g(T.t, r))); else if (f.kind) S.t.push(0);
        };
        if (op === 3) { code(a, false); code(b, false); code(d, false); } else code(d, true); last = [a, b, d];
      }
      nt += k; S.mat.push(f.mat); S.ang.push(f.ang); S.seed.push(f.seed); S.flag.push(f.mat < 32 ? f.flag & 127 : f.flag); S.kind.push(f.kind); S.nv.push(seq.length - first); S.nt.push(k);
    }
    // the faces of kerbs reach 6 cm under the gutter: its edge and theirs are simplified each for itself and may differ by 2 or 3 cm. Where a face runs out to nothing its end stays up, or a wedge opens
    const foot = new Set<number>(), head = new Map<number, number>(), at = (v: number): number => T.x[v] * 65536 + T.y[v], kerb = T.faces.filter((f) => f.mat === 14 && f.flag & 4 && f.tri.some((v) => T.nrm[v * 3 + 1] > 40));
    for (const f of kerb) for (const v of f.tri) if (T.nrm[v * 3 + 1] > 40) head.set(at(v), Math.max(head.get(at(v)) ?? -1e9, T.h[v]));
    for (const f of kerb) for (const v of f.tri) if (T.nrm[v * 3 + 1] < 40 && (head.get(at(v)) ?? -1e9) > T.h[v] + 0.004) foot.add(v);
    // In the browser every corner is off by as much as its grid is just there, except at models, which do not go along with it. A mark lies on the triangle that is really drawn: with
    // the fault of its own place it would be up to 14 mm under the street, and lines and bars of crossings would have gaps for whoever stands before them.
    const sharp = (v: number): boolean => !!c.shown && T.fix.has(at(v)), real = (v: number): number => T.h[v] + (sharp(v) ? 0 : c.shown!(U(v), V(v)) - c.height(U(v), V(v)));
    seq.forEach((v, k) => {
      const u = u0 + T.x[v] / 256, w = v1 - T.y[v] / 256, on = c.shown && T.on.get(v), z = on || sharp(v) ? c.shown!(u, w) : c.height(u, w); let h = T.h[v]; if (on) { const p = real(on[0]); h = p + (real(on[1]) - p) * on[3] + (real(on[2]) - p) * on[4] + 0.002; }
      S.x.push(zz(T.x[v] - pred[k * 2])); S.y.push(zz(T.y[v] - pred[k * 2 + 1])); S.e.push(T.e[v]); S.dh.push(zz(Math.round((h - z - (foot.has(v) ? 0.06 : 0)) * 1000)));
      const [nx, ny, nz] = c.normal(u, w), a = T.nrm[v * 3], b = T.nrm[v * 3 + 1], d = T.nrm[v * 3 + 2], own = nx * a + ny * b + nz * d < 127 * 0.9994; S.nk.push(own ? 1 : 0); if (own) { S.nx.push(a & 255); S.ny.push(b & 255); S.nz.push(d & 255); }
    });
    const st = curtains(T, open, shut, order, L.border, L.size * 256, beyond), edges = [0, 0, 0]; let hem = 0; for (const q of st) { S.sk.push(q.deep); S.sn.push(q.v.length); hem += q.v.length; edges[q.set] += q.v.length - 1; let p = 0; for (const v of q.v) { S.sv.push(zz(v - p)); p = v; } }
    stats.verts += seq.length; stats.hem += hem; S.tile.push(seq.length, T.faces.length, nt, S.nx.length - given0, S.vx.length - codes, S.s.length - uv0, st.length, hem, ...edges);
  }
  const soil = window(c.soil.data, 0, c.soil.cols, 4, px, py, 2, S.soil), hollow = window(c.soil.data, c.soil.cols * c.soil.rows * 4, c.side, 1, px, py, 1, S.hollow);
  return { data: gzipSync(pack(S, { soil, hollow }), { level: 9 }), stats };
}

/** Floors of buildings along their outlines (rims.py), one height per square of 25 cm. */
export class Rims {
  private readonly z = new Map<number, number>();
  constructor(b: ArrayBuffer) { const n = new DataView(b).getUint32(0, true), k = new Uint32Array(b, 4, n), z = new Float32Array(b, 4 + 4 * n, n); for (let i = 0; i < n; i++) this.z.set(k[i], z[i]); }
  /** The floor at u east and v south of the corner of the map; NaN where there is none. */
  at(u: number, v: number): number { return this.z.get(Math.floor(v * 4) * 5760 + Math.floor(u * 4)) ?? NaN; }
}
/** Triangles seen from above: does one of them lie over a point? Corners and points in 1/256 m from the corner of a square of `size` metres. */
class Plan {
  private readonly cell: number[][];
  constructor(private readonly x: ArrayLike<number>, private readonly y: ArrayLike<number>, private readonly tri: ArrayLike<number>, private readonly size: number) {
    const cell = (this.cell = Array.from({ length: size * size }, () => [] as number[])), g = (v: number): number => Math.min(Math.max(Math.floor(v / 256), 0), size - 1);
    for (let t = 0; t < tri.length; t += 3) { const a = tri[t], b = tri[t + 1], c = tri[t + 2]; if (Math.abs((x[b] - x[a]) * (y[c] - y[a]) - (x[c] - x[a]) * (y[b] - y[a])) < 1) continue; for (let r = g(Math.min(y[a], y[b], y[c])); r <= g(Math.max(y[a], y[b], y[c])); r++) for (let i = g(Math.min(x[a], x[b], x[c])); i <= g(Math.max(x[a], x[b], x[c])); i++) cell[r * size + i].push(t); }
  }
  at(u: number, v: number): boolean {
    const { x, y, tri, size } = this, g = (q: number): number => Math.min(Math.floor(q / 256), size - 1); /* a point a hair before the border may be rounded onto it */ for (const t of this.cell[g(v) * size + g(u)]) { const side = (i: number): number => { const a = tri[t + i], b = tri[t + ((i + 1) % 3)]; return (x[b] - x[a]) * (v - y[a]) - (y[b] - y[a]) * (u - x[a]); }, a = side(0), b = side(1), c = side(2); if ((a >= 0 && b >= 0 && c >= 0) || (a <= 0 && b <= 0 && c <= 0)) return true; } return false;
  }
}
/** What lies beyond an edge: whether ground is drawn there, the ground the browser stands on, the floor of a building (NaN: none), roughly and as it is drawn between two heights, whether the edge is the border of the core. All in the units of the tile. */
interface Beyond { laid: (x: number, y: number) => boolean; ground: (x: number, y: number) => number; floor: (x: number, y: number) => number; exact: (x: number, y: number, lo: number, hi: number) => number; core: (a: number, b: number) => boolean }

/** Edges that only one triangle has: corners a and b (what is missing lies on the right of a -> b) and the program that draws them. */
function openEdges(T: Tile): [number, number, number][] {
  const key = (i: number): string => `${T.x[i]},${T.y[i]},${Math.round(T.h[i] * 1000)}`, E = new Map<string, [number, number, number] | null>(); // place a, place b
  for (const f of T.faces) { if (f.mat > 31) continue; for (let t = 0; t < f.tri.length; t += 3) for (let k = 0; k < 3; k++) { const a = f.tri[t + k], b = f.tri[t + ((k + 1) % 3)], ka = key(a), kb = key(b), back = `${kb}|${ka}`; if (E.get(back)) E.set(back, null); else E.set(`${ka}|${kb}`, [a, b, setOf(f.mat)]); } }
  return [...E.values()].filter((q) => q !== null);
}
/** The floor of a building that lies higher than the ground before it has no face of its own below its edge: a riser from the ground up to it, leaning a hand's breadth under the floor.
 * Soil that ends above a floor gets a face of concrete down to it, so that no brown edge stands on the paving. Returns the edges that need no curtain any more.
 * The squares of 25 cm say where a floor counts; how high the riser may stand the floor itself says, every hand's breadth, or a light line would come out of every gravel strip that slopes. */
function risers(T: Tile, open: [number, number, number][], w: Beyond): Set<number> {
  const shut = new Set<number>();
  const X: number[] = [], Y: number[] = [], H: number[] = [], N: number[] = [], S: number[] = [], tri: number[] = [], base = T.x.length, D = 31, ends = new Map<string, [number, number]>(), heads = new Map<string, [number, number]>();
  const put = (x: number, y: number, h: number, nx: number, ny: number, s: number): number => { X.push(Math.round(x)); Y.push(Math.round(y)); T.fix.add(X[X.length - 1] * 65536 + Y[Y.length - 1]); H.push(h); N.push(Math.round(nx * 122), 32, Math.round(-ny * 122)); S.push(Math.round(s * 256)); return base + X.length - 1; };
  /** The stretches of an edge behind which the ground ends, 0 ... 1 from a to b: a look every 3 cm, at eight places in the 12 cm that a riser is deep, and 3 cm more on either side, for one too many is better than a slit. Many an edge only looks open: at the border of the tile, and where a corner of a floor
   * touches a line of the height grid and one side of that line has a vertex more than the other. The ground goes on behind them, and a riser would lie on it like a lost plank. */
  const bare = (a: number, b: number, l: number): [number, number][] => {
    const dx = T.x[b] - T.x[a], dy = T.y[b] - T.y[a], m = Math.ceil(l / 8), out: [number, number][] = [], laid = (t: number): boolean => [3, 6, 9, 12, 16, 20, 24, 28].every((d) => w.laid(T.x[a] + dx * t + (dy / l) * d, T.y[a] + dy * t - (dx / l) * d)); let from = -1;
    for (let k = 0; k <= m; k++) { const end = k < m && !laid((k + 0.5) / m); if (end && from < 0) from = k; else if (!end && from >= 0) { const s = Math.max(from - 1, 0) / m, e = Math.min(k + 1, m) / m, q = out[out.length - 1]; if (q && q[1] >= s) q[1] = e; else out.push([s, e]); from = -1; } } return out;
  };
  /** A riser from t0 to t1 of an edge, with as few places as will do: x, y, foot, head and how far the head is under the floor. The head stays 3 to 28 mm under the floor that is drawn there, the foot under the edge of the ground and under the floor. */
  const rise = (a: number, b: number, l: number, t0: number, t1: number, rough: (t: number) => number): { deep: number; q: number[][] } => {
    const dx = T.x[b] - T.x[a], dy = T.y[b] - T.y[a], ox = dy / l, oy = -dx / l, m = Math.max(1, Math.ceil(((t1 - t0) * l) / 32)), low = (t: number): number => T.h[a] + (T.h[b] - T.h[a]) * t;
    const see = (t: number, d: number): number => { const s = Math.min(Math.max(t, 6 / l), 1 - 6 / l), z = rough(t), h = low(t); let e = 1e9; for (const k of [d - 5, d, d + 5]) { const x = T.x[a] + dx * s + ox * k, y = T.y[a] + dy * s + oy * k; let f = z === z ? w.exact(x, y, z - 0.12, z + 0.04) : NaN; if (f !== f) f = w.exact(x, y, h - 0.3, z === z ? z + 0.04 : h + 0.65); if (f !== f) return NaN; e = Math.min(e, f); } return e; };
    let deep = D, e: number[] = [], most = -1; for (let d = D; d < 64 && most <= m; d += 8) { const q = Array.from({ length: m + 1 }, (_, i) => see(t0 + ((t1 - t0) * i) / m, d)), n = q.filter((z) => z === z).length; if (n > most) { most = n; deep = d; e = q; } } // the floor may begin a little behind the edge of the ground
    const at: [number, number][] = []; e.forEach((z, i) => { // place and floor; both sides of a step
      const t = t0 + ((t1 - t0) * i) / m; if (i && Math.abs(z - e[i - 1]) > 0.03) { let lo = t0 + ((t1 - t0) * (i - 1)) / m, hi = t; for (let k = 0; k < 6; k++) { const c = (lo + hi) / 2, f = see(c, deep); if (Math.abs(f - e[i - 1]) < Math.abs(f - z)) lo = c; else hi = c; } at.push([lo, e[i - 1]], [hi, z]); }
      const f = z === z ? z : (e[i - 1] ?? NaN) === e[i - 1] ? e[i - 1] - 0.01 : (e[i + 1] ?? NaN) === e[i + 1] ? e[i + 1] - 0.01 : rough(t) - 0.03; at.push([t, f]); // no floor just there: that beside it
    });
    const line = at.map(([t, z]) => { const h = low(t); return [T.x[a] + dx * t, T.y[a] + dy * t, Math.min(h - 0.03, z - 0.006), z - 0.006, t]; }), q: number[][] = [line[0]];
    for (let i = 0; i < line.length - 1; ) { let j = line.length - 1; for (; j > i + 1; j--) { const p = line[i], r = line[j], s = r[4] - p[4]; let ok = p[2] === p[2] && r[2] === r[2] && s > 1e-6; for (let k = i + 1; k < j && ok; k++) { const c = line[k], f = (c[4] - p[4]) / s, foot = p[2] + (r[2] - p[2]) * f, head = p[3] + (r[3] - p[3]) * f; ok = head < c[3] + 0.003 && head > c[3] - 0.022 && foot < c[2] + 0.003 && foot > c[2] - 0.03; } if (ok) break; } q.push(line[j]); i = j; }
    return { deep, q };
  };
  for (const [a, b, g] of open) {
    const dx = T.x[b] - T.x[a], dy = T.y[b] - T.y[a], l = Math.hypot(dx, dy); if (l < 5) continue; const ox = dy / l, oy = -dx / l, n = Math.max(1, Math.ceil(l / 192)), look: [number, number, number, number][] = [], down: number[] = []; let any = false;
    for (let k = 0; k <= n; k++) { const t = k / n, x = T.x[a] + dx * t, y = T.y[a] + dy * t, h = T.h[a] + (T.h[b] - T.h[a]) * t; const i = Math.min(Math.max(t, 6 / l), 1 - 6 / l); let z = NaN, low = NaN; for (const d of [D, D + 22, D - 14]) { const f = w.floor(T.x[a] + dx * i + ox * d, T.y[a] + dy * i + oy * d); if (f > h - 0.3 && f < h + 0.65 && !(z <= f)) z = f; if (f > h - 2 && f < h - 0.015 && !(low <= f)) low = f; } look.push([x, y, h, z]); down.push(low); if (z > h + 0.012) any = true; }
    if (!any && (g || down.every((z) => z !== z))) continue;
    // the floor over every look, or under it; where none was found, that of the look beside it
    const up = look.map(([x, y, h, z], k): [number, number, number, number] => { if (!any) return [x, y, h, Math.min([down[k], down[k - 1], down[k + 1]].find((q) => q === q) ?? h - 0.2, h) - 0.05]; if (!(z > h - 0.02)) { const q = look[k - 1]?.[3] ?? NaN, r = look[k + 1]?.[3] ?? NaN; z = q > h ? q : r; } return [x, y, h, z > h - 0.02 ? Math.max(z - 0.006, h - 0.03) : NaN]; });
    for (const v of [a, b]) T.fix.add(T.x[v] * 65536 + T.y[v]);
    const dir = Math.round((Math.atan2(-ox, oy) * 32) / Math.PI) * (Math.PI / 32), along = (x: number, y: number): number => (Math.cos(dir) * x) / 256 + (Math.sin(dir) * y) / 256, mix = (t: number): [number, number, number, number] => { const k = Math.min(Math.floor(t * n), n - 1), f = t * n - k, p = up[k], q = up[k + 1]; return [0, 1, 2, 3].map((i) => p[i] + (q[i] - p[i]) * f) as [number, number, number, number]; };
    for (const [t0, t1] of bare(a, b, l)) {
      const run = !t0 && t1 === 1 ? up : [mix(t0), ...up.filter((_, k) => k / n > t0 + 1e-6 && k / n < t1 - 1e-6), mix(t1)]; let was = -1, top = -1;
      if (!any) { shut.add(a * 2 ** 24 + b); run.forEach(([x, y, h, z], k) => { const s = along(x, y), head = put(x, y, h, ox, oy, s), foot = put(x, y, z, ox, oy, s); if (k) tri.push(was, top, head, head, top, foot); was = head; top = foot; }); continue; }
      const { deep, q } = rise(a, b, l, t0, t1, (t) => mix(t)[3]); q.forEach(([x, y, h, z], k) => {
        if (z !== z) { was = -1; return; } const s = along(x, y), foot = put(x, y, h, -ox, -oy, s), head = put(x + ox * deep, y + oy * deep, z, -ox, -oy, s);
        if (was >= 0) tri.push(was, head, foot, was, top, head); else if (!k && !t0) heads.set(`${T.x[a]},${T.y[a]}`, [foot, head]); was = foot; top = head; if (k === q.length - 1 && t1 === 1) ends.set(`${T.x[b]},${T.y[b]}`, [foot, head]);
      });
    }
  }
  for (const [k, [foot, head]] of ends) { const q = heads.get(k); if (q) tri.push(foot, head, q[1]); } // round the corners
  if (!tri.length) return shut; const more = <A extends Int32Array | Float64Array | Uint8Array | Int8Array>(a: A, b: number[]): A => { const r = new (a.constructor as new (n: number) => A)(a.length + b.length); r.set(a); r.set(b, a.length); return r; };
  let lo = 1e9; for (const s of S) lo = Math.min(lo, s); lo = Math.round(Math.floor(lo / 256 / PER) * PER * 256); T.x = more(T.x, X); T.y = more(T.y, Y); T.h = more(T.h, H); T.e = more(T.e, X.map(() => 255)); T.nrm = more(T.nrm, N); T.s = more(T.s, S.map((s) => s - lo)); T.t = more(T.t, X.map(() => 0)); T.faces.push({ mat: 14, ang: 0, seed: 0, flag: 4, kind: 2, tri }); return shut;
}
/** Open edges joined to lines: whatever is missing behind them stays hidden behind a curtain. */
function curtains(T: Tile, open: [number, number, number][], shut: Set<number>, order: Int32Array, border: number, size: number, w: Beyond): { deep: number; set: number; v: number[] }[] {
  // the rim over an upright face needs no curtain: it would lie in the same plane, with the look of the ground above
  const own = new Set(open.map(([a, b]) => a * 2 ** 24 + b)), up: number[][] = []; for (const f of T.faces) if (f.mat < 32 && f.flag & 4 && !(f.flag & UNDER)) for (let t = 0; t < f.tri.length; t += 3) for (let k = 0; k < 3; k++) { const a = f.tri[t + k], b = f.tri[t + ((k + 1) % 3)]; if (own.has(a * 2 ** 24 + b)) up.push([T.x[a], T.y[a], T.h[a], T.x[b], T.y[b], T.h[b]]); }
  const hidden = (a: number, b: number): boolean => { const x = (T.x[a] + T.x[b]) / 2, y = (T.y[a] + T.y[b]) / 2, h = (T.h[a] + T.h[b]) / 2; for (const u of up) { const dx = u[3] - u[0], dy = u[4] - u[1], l = dx * dx + dy * dy; if (l < 1) continue; const s = ((x - u[0]) * dx + (y - u[1]) * dy) / l; if (s < -0.02 || s > 1.02 || Math.abs((x - u[0]) * dy - (y - u[1]) * dx) > 5 * Math.sqrt(l)) continue; if (Math.abs(u[2] + (u[5] - u[2]) * s - h) < 0.05) return true; } return false; };
  const on = (a: number, b: number): boolean => (T.x[a] === T.x[b] && (T.x[a] === 0 || T.x[a] === size)) || (T.y[a] === T.y[b] && (T.y[a] === 0 || T.y[a] === size));
  // 25 cm deep; where what lies beyond the edge is lower than that (a raised bed without a wall, up to 1.2 m; the floor of a building, up to 2 m) down to it and 5 cm into it, in steps of 10 cm
  const depth = (a: number, b: number, least: number): number => {
    const dx = T.x[b] - T.x[a], dy = T.y[b] - T.y[a], l = Math.hypot(dx, dy); if (l < 1) return least; let need = 0;
    for (const t of [0.04, 0.35, 0.65, 0.96]) { const x = T.x[a] + dx * t, y = T.y[a] + dy * t, h = T.h[a] + (T.h[b] - T.h[a]) * t; for (const s of [13, 45]) { const p = x + (dy / l) * s, q = y - (dx / l) * s, f = w.floor(p, q), d = h - (f === f ? f : w.ground(p, q)); if (d < (f === f ? 2 : 1.2)) need = Math.max(need, d); } }
    return need > least / 100 - 0.04 ? Math.min(250, Math.ceil((need + 0.05) * 10) * 10) : least;
  };
  const next = new Map<number, [number, number][]>(), into = new Set<number>(), out: { deep: number; set: number; v: number[] }[] = []; for (const [a, b, g] of open) { const l = next.get(a); if (l) l.push([b, g]); else next.set(a, [[b, g]]); into.add(b); } // several edges may begin at one corner
  const run = (s: number): void => { let a = s, deep = 0, set = 0, v: number[] = []; for (let l = next.get(a); l?.length; l = next.get(a)) { const [b, g] = l.pop()!, d = w.core(a, b) ? 250 : on(a, b) ? border : shut.has(a * 2 ** 24 + b) || hidden(a, b) ? 2 : depth(a, b, 25); if (d !== deep || g !== set || !v.length) { if (v.length > 1) out.push({ deep, set, v }); v = [order[a]]; deep = d; set = g; } v.push(order[b]); a = b; } if (v.length > 1) out.push({ deep, set, v }); };
  for (const s of next.keys()) if (!into.has(s)) while (next.get(s)!.length) run(s); for (const s of next.keys()) while (next.get(s)!.length) run(s); return out;
}

/** The part of a map round a piece, one cell more on every side; differences along the rows. */
function window(d: Uint8Array, at: number, cols: number, planes: number, px: number, py: number, res: number, out: number[]): number[] {
  const n = cols, last = Math.ceil(1440 / res), c0 = Math.max(0, (px * PIECE) / res - 1), c1 = Math.min(n, ((px + 1) * PIECE) / res + 2), r0 = Math.max(0, last - ((py + 1) * PIECE) / res - 1), r1 = Math.min(n, last - (py * PIECE) / res + 2);
  for (let p = 0; p < planes; p++) for (let r = r0; r < r1; r++) for (let c = c0, was = 0; c < c1; c++) { const v = d[at + (r * cols + c) * planes + p]; out.push((v - was) & 255); was = v; } return [c0, r0, c1 - c0, r1 - r0];
}
function pack(S: Record<string, number[]>, more: object): Buffer {
  const sections: Record<string, { at: number; n: number; w: number }> = {}, blobs: Uint8Array[] = []; let at = 0;
  for (const [k, a] of Object.entries(S)) { let hi = 0; for (const v of a) if (v > hi) hi = v; const w = hi < 256 ? 1 : hi < 65536 ? 2 : hi < 2 ** 24 ? 3 : 4, b = new Uint8Array(a.length * w); for (let q = 0; q < w; q++) for (let i = 0; i < a.length; i++) b[q * a.length + i] = Math.floor(a[i] / 2 ** (8 * q)) & 255; sections[k] = { at, n: a.length, w }; at += b.length; blobs.push(b); }
  let head = Buffer.from(JSON.stringify({ sections, ...more })); head = Buffer.concat([head, Buffer.alloc((4 - (head.length % 4)) % 4, 32)]); const len = Buffer.alloc(4); len.writeUInt32LE(head.length); return Buffer.concat([len, head, ...blobs]);
}
export type { FullMesh };
