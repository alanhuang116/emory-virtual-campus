import type { AssetLoader } from '../core/types.ts';
import TOWN from './places.json';

/** Cell of the canopy grid, and the ground it covers, in world metres. */
const CELL = 8, X0 = -900, Z0 = -1280, COLS = 250, ROWS = 260;
export interface Perch { x: number; y: number; z: number; far: number }
interface Line { w: number; p: number[][] }
const lines = (l: unknown): Line[] => (l as [number, number[][]][]).map(([w, p]) => ({ w, p }));
const ROADS = lines(TOWN.roads), CREEKS = lines(TOWN.creeks);

function nearest(l: Line[], x: number, z: number, reach: number): { d: number; w: number; x: number; z: number } {
  let best = { d: 1e6, w: 0, x: 0, z: 0 }, score = 1e9;
  for (const { w, p } of l) for (let i = 1; i < p.length; i++) {
    const [ax, az] = p[i - 1], [bx, bz] = p[i], dx = bx - ax, dz = bz - az, t = Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz || 1))), px = ax + dx * t, pz = az + dz * t, d = Math.hypot(px - x, pz - z), s = (d + reach) / w; if (s < score) { score = s; best = { d, w, x: px, z: pz }; }
  }
  return best;
}

/** What surrounds the listener: how much canopy, how far the streets and the creek, how many people one may expect. Looked up twice a second. */
export class Place {
  /** Canopy of leaves and of needles over and near the listener, 0–1, and within about 60 m. */
  leaf = 0; needle = 0; wide = 0;
  /** Sound of streets, creek and gathering places here, 0–1, and where it comes from. */
  road = 0; roadFar = 400; roadX = 0; roadZ = 0; creek = 0; creekX = 0; creekZ = 0; people = 0;
  private leaves = new Float32Array(COLS * ROWS); private needles = new Float32Array(COLS * ROWS); private head = new Int32Array(COLS * ROWS).fill(-1); private next = new Int32Array(0); private f = new Float32Array(0); private n = 0;

  /** Trees come from the same file as the wood itself, so birds sing in trees that are there. */
  async load(assets: AssetLoader): Promise<void> {
    const [info, b] = await Promise.all([assets.json<{ trees: { count: number } }>('world/world.json'), assets.bytes('world/trees.bin.gz')]), n = this.n = info.trees.count, f = this.f = new Float32Array(b, 0, n * 5), green = new Uint8Array(b, n * 20, n), next = this.next = new Int32Array(n);
    for (let i = 0; i < n; i++) {
      const c = Math.floor((f[i] - X0) / CELL), r = Math.floor((f[n + i] - Z0) / CELL); if (c < 0 || r < 0 || c >= COLS || r >= ROWS) continue; const k = r * COLS + c, a = (Math.PI * f[4 * n + i] ** 2) / (CELL * CELL), e = green[i] / 255; this.leaves[k] += a * (1 - e); this.needles[k] += a * e;
      if (f[3 * n + i] > 7) { next[i] = this.head[k]; this.head[k] = i; }
    }
  }

  update(x: number, z: number): void {
    const c0 = Math.floor((x - X0) / CELL), r0 = Math.floor((z - Z0) / CELL); let l = 0, e = 0, w = 0, L = 0, W = 0;
    for (let r = -7; r <= 7; r++) for (let c = -7; c <= 7; c++) {
      const k = (r0 + r) * COLS + c0 + c, d2 = (r * r + c * c) * CELL * CELL, near = Math.exp(-d2 / 260), far = Math.exp(-d2 / 2200); w += near; W += far; if (c0 + c < 0 || r0 + r < 0 || c0 + c >= COLS || r0 + r >= ROWS) continue; const a = this.leaves[k], b = this.needles[k]; l += near * a; e += near * b; L += far * (a + b);
    }
    this.leaf = 1 - Math.exp(-l / w); this.needle = 1 - Math.exp(-e / w); this.wide = 1 - Math.exp(-L / W);
    const road = nearest(ROADS, x, z, 14); this.roadFar = road.d; this.road = Math.sqrt(road.w) * Math.sqrt(12 / (road.d + 12)); this.roadX = road.x; this.roadZ = road.z; const c = nearest(CREEKS, x, z, 4); this.creek = c.d < 70 ? (5 / (c.d + 5)) ** 1.2 * Math.min(1, (70 - c.d) / 25) : 0; this.creekX = c.x; this.creekZ = c.z;
    let p = 0; for (const [px, pz, rad, busy] of TOWN.people) p += busy * Math.exp(-((Math.hypot(px - x, pz - z) / (rad * 1.5)) ** 2)); this.people = Math.min(1, p);
  }

  /** A tree to sing from, between `min` and `max` metres away. */
  perch(x: number, z: number, min: number, max: number, random: () => number): Perch | null {
    for (let i = 0; i < 18; i++) {
      const a = random() * Math.PI * 2, d = min + (max - min) * Math.sqrt(random()), c = Math.floor((x + Math.cos(a) * d - X0) / CELL), r = Math.floor((z + Math.sin(a) * d - Z0) / CELL); if (c < 0 || r < 0 || c >= COLS || r >= ROWS) continue; let t = this.head[r * COLS + c]; if (t < 0) continue;
      for (let k = Math.floor(random() * 4); k > 0 && this.next[t] >= 0; k--) t = this.next[t]; const n = this.n, h = this.f[3 * n + t]; return { x: this.f[t], y: this.f[2 * n + t] + h * (0.5 + 0.35 * random()), z: this.f[n + t], far: d };
    }
    return null;
  }
}
