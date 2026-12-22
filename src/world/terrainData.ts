import * as THREE from 'three';
import type { AssetLoader } from '../core/types.ts';

export interface GridInfo { file: string; cols: number; rows: number; x0: number; y1: number; res: number; offset: number; scale: number; enc?: string }
export interface WorldInfo {
  baseElev: number; core: [number, number, number, number]; outer: [number, number, number, number];
  terrain: { core: GridInfo; outer: GridInfo }; trees: { file: string; count: number; core: number };
  surface?: { file: string; cols: number; rows: number; x0: number; y1: number; res: number; classes: string[] };
  visibility?: { file: string; size: [number, number, number]; min: [number, number, number]; max: [number, number, number] };
  [k: string]: unknown;
}

/** Undo the 2-D delta written by tools/geo/build_terrain.py (`enc: "delta2"`). */
export function decodeDelta2(buf: ArrayBuffer, cols: number, rows: number): Uint16Array {
  const b = new Uint8Array(buf), n = cols * rows, out = new Uint16Array(n);
  for (let r = 0, i = 0; r < rows; r++) {
    let run = 0;
    for (let c = 0; c < cols; c++, i++) {
      const z = b[i] | (b[i + n] << 8); run = (run + ((z >>> 1) ^ -(z & 1))) & 65535; // zigzag → delta along the row
      out[i] = r ? (out[i - cols] + run) & 65535 : run;
    }
  }
  return out;
}

export class HeightGrid {
  readonly data: Float32Array;
  constructor(readonly info: GridInfo, raw: Uint16Array) { this.data = new Float32Array(raw.length); for (let i = 0; i < raw.length; i++) this.data[i] = info.offset + raw[i] * info.scale; }
  contains(x: number, z: number): boolean { const i = this.info; return x >= i.x0 && x <= i.x0 + (i.cols - 1) * i.res && -z <= i.y1 && -z >= i.y1 - (i.rows - 1) * i.res; }
  /** Same triangle split as a grid mesh whose quads are cut from north-west to south-east, so feet touch the drawn surface exactly. */
  height(x: number, z: number): number {
    const { cols, rows, x0, y1, res } = this.info; let u = (x - x0) / res, v = (y1 + z) / res;
    u = Math.min(Math.max(u, 0), cols - 1.0001); v = Math.min(Math.max(v, 0), rows - 1.0001);
    const c = u | 0, r = v | 0, fx = u - c, fy = v - r, i = r * cols + c, d = this.data, a = d[i], e = d[i + cols + 1];
    return fx >= fy ? a + (d[i + 1] - a) * fx + (e - d[i + 1]) * fy : a + (d[i + cols] - a) * fy + (e - d[i + cols]) * fx;
  }
  /** Heights as an R32F texture; texel centres are the grid samples, row 0 = north. */
  texture(): THREE.DataTexture {
    const t = new THREE.DataTexture(this.data, this.info.cols, this.info.rows, THREE.RedFormat, THREE.FloatType); t.minFilter = t.magFilter = THREE.NearestFilter; t.needsUpdate = true; return t;
  }
}

/** The measured ground. Load once with `loadTerrain`, share everywhere. Coordinates are world units (X east, Y up, Z south). */
export class TerrainData {
  constructor(readonly world: WorldInfo, readonly core: HeightGrid, readonly outer: HeightGrid) {}
  height(x: number, z: number): number { return this.core.contains(x, z) ? this.core.height(x, z) : this.outer.height(x, z); }
  normal(x: number, z: number, out: THREE.Vector3): THREE.Vector3 {
    const e = 0.6; return out.set(this.height(x - e, z) - this.height(x + e, z), 2 * e, this.height(x, z - e) - this.height(x, z + e)).normalize();
  }
}

let cached: Promise<TerrainData> | null = null;
export function loadTerrain(assets: Pick<AssetLoader, 'json' | 'bytes'>): Promise<TerrainData> {
  return (cached ??= (async () => {
    const w = await assets.json<WorldInfo>('world/world.json');
    const [c, o] = await Promise.all([w.terrain.core, w.terrain.outer].map(async (g) => new HeightGrid(g, decodeDelta2(await assets.bytes(g.file), g.cols, g.rows))));
    return new TerrainData(w, c, o);
  })());
}
