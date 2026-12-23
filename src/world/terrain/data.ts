// Reads the finished ground tiles that tools/ground/bake.ts writes. Runs inside the ground worker.
import type { Relief } from './relief.ts';

/** Side of a tile in metres, tiles in a row (fine, coarse); side of a piece of the ground file, pieces in a row; south-west corner of the core and its side. */
export const SIZE = [32, 64] as const, TILES = [45, 23] as const, PIECE = 128, PIECES = 12, CORE = { x0: -620, y0: -480, side: 1440 } as const;
/** The piece that holds a tile: 144 fine ones, then 144 coarse ones, row 0 = south. */
export const pieceOf = (lod: 0 | 1, ix: number, iy: number): number => { const m = PIECE / SIZE[lod]; return lod * PIECES * PIECES + Math.floor(iy / m) * PIECES + Math.floor(ix / m); };
export const pieceFile = (k: number): string => { const n = PIECES * PIECES, i = k % n, two = (v: number): string => String(v).padStart(2, '0'); return `ground/t${k < n ? 0 : 1}/${two(Math.floor(i / PIECES))}${two(i % PIECES)}.bin.gz`; };

/** A tile for the card. `data` holds 32 bytes per vertex and 4 per index: positions, normals, paving coordinates, aMat, aMix, then the indices, sorted by the program that draws them (`groups` of them each). area: x0, z0, x1, z1. */
export interface TileData { data: ArrayBuffer; verts: number; groups: [number, number, number]; sphere: [number, number, number, number]; area: [number, number, number, number] }

interface Section { at: number; n: number; w: number }
/** First column, first row (from the north), columns, rows. */
type Window = [number, number, number, number];
type Name = 'tile' | 'mat' | 'ang' | 'seed' | 'flag' | 'kind' | 'nv' | 'nt' | 'op' | 'vx' | 'x' | 'y' | 's' | 't' | 'e' | 'dh' | 'nk' | 'nx' | 'ny' | 'nz' | 'sk' | 'sn' | 'sv' | 'soil' | 'hollow';
interface Head { sections: Record<Name, Section>; soil: Window; hollow: Window }
/** Numbers per tile in the section `tile`. */
const N = 11, unz = (v: number): number => (v >>> 1) ^ -(v & 1), SLOPE = new Float64Array(3);
const setOf = (c: number): number => { c &= 31; return c === 0 || c === 6 || c === 7 || (c > 10 && c < 14) ? 0 : c === 4 || c === 5 || c === 9 || c === 10 ? 2 : 1; };
/** Working space for one tile; it grows with the largest one. */
let X = new Int32Array(4096), Y = new Int32Array(4096), P = new Int32Array(4096), Q = new Int32Array(4096), OWN = new Uint8Array(4096);

export class Piece {
  private b: Uint8Array; private head: Head;
  constructor(file: ArrayBuffer) {
    const n = new DataView(file).getUint32(0, true); this.head = JSON.parse(new TextDecoder().decode(new Uint8Array(file, 4, n))) as Head; const b = (this.b = new Uint8Array(file, 4 + n)), s = this.head.sections;
    const add = (from: number, [, , w, h]: Window, planes: number): void => { for (let r = 0, i = from; r < h * planes; r++) for (let c = 0, v = 0; c < w; c++, i++) b[i] = v = (v + b[i]) & 255; }; add(s.soil.at, this.head.soil, 4); add(s.hollow.at, this.head.hollow, 1); // from differences to the maps themselves
  }
  private get(s: Section, i: number): number { const b = this.b, o = s.at + i; let v = b[o]; if (s.w > 1) { v |= b[o + s.n] << 8; if (s.w > 2) v |= b[o + 2 * s.n] << 16; } return v; }

