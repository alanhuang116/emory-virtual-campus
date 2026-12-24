/** x, z of the point at the foot of a flight of steps, the way up, half the width, then for every tread where it begins (metres from the point) and how high it lies. */
type Flight = number[];

/** The step under a point: the way up, how far it is to the edge where it breaks off (below) and to the foot of the next one (above), metres, how high it lies, and how high the ramp there that the body walks on. */
export interface Tread { ux: number; uz: number; below: number; above: number; y: number; ramp: number }

/** Where the steps of the outdoor stairs lie. The body walks up the smooth ramp of the collision; the feet should stand on the treads one sees. Made by tools/characters/treads.mjs. */
export class Treads {
  private near: Flight[] = []; private x = 1e9; private z = 1e9;
  private constructor(private flights: Flight[]) {}
  /** Whatever the file holds, or nothing: without a list the feet stand on the ramp. */
  static from(d: unknown): Treads | null { const r = (d as { ramps?: unknown } | null)?.ramps, l = Array.isArray(r) ? r.filter((f): f is Flight => Array.isArray(f) && f.length >= 9 && f.length % 2 === 1 && f.every(Number.isFinite)) : []; return l.length ? new Treads(l) : null; }
  /** Height of the tread at a place, or `y`, the height of the ramp there, where no tread lies near it. */
  at(x: number, z: number, y: number, out?: Tread): number {
    if (!(Math.abs(x - this.x) + Math.abs(z - this.z) < 3)) {   // the flights within reach, looked up again every three metres
      this.x = x; this.z = z; this.near.length = 0; for (const f of this.flights) { const dx = f[0] - x, dz = f[1] - z, r = f[f.length - 2] + f[4] + 7; if (dx * dx + dz * dz < r * r) this.near.push(f); }
    }
    for (const f of this.near) {
      const dx = x - f[0], dz = z - f[1], s = dx * f[2] + dz * f[3]; if (s < 0 || s > f[f.length - 2] + 0.45 || Math.abs(dz * f[2] - dx * f[3]) > f[4] + 0.03) continue;
      let i = 5; while (i + 2 < f.length && s >= f[i + 2]) i += 2; const h = f[i + 1]; if (h > y - 0.36 && h < y + 0.24) { if (out) { out.ux = f[2]; out.uz = f[3]; out.y = h; out.ramp = y; out.below = i > 5 ? s - f[i] : 9; out.above = i + 2 < f.length ? f[i + 2] - s : 9; /* the last one of a flight whose end is not in the list */ } return h; }
    }
    return y;
  }
}
