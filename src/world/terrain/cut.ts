import type { HeightGrid } from '../terrainData.ts';

/** Record in world.json (terrain.core.cut) of the file that tools/ground/cut.py writes. */
export interface CutInfo { file: string; cells: number; verts: number; tris: number }
/** What a worker needs to read the same cells. */
export interface CutSource { data: ArrayBuffer; offset: number; scale: number }

const W = 1440, Q = 128;

/**
 * Vertical steps of the ground. A 1 m grid can only show a retaining wall or the rim of a sunken court as a slope, so every grid cell that such a line crosses
 * has a small mesh of its own, split exactly along the line, with separate heights on both sides. Triangles of one side carry the same face number.
 * Coordinates: c, r = column and row of the cell (metres east and south of the north-west corner of the core grid), fx, fy = metres inside it.
 */
export class CutCells {
  /** Number of cells; cell k has the corners first[k]..first[k + 1] and the triangles tfirst[k]..tfirst[k + 1]. */
  readonly n: number; readonly cell: Uint32Array; readonly first: Uint32Array; readonly tfirst: Uint32Array;
  /** Corners: position in the cell and height. Triangles: three corners each, and the side they belong to. */
  readonly u: Float32Array; readonly v: Float32Array; readonly h: Float32Array; readonly tri: Uint32Array; readonly face: Uint8Array;
  private mark = new Uint8Array((W * W) / 8); private index = new Map<number, number>();

  constructor(src: CutSource) {
    const d = new DataView(src.data), b = new Uint8Array(src.data), n = (this.n = d.getUint32(0, true)), nv = d.getUint32(4, true), nt = d.getUint32(8, true); let o = 12;
    this.cell = new Uint32Array(n); for (let k = 0; k < n; k++) { const i = (this.cell[k] = d.getUint32(o + 4 * k, true)); this.mark[i >> 3] |= 1 << (i & 7); this.index.set(i, k); } o += 4 * n;
    this.first = new Uint32Array(n + 1); this.tfirst = new Uint32Array(n + 1); for (let k = 0; k < n; k++) { this.first[k + 1] = this.first[k] + b[o + k]; this.tfirst[k + 1] = this.tfirst[k] + b[o + n + k]; } o += 2 * n;
    this.u = new Float32Array(nv); this.v = new Float32Array(nv); this.h = new Float32Array(nv); for (let i = 0; i < nv; i++) { this.u[i] = b[o + i] / Q; this.v[i] = b[o + nv + i] / Q; this.h[i] = src.offset + src.scale * (b[o + 2 * nv + i] | (b[o + 3 * nv + i] << 8)); } o += 4 * nv;
    this.tri = new Uint32Array(nt * 3); this.face = b.slice(o + 3 * nt, o + 4 * nt); for (let k = 0; k < n; k++) for (let t = this.tfirst[k]; t < this.tfirst[k + 1]; t++) for (let i = 0; i < 3; i++) this.tri[t * 3 + i] = this.first[k] + b[o + i * nt + t];
  }
  /** Number of the cut cell in column c, row r; -1 where the plain grid holds. */
  find(c: number, r: number): number { if (c < 0 || r < 0 || c >= W || r >= W) return -1; const i = r * W + c; return this.mark[i >> 3] & (1 << (i & 7)) ? this.index.get(i)! : -1; }

  /** The triangle of cell k that holds the point, or comes nearest to it. */
  pick(k: number, fx: number, fy: number): number {
    const { u, v, tri } = this; let best = -1e9, at = this.tfirst[k];
    for (let t = this.tfirst[k]; t < this.tfirst[k + 1]; t++) {
      const a = tri[t * 3], b = tri[t * 3 + 1], c = tri[t * 3 + 2], ux = u[b] - u[a], uy = v[b] - v[a], wx = u[c] - u[a], wy = v[c] - v[a], D = ux * wy - wx * uy; if (D === 0) continue;
      const p = ((fx - u[a]) * wy - wx * (fy - v[a])) / D, q = (ux * (fy - v[a]) - (fx - u[a]) * uy) / D, m = Math.min(p, q, 1 - p - q); if (m > best) { best = m; at = t; if (m >= 0) break; }
    }
    return at;
  }
  /** Height of the plane of triangle t at a point; `corner` may replace the height of a corner. */
  plane(t: number, fx: number, fy: number, corner?: (i: number) => number): number {
    const { u, v, tri, h } = this, a = tri[t * 3], b = tri[t * 3 + 1], c = tri[t * 3 + 2], ux = u[b] - u[a], uy = v[b] - v[a], wx = u[c] - u[a], wy = v[c] - v[a], D = ux * wy - wx * uy || 1e-12, p = ((fx - u[a]) * wy - wx * (fy - v[a])) / D, q = (ux * (fy - v[a]) - (fx - u[a]) * uy) / D;
    const ha = corner ? corner(a) : h[a], hb = corner ? corner(b) : h[b], hc = corner ? corner(c) : h[c]; return ha + (hb - ha) * p + (hc - ha) * q;
  }
  height(k: number, fx: number, fy: number): number { return this.plane(this.pick(k, fx, fy), fx, fy); }
}

/** Lets a loaded height grid answer with the steps, for everybody who shares it: `grid.height` stays the one way to ask for the ground. */
export function addSteps(grid: HeightGrid, cells: CutCells): void {
  const plain = grid.height.bind(grid), { x0, y1, cols, rows } = grid.info;
  grid.height = (x: number, z: number): number => { const u = Math.min(Math.max(x - x0, 0), cols - 1.0001), v = Math.min(Math.max(y1 + z, 0), rows - 1.0001), c = u | 0, r = v | 0, k = cells.find(c, r); return k < 0 ? plain(x, z) : cells.height(k, u - c, v - r); };
}
