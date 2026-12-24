/**
 * What is drawn of the ground lies up to a hand's breadth over the height grid, or a little under it: the mulch of the beds is a cushion of five centimetres, a strip along a wall is lower than the lawn. The shoes have to know, so
 * tools/ground/raised.mjs writes the difference down every half metre, in squares of 8 m, and only the squares where there is one. Kerbs and the walks behind them are too sharp for that; they are triangles (ground/walk.bin.gz).
 */
const X0 = -620, Z0 = -960, B = 16, W = 181, UNIT = 0.005;
/** The height grid alone, for what is planted by it and brings the cushion of its bed along (src/world/vegetation). */
export function plainHeight(w: { groundHeight(x: number, z: number): number }, x: number, z: number): number { const t = (w as { terrain?: { height(x: number, z: number): number } }).terrain; return t ? t.height(x, z) : w.groundHeight(x, z); }
export class Cushion {
  private at = new Int16Array(W * W).fill(-1); private v: Int8Array;
  /** Little-endian: u32 number of squares, u16 the place of each (rows of 181 from the north), i8 16 x 16 differences each in steps of 5 mm. */
  constructor(file: ArrayBuffer) { const n = new DataView(file).getUint32(0, true), k = new Uint16Array(file, 4, n); for (let i = 0; i < n; i++) this.at[k[i]] = i; this.v = new Int8Array(file, 4 + n * 2, n * B * B); }
  private one(c: number, r: number): number { const k = this.at[(r >> 4) * W + (c >> 4)]; return k < 0 ? 0 : this.v[k * 256 + ((r & 15) << 4) + (c & 15)]; }
  /** Metres to add to the height grid. */
  height(x: number, z: number): number {
    const u = (x - X0) * 2, v = (z - Z0) * 2; if (!(u >= 0 && v >= 0 && u < 2880 && v < 2880)) return 0; const c = u | 0, r = v | 0; if ((c & 15) < 15 && (r & 15) < 15 && this.at[(r >> 4) * W + (c >> 4)] < 0) return 0;
    const f = u - c, g = v - r; return UNIT * ((this.one(c, r) * (1 - f) + this.one(c + 1, r) * f) * (1 - g) + (this.one(c, r + 1) * (1 - f) + this.one(c + 1, r + 1) * f) * g);
  }
}
