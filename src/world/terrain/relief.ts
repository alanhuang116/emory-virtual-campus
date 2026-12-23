import { CutCells } from './cut.ts';

/** The 1 m height grid: metres = offset + scale x number, rows from the north. */
export interface Heights { data: Uint16Array; offset: number; scale: number; cols: number; rows: number; x0: number; y1: number }

/** Height and slope of the ground at a point, u metres east and v metres south of the grid's north-west corner; the same numbers as TerrainData gives, steps included. */
export class Relief {
  constructor(readonly h: Heights, private cuts: CutCells | null) {}
  private z(c: number, r: number): number { const { data, cols, rows, offset, scale } = this.h; return offset + scale * data[(r < 0 ? 0 : r >= rows ? rows - 1 : r) * cols + (c < 0 ? 0 : c >= cols ? cols - 1 : c)]; }
  height(u: number, v: number): number {
    const { data, cols, rows, offset, scale } = this.h; u = Math.min(Math.max(u, 0), cols - 1.0001); v = Math.min(Math.max(v, 0), rows - 1.0001); const c = u | 0, r = v | 0, fx = u - c, fy = v - r; if (this.cuts) { const k = this.cuts.find(c, r); if (k >= 0) return this.cuts.height(k, fx, fy); }
    const i = r * cols + c, a = data[i], e = data[i + cols + 1]; if (fx >= fy) { const b = data[i + 1]; return offset + scale * (a + (b - a) * fx + (e - b) * fy); } const d = data[i + cols]; return offset + scale * (a + (d - a) * fy + (e - d) * fx);
  }
  /** Unit normal (east, up, south), smooth over the grid. */
  normal(u: number, v: number, o: Float64Array): void {
    const c = Math.floor(u), r = Math.floor(v), fx = u - c, fy = v - r; let gu = 0, gv = 0;
    for (let q = 0; q < 4; q++) { const a = c + (q & 1), b = r + (q >> 1), w = (q & 1 ? fx : 1 - fx) * (q >> 1 ? fy : 1 - fy); if (w > 0) { gu += w * (this.z(a + 1, b) - this.z(a - 1, b)); gv += w * (this.z(a, b + 1) - this.z(a, b - 1)); } }
    const x = -gu / 2, z = -gv / 2, l = 1 / Math.hypot(x, 1, z); o[0] = x * l; o[1] = l; o[2] = z * l;
  }
}
