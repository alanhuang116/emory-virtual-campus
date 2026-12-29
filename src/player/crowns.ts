import type * as THREE from 'three';
import type { WorldQuery } from '../core/types.ts';
import type { Forest } from '../world/vegetation/woods.ts';
import { smooth } from './motor.ts';

const CELL = 16, X0 = -640, Z0 = -976, NX = 92, NZ = 92, /** Crowns are taken a little smaller than they are: a few leaves at the edge hide nobody. */ SMALL = 0.92, /** Where they are widest: so far up from the first leaves to the top. */ WIDE = 0.4, /** Metres. */ HANG = 0.75;
const column = (x: number): number => Math.min(NX - 1, Math.max(0, Math.floor((x - X0) / CELL))), row = (z: number): number => Math.min(NZ - 1, Math.max(0, Math.floor((z - Z0) / CELL)));

/** The crowns a lens on its boom could get into: each is an egg that begins with its leaves and is widest below the middle. A dogwood or a magnolia has leaves at the height of the eyes, an oak only where somebody looks down from high up. */
export class Crowns {
  /** Trees by the square their trunk stands in: where those of a square begin, and their numbers. */ private first = new Int32Array(NX * NZ + 1); private list: Int32Array; /** The ground under each, asked for when somebody comes near. */ private y: Float32Array;
  constructor(private f: Forest, private world: WorldQuery) {
    const { first } = this, n = f.core, at = new Uint16Array(n); this.y = new Float32Array(n).fill(NaN); this.list = new Int32Array(n); for (let i = 0; i < n; i++) first[(at[i] = row(f.z[i]) * NX + column(f.x[i])) + 1]++;
    for (let c = 0; c < NX * NZ; c++) first[c + 1] += first[c]; for (let i = n - 1; i >= 0; i--) this.list[--first[at[i] + 1]] = i; first.copyWithin(0, 1); first[NX * NZ] = n;
  }
  /** Whether a point is among the leaves of a tree. They hang lower than where the crown begins, those of a magnolia or a holly most of all, and at its edge they are higher again. */
  among(x: number, y: number, z: number): boolean {
    const { f, list, first } = this, i0 = column(x - CELL), i1 = column(x + CELL), j0 = row(z - CELL), j1 = row(z + CELL);
    for (let j = j0; j <= j1; j++) for (let q = first[j * NX + i0], e = first[j * NX + i1 + 1]; q < e; q++) { const i = list[q], r = f.r[i], dx = (x - f.x[i]) / r, dz = (z - f.z[i]) / r, e = dx * dx + dz * dz; if (e >= 1) continue; const low = (f.base[i] / 255) * f.h[i], up = y - this.foot(i); if (up < f.h[i] && up > low - (f.green[i] ? 2 : 1) * HANG + (f.h[i] - low) * 0.2 * e * Math.sqrt(e)) return true; }
    return false;
  }
  /** How deep a ball lies in the crowns round it, and which way is out of them (`n`): 0 where there are no leaves. For whatever flies. */
  out(p: THREE.Vector3, ball: number, n: THREE.Vector3): number {
    const { f, list, first } = this, i0 = column(p.x - CELL), i1 = column(p.x + CELL), j0 = row(p.z - CELL), j1 = row(p.z + CELL); let deep = 0; n.set(0, 0, 0);
    for (let j = j0; j <= j1; j++) for (let q = first[j * NX + i0], e = first[j * NX + i1 + 1]; q < e; q++) {
      const i = list[q], R = f.r[i] * SMALL + ball, dx = p.x - f.x[i], dz = p.z - f.z[i]; if (dx * dx + dz * dz >= R * R) continue; const low = (f.base[i] / 255) * f.h[i], all = f.h[i] - low, dy = p.y - this.foot(i) - low - all * WIDE, H = Math.max(0.3, all * (dy < 0 ? WIDE : 1 - WIDE)) + ball, d = (dx * dx + dz * dz) / (R * R) + (dy * dy) / (H * H); if (d >= 1) continue;
      const gx = dx / (R * R), gy = dy / (H * H), gz = dz / (R * R), g = Math.max(1e-4, Math.hypot(gx, gy, gz)), far = Math.min(3, (1 - d) / (2 * g)); n.x += (gx / g) * far; n.y += (gy / g) * far; n.z += (gz / g) * far; if (far > deep) deep = far;
    }
    const l = n.length(); if (l < 1e-5) { if (deep > 0) n.set(0, 1, 0); return deep; } n.multiplyScalar(1 / l); return deep;
  }
  /** The highest leaf over this place; −Infinity where there is none. */
  top(x: number, z: number): number {
    const { f, list, first } = this, i0 = column(x - CELL), i1 = column(x + CELL), j0 = row(z - CELL), j1 = row(z + CELL); let y = -Infinity;
    for (let j = j0; j <= j1; j++) for (let q = first[j * NX + i0], e = first[j * NX + i1 + 1]; q < e; q++) { const i = list[q], dx = (x - f.x[i]) / f.r[i], dz = (z - f.z[i]) / f.r[i], d = dx * dx + dz * dz; if (d < 1) { const low = (f.base[i] / 255) * f.h[i]; y = Math.max(y, this.foot(i) + low + (f.h[i] - low) * (WIDE + (1 - WIDE) * Math.sqrt(1 - d))); } }
    return y;
  }
  private foot(i: number): number { const { f, y } = this; if (y[i] !== y[i]) y[i] = this.world.groundHeight(f.x[i], f.z[i]) + (f.lift.get(i) ?? 0); return y[i]; }
  /** How far the boom may reach from `o` along `d`, `max` metres at most, before leaves hide what it looks at. Whoever stands among leaves himself sees them as he must. */
  free(o: THREE.Vector3, d: THREE.Vector3, max: number): number {
    const { f, y, list, first } = this, i0 = column(o.x - CELL), i1 = column(o.x + CELL), j0 = row(o.z - CELL), j1 = row(o.z + CELL); let best = max;
    for (let j = j0; j <= j1; j++) for (let q = first[j * NX + i0], e = first[j * NX + i1 + 1]; q < e; q++) {
      const i = list[q], r = f.r[i] * SMALL, x = o.x - f.x[i], z = o.z - f.z[i], far = r + max; if (x * x + z * z > far * far) continue; this.foot(i);
      const low = (f.base[i] / 255) * f.h[i], half = Math.max(0.2, (f.h[i] - low) * WIDE), h = half * SMALL, dx = x / r, dy = (o.y - y[i] - low - half) / h, dz = z / r, ux = d.x / r, uy = d.y / h, uz = d.z / r, A = ux * ux + uy * uy + uz * uz, B = dx * ux + dy * uy + dz * uz, C = dx * dx + dy * dy + dz * dz - 1, D = B * B - A * C; if (C <= 0 || D <= 0 || B >= 0) continue;
      const s = Math.sqrt(D), t = (-B - s) / A; if (t < max) best = Math.min(best, max + (Math.max(0.9, t - 0.35) - max) * smooth(0.03, 0.4, Math.min(max, (-B + s) / A) - t)); // a thin veil is let through, and the rule never comes on with a jerk
    }
    return best;
  }
}