  /** Tile number k of the piece, its south-west corner u0 metres east and v1 south of the core's north-west corner. `room` gives the memory for it. */
  tile(k: number, u0: number, v1: number, relief: Relief, room: (bytes: number) => ArrayBuffer): TileData | null {
    const { b, head } = this, S = head.sections, from = new Int32Array(N); for (let i = 0; i < k; i++) for (let j = 0; j < N; j++) from[j] += this.get(S.tile, i * N + j);
    const at = (j: number): number => this.get(S.tile, k * N + j), nv = at(0), nf = at(1), nt = at(2), runs = at(6), hem = at(7), F = from[1]; if (!nt) return null; if (nv > X.length) { const m = nv * 2; X = new Int32Array(m); Y = new Int32Array(m); P = new Int32Array(m); Q = new Int32Array(m); OWN = new Uint8Array(m); }
    const groups: [number, number, number] = [at(8) * 6, at(9) * 6, at(10) * 6], next = [0, 0, 0]; for (let f = 0; f < nf; f++) groups[setOf(b[S.mat.at + F + f])] += this.get(S.nt, F + f) * 3; next[1] = groups[0]; next[2] = groups[0] + groups[1];
    const verts = nv + hem, data = room(verts * 32 + (groups[0] + groups[1] + groups[2]) * 4), pos = new Float32Array(data, 0, verts * 3), nrm = new Int8Array(data, verts * 12, verts * 4), uv = new Float32Array(data, verts * 16, verts * 2), mat = new Uint8Array(data, verts * 24, verts * 4), mix = new Uint8Array(data, verts * 28, verts * 4), idx = new Uint32Array(data, verts * 32, groups[0] + groups[1] + groups[2]);
    // ---- triangles, and the vertices in the order in which they first appear
    let n = 0, op = S.op.at + from[2], code = from[4], st = from[5]; const { x: sx, y: sy, s: ss, t: st_, vx } = S, ox = from[0]; let kind = 0, first = 0;
    const vert = (px: number, py: number, pp: number, pq: number): number => { const back = this.get(vx, code++); if (back) return n - back; X[n] = px + unz(this.get(sx, ox + n)); Y[n] = py + unz(this.get(sy, ox + n)); if (kind) { P[n] = pp + unz(this.get(ss, st)); Q[n] = pq + unz(this.get(st_, st)); st++; } else P[n] = Q[n] = 0; return n++; };
    const alone = (): number => { const p = n - 1, own = n > first; return vert(n ? X[p] : 0, n ? Y[p] : 0, own ? P[p] : 0, own ? Q[p] : 0); };
    for (let f = 0; f < nf; f++) {
      const m = b[S.mat.at + F + f], g = setOf(m), tris = this.get(S.nt, F + f), ang = b[S.ang.at + F + f], seed = b[S.seed.at + F + f], flag = b[S.flag.at + F + f]; let i = next[g], a = 0, c = 0, d = 0; kind = b[S.kind.at + F + f]; first = n;
      for (let t = 0; t < tris; t++) {
        const o = b[op++]; if (o === 3) { a = alone(); c = alone(); d = alone(); } else { const p = o === 0 ? a : o === 1 ? c : d, q = o === 0 ? c : o === 1 ? d : a, r = o === 0 ? d : o === 1 ? a : c; a = q; c = p; d = vert(X[p] + X[q] - X[r], Y[p] + Y[q] - Y[r], P[p] + P[q] - P[r], Q[p] + Q[q] - Q[r]); }
        idx[i++] = a; idx[i++] = c; idx[i++] = d;
      }
      next[g] = i; for (let v = first; v < n; v++) { const w = v * 4; mat[w] = m; mat[w + 1] = ang; mat[w + 2] = seed; mat[w + 3] = flag; OWN[v] = kind; }
    }
    // ---- heights, normals, what lies on the ground
    const [sc, sr, sw, sh] = head.soil, [hc, hr, hw, hh] = head.hollow, soil = S.soil.at, area = sw * sh, hollow = S.hollow.at, e = S.e.at + from[0], nk = S.nk.at + from[0]; let own = from[3], x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9, z0 = 1e9, z1 = -1e9;
    for (let v = 0; v < nv; v++) {
      const u = u0 + X[v] / 256, w = v1 - Y[v] / 256, h = relief.height(u, w) + unz(this.get(S.dh, ox + v)) / 1000, x = u + CORE.x0, z = w - CORE.y0 - CORE.side, o = v * 4; pos[v * 3] = x; pos[v * 3 + 1] = h; pos[v * 3 + 2] = z; if (x < x0) x0 = x; if (x > x1) x1 = x; if (h < y0) y0 = h; if (h > y1) y1 = h; if (z < z0) z0 = z; if (z > z1) z1 = z;
      if (b[nk + v]) { nrm[o] = b[S.nx.at + own]; nrm[o + 1] = b[S.ny.at + own]; nrm[o + 2] = b[S.nz.at + own]; own++; } else { relief.normal(u, w, SLOPE); nrm[o] = Math.round(SLOPE[0] * 127); nrm[o + 1] = Math.round(SLOPE[1] * 127); nrm[o + 2] = Math.round(SLOPE[2] * 127); }
      nrm[o + 3] = 0; uv[v * 2] = P[v] / 256; uv[v * 2 + 1] = OWN[v] === 2 ? h : Q[v] / 256; mix[o] = b[e + v];
      { const cu = Math.min(Math.max(u / 2 - 0.5 - sc, 0), sw - 1.001), cv = Math.min(Math.max(w / 2 - 0.5 - sr, 0), sh - 1.001), c = cu | 0, r = cv | 0, fx = cu - c, fy = cv - r, i = soil + r * sw + c, a = (1 - fx) * (1 - fy), q = fx * (1 - fy), s = (1 - fx) * fy, t = fx * fy, map = (p: number): number => b[i + p] * a + b[i + p + 1] * q + b[i + p + sw] * s + b[i + p + sw + 1] * t; mix[o + 1] = map(0); mix[o + 2] = map(area); if (!mat[o]) { mat[o + 2] = map(2 * area); mat[o + 1] = b[soil + 3 * area + Math.round(cv) * sw + Math.round(cu)]; } }
      const cu = Math.min(Math.max(u - hc, 0), hw - 1.001), cv = Math.min(Math.max(w - hr, 0), hh - 1.001), c = cu | 0, r = cv | 0, fx = cu - c, fy = cv - r, i = hollow + r * hw + c; mix[o + 3] = (b[i] * (1 - fx) + b[i + 1] * fx) * (1 - fy) + (b[i + hw] * (1 - fx) + b[i + hw + 1] * fx) * fy;
    }
    // ---- curtains
    for (let q = 0, p = from[7], w = nv; q < runs; q++) {
      const deep = b[S.sk.at + from[6] + q] / 100, m = this.get(S.sn, from[6] + q); let v = 0;
      for (let j = 0; j < m; j++, w++) {
        const was = v; v += unz(this.get(S.sv, p++)); const A = w * 4, B = v * 4; pos[w * 3] = pos[v * 3]; pos[w * 3 + 1] = pos[v * 3 + 1] - deep; pos[w * 3 + 2] = pos[v * 3 + 2]; uv[w * 2] = uv[v * 2]; uv[w * 2 + 1] = uv[v * 2 + 1]; for (let c = 0; c < 4; c++) { nrm[A + c] = nrm[B + c]; mat[A + c] = mat[B + c]; mix[A + c] = mix[B + c]; }
        if (j) { const g = setOf(mat[B]); let i = next[g]; idx[i++] = was; idx[i++] = w - 1; idx[i++] = v; idx[i++] = v; idx[i++] = w - 1; idx[i++] = w; next[g] = i; }
      }
      if (pos[(w - 1) * 3 + 1] < y0) y0 = pos[(w - 1) * 3 + 1];
    }
    return { data, verts, groups, sphere: [(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, Math.hypot(x1 - x0, y1 - y0, z1 - z0) / 2 + 0.6], area: [x0, z0, x1, z1] };
  }
}
