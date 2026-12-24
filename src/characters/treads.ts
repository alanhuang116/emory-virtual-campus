/** x, z of the point at the foot of a flight of steps, the way up, half the width, then for every tread where it begins (metres from the point) and how high it lies. */
type Flight = number[];

/** The step under a point: the way up, how far it is to the edge where it breaks off (below) and to the foot of the next one (above), metres, how high it lies, and how high the ramp there that the body walks on. */
export interface Tread { ux: number; uz: number; below: number; above: number; y: number; ramp: number }
/** A flight of steps on somebody's way: metres until they are on it (0: they are), how many steps it has, how deep these are, metres, and how much they rise per metre for whoever goes that way. */
export interface Ahead { way: number; steps: number; deep: number; grade: number }

/** Side of a square of the map in which the flights are looked up, metres. */
const CELL = 5, cell = (x: number, z: number): number => (Math.floor(x / CELL) + 2048) * 4096 + Math.floor(z / CELL) + 2048;

/** Where the steps of the outdoor stairs lie. The body walks up the smooth ramp of the collision; the feet should stand on the treads one sees. Made by tools/characters/treads.mjs. */
export class Treads {
  private cells = new Map<number, Flight[]>();
  private constructor(flights: Flight[]) {
    for (const f of flights) {   // with a margin, so that whoever comes towards the steps finds them
      const side = f[4] + 0.4, end = f[f.length - 2] + 2.1; let x0 = 1e9, x1 = -1e9, z0 = 1e9, z1 = -1e9; for (const s of [-1.6, end]) for (const t of [-side, side]) { const x = f[0] + f[2] * s - f[3] * t, z = f[1] + f[3] * s + f[2] * t; x0 = Math.min(x0, x); x1 = Math.max(x1, x); z0 = Math.min(z0, z); z1 = Math.max(z1, z); }
      for (let x = Math.floor(x0 / CELL); x <= Math.floor(x1 / CELL); x++) for (let z = Math.floor(z0 / CELL); z <= Math.floor(z1 / CELL); z++) { const c = (x + 2048) * 4096 + z + 2048, l = this.cells.get(c); if (l) l.push(f); else this.cells.set(c, [f]); }
    }
  }
  /** Whatever the file holds, or nothing: without a list the feet stand on the ramp. */
  static from(d: unknown): Treads | null { const r = (d as { ramps?: unknown } | null)?.ramps, l = Array.isArray(r) ? r.filter((f): f is Flight => Array.isArray(f) && f.length >= 9 && f.length % 2 === 1 && f.every(Number.isFinite)) : []; return l.length ? new Treads(l) : null; }
  /** Height of the tread at a place, or `y`, the height of the ramp there, where no tread lies near it. */
  at(x: number, z: number, y: number, out?: Tread): number {
    const near = this.cells.get(cell(x, z)); if (near) for (const f of near) {
      const dx = x - f[0], dz = z - f[1], s = dx * f[2] + dz * f[3]; if (s < 0 || s > f[f.length - 2] + 0.45 || Math.abs(dz * f[2] - dx * f[3]) > f[4] + 0.03) continue;
      let i = 5; while (i + 2 < f.length && s >= f[i + 2]) i += 2; const h = f[i + 1]; if (h > y - 0.36 && h < y + 0.24) { if (out) { out.ux = f[2]; out.uz = f[3]; out.y = h; out.ramp = y; out.below = i > 5 ? s - f[i] : 9; out.above = i + 2 < f.length ? f[i + 2] - s : 9; /* the last one of a flight whose end is not in the list */ } return h; }
    }
    return y;
  }
  /** Somebody at x, z on the ground at height y goes in the direction ux, uz (a unit long): are they on steps, or will they be within `far` metres (at most 1.5)? */
  ahead(x: number, z: number, y: number, ux: number, uz: number, far: number, out: Ahead): boolean {
    const near = this.cells.get(cell(x, z)); if (!near) return false; let way = 1e9;
    for (const f of near) {
      const dx = x - f[0], dz = z - f[1], s = dx * f[2] + dz * f[3], t = dz * f[2] - dx * f[3], up = ux * f[2] + uz * f[3], end = f[f.length - 2], w = s < 0 ? (up > 0.2 ? -s / up : 1e9) : s > end ? (up < -0.2 ? (end - s) / up : 1e9) : 0; if (w > far || w >= way || Math.abs(t + (uz * f[2] - ux * f[3]) * w) > f[4] + 0.25) continue;
      let n = 5; while (n + 3 < f.length && f[n + 3] !== 99) n += 2; const steps = (n - 5) / 2, rise = f[n + 1] - f[6]; if (steps < 1 || Math.abs(y - (f[6] + (rise * Math.max(0, Math.min(end, s))) / Math.max(0.3, end))) > 0.8) continue;
      way = w; out.way = w; out.steps = steps; out.deep = steps > 1 ? (f[n] - f[7]) / (steps - 1) : 9; out.grade = steps > 1 ? (up * (rise / steps)) / Math.max(0.15, out.deep) : 0;
    }
    return way < 1e9;
  }
}
