/**
 * What the small things round the player ask about every square metre: may grass grow here, does a lawn end here, has a tree dropped something here.
 * Maps of the whole campus would take seven megabytes and a quarter of a second at the start, so tiles of 32 m are worked out when somebody comes near, and the last ones are kept.
 */
export interface Ground { data: Uint8Array; cols: number; rows: number }
/** The labels of the ground (half metres from the north-west corner of the core area), when the world has them. */
export const groundOf = (world: unknown): Ground | null => { const s = (world as { surface?: Ground }).surface; return s?.data && s.cols === 2880 && s.rows === 2880 ? s : null; };

export class Squares {
  private kept = new Map<number, Uint8Array>(); private key = -1; private last: Uint8Array = new Uint8Array(0);
  constructor(private make: (i: number, j: number) => Uint8Array, private max = 64) {}
  /** Tile number i to the east and j to the south, 0 … 44. */
  at(i: number, j: number): Uint8Array {
    const k = j * 64 + i; if (k === this.key) return this.last; let t = this.kept.get(k);
    if (!t) { t = this.make(i, j); if (this.kept.size >= this.max) this.kept.delete(this.kept.keys().next().value!); this.kept.set(k, t); } this.key = k; return (this.last = t);
  }
}

/** Grass 1, paving and kerbs 2, streets and beds 4. */
const KIND = new Uint8Array(256); for (const v of [0, 13, 14, 15, 20]) KIND[v] = 1; for (const v of [1, 2, 7, 19]) KIND[v] = 2; for (const v of [3, 4, 6]) KIND[v] = 4;
/** Where a tile keeps what. LAWN[ l ]: a byte for every cell of 2^l half metres, 1 = grass in it or next to it. HARD: a byte per square metre, 1 = paving or a kerb in it, 2 = the rim of a lawn. */
export const LAWN = [0, 0, 1024, 1280, 1344], HARD = 1360;
const wide = new Uint8Array(96 * 96), half = new Uint8Array(48 * 48);
/** All of it for one tile, from the labels up to 8 m round it. */
export function lawnTile(g: Ground, i: number, j: number): Uint8Array {
  const out = new Uint8Array(HARD + 1024), D = g.data, n = g.cols; for (let r = 0, o = 0; r < 96; r++) for (let c = 0, R = j * 64 - 16 + r, C = i * 64 - 16; c < 96; c++, C++) wide[o++] = R < 0 || C < 0 || R >= g.rows || C >= n ? 0 : KIND[D[R * n + C]];
  let p = wide, w = 96; for (let l = 1; l < 5; l++) {
    const h = w >> 1, m = 16 >> l, k = 64 >> l, q = l === 1 ? half : new Uint8Array(h * h); for (let r = 0, o = 0; r < h; r++) for (let c = 0, a = r * 2 * w; c < h; c++, a += 2) q[o++] = (p[a] | p[a + 1] | p[a + w] | p[a + w + 1]) & 1;
    for (let r = 0, o = LAWN[l]; r < k; r++) for (let c = 0, a = (r + m) * h + m; c < k; c++, a++) out[o++] = q[a] | q[a - 1] | q[a + 1] | q[a - h] | q[a + h] | q[a - h - 1] | q[a - h + 1] | q[a + h - 1] | q[a + h + 1]; p = q; w = h;
  }
  for (let r = 0, o = HARD; r < 32; r++) for (let c = 0, a = (16 + r * 2) * 96 + 16; c < 32; c++, a += 2) { const s = wide[a] | wide[a + 1] | wide[a + 96] | wide[a + 97], b = s | wide[a - 96] | wide[a - 95] | wide[a + 192] | wide[a + 193] | wide[a - 1] | wide[a + 95] | wide[a + 2] | wide[a + 98]; out[o++] = (s & 2 ? 1 : 0) | (b & 1 && b & 6 ? 2 : 0); }
  return out;
}
/** What may lie in a square metre: 1 a bed, 2 something dropped by trees, 4 woodland. `trees` = x, z, crown radius; `rings` = x, z, radius of the mulch round a trunk. */
export function litterTile(g: Ground | null, trees: Float32Array, rings: Float32Array | null, i: number, j: number): Uint8Array {
  const out = new Uint8Array(1024), x0 = i * 32 - 620, z0 = j * 32 - 960, disc = (x: number, z: number, r: number, bit: number): void => {
    if (x + r < x0 || x - r > x0 + 32 || z + r < z0 || z - r > z0 + 32) return; const a = Math.max(0, Math.floor(x - r - x0)), b = Math.min(31, Math.floor(x + r - x0)), c = Math.max(0, Math.floor(z - r - z0)), d = Math.min(31, Math.floor(z + r - z0)), q = (r + 0.8) ** 2;
    for (let v = c; v <= d; v++) for (let u = a; u <= b; u++) if ((u + 0.5 + x0 - x) ** 2 + (v + 0.5 + z0 - z) ** 2 < q) out[v * 32 + u] |= bit;
  };
  for (let k = 0; k < trees.length; k += 3) disc(trees[k], trees[k + 1], trees[k + 2] * 1.7 + 1, 2); if (rings) for (let k = 0; k < rings.length; k += 3) disc(rings[k], rings[k + 1], rings[k + 2] + 0.2, 1);
  if (g) for (let r = 0; r < 64; r++) for (let c = 0, o = (j * 64 + r) * g.cols + i * 64; c < 64; c++) { const v = g.data[o + c]; if (v === 4 || v === 5) out[(r >> 1) * 32 + (c >> 1)] |= v === 4 ? 1 : 4; } return out;
}
