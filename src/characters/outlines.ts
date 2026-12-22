import { CELL } from './walkGraph.ts';

/** What the map knows about buildings: their outer walls, metres east and north. */
export interface MapFile { buildings: { ring: [number, number][] }[] }

/** The ground plans of all buildings: people sit on the grass, not on the floor of a house that has no floor of its own in the ground's data. */
export class Outlines {
  private cells = new Map<number, Float32Array[]>();
  constructor(map: MapFile | null) {
    for (const { ring } of map?.buildings ?? []) {
      const p = new Float32Array(ring.length * 2); let x0 = 1e9, x1 = -1e9, z0 = 1e9, z1 = -1e9; ring.forEach(([x, north], i) => { const z = -north; p[i * 2] = x; p[i * 2 + 1] = z; x0 = Math.min(x0, x); x1 = Math.max(x1, x); z0 = Math.min(z0, z); z1 = Math.max(z1, z); });
      for (let i = Math.floor((x0 - 3) / CELL); i <= Math.floor((x1 + 3) / CELL); i++) for (let j = Math.floor((z0 - 3) / CELL); j <= Math.floor((z1 + 3) / CELL); j++) { const k = i * 65536 + j, l = this.cells.get(k); if (l) l.push(p); else this.cells.set(k, [p]); }
    }
  }
  /** Inside a building, or closer than `margin` (up to 3 m) to one. */
  inside(x: number, z: number, margin = 0): boolean {
    const l = this.cells.get(Math.floor(x / CELL) * 65536 + Math.floor(z / CELL)); if (!l) return false; const m = margin * margin;
    for (const p of l) {
      let odd = false; for (let i = 0, j = p.length - 2; i < p.length; j = i, i += 2) {
        const ax = p[i], az = p[i + 1], bx = p[j], bz = p[j + 1]; if (az > z !== bz > z && x < ((bx - ax) * (z - az)) / (bz - az) + ax) odd = !odd; if (m <= 0) continue;
        const ex = bx - ax, ez = bz - az, t = Math.min(1, Math.max(0, ((x - ax) * ex + (z - az) * ez) / (ex * ex + ez * ez || 1))); if ((ax + ex * t - x) ** 2 + (az + ez * t - z) ** 2 < m) return true;
      }
      if (odd) return true;
    }
    return false;
  }
}
