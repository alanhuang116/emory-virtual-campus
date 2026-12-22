import * as THREE from 'three';
import type { WorldQuery } from '../core/types.ts';
import { STEP } from '../world/query.ts';
import { HEIGHT } from './motor.ts';

const FALL = new THREE.Vector3(0, -1, 0);

/** Metres: a cell of the little map, how many of them there are each way, and what a body needs. */
const CELL = 0.4, N = 128, BODY = 0.3;
/** How far a wall may push him aside without stopping him, and how deep he steps down on his way. */
const SLIDE = 0.16, DOWN = 0.75;
const FREE = 1, HOP = 2, SHUT = 3;

/**
 * Finds the way on foot round whatever stands on the straight line: chains along a lawn, a hedge, the corner of a house that the map of the footpaths cuts off. It feels its way over
 * a map of cells that is filled in only where it looks, a few hundred cells a frame, so nobody notices the thinking. What reaches no higher than the hip and has the ground behind it
 * is hopped over when the way round would be much longer.
 */
export class Scout {
  private x0 = 0; private z0 = 0; private y = new Float32Array(N * N); private kind = new Uint8Array(N * N); private g = new Float32Array(N * N); private from = new Int32Array(N * N); private done = new Uint8Array(N * N); /** Where the walls push a body that stands in the cell. */ private px = new Float32Array(N * N); private pz = new Float32Array(N * N); private ox = 0; private oz = 0;
  private heap = new Int32Array(N * N * 2); private val = new Float32Array(N * N * 2); private n = 0; private goal = { x: 0, z: 0 }; private start = 0; private end = -1; private q = new THREE.Vector3(); /** Cells looked at since the search began. */ looked = 0;
  /** Nothing asked, still thinking, found, no way. */ state: 'idle' | 'busy' | 'found' | 'none' = 'idle'; /** Corners of the way, x and z in turn, the first after the start. */ readonly way: number[] = []; /** The way leads over something low. */ hops = false;
  /** `area`: where the modelled campus ends. */
  constructor(private world: WorldQuery, private area: { readonly bounds: readonly [number, number, number, number] } | null = null) {}

  /** What stands at a point for feet that come from the height `y`: leaves the height of the floor in `q.y`, and the push of the walls in `ox`, `oz`. */
  private feel(x: number, z: number, y: number): number {
    const { world, q } = this, b = this.area?.bounds, f = world.floorHeight(x, z, y + STEP + 0.35); q.set(x, f, z); this.ox = this.oz = 0; if (f > y + STEP || f < y - DOWN || (b && (x < b[0] || z < b[1] || x > b[2] || z > b[3]))) return SHUT; if (world.surfaceAt(x, z) === 'water' && f - world.groundHeight(x, z) < 0.3) return SHUT;
    world.resolveCapsule(q, BODY, HEIGHT); const ox = this.ox = q.x - x, oz = this.oz = q.z - z; if (Math.hypot(ox, oz) <= SLIDE) { const h = world.raycast(q.set(x, f + STEP, z), FALL, STEP - 0.3); q.y = f; return h ? HOP : FREE; } // a seat or a low wall stops the feet
    q.set(x, f + 0.42, z); world.resolveCapsule(q, BODY, HEIGHT - 0.42); const low = Math.hypot(q.x - x, q.z - z) <= SLIDE; q.y = f; return low ? HOP : SHUT;
  }
  /** From one place to the next, does he go through a wall too thin to stand in? In front of it he is pushed back, behind it forward; whoever only walks along it, toward it or away from it is not. */
  private through(ax: number, az: number, bx: number, bz: number, ux: number, uz: number): boolean { const a = ax * ux + az * uz, b = bx * ux + bz * uz; return (b > 0.015 && a < b) || (a < -0.015 && b > a); }
  /** Can one stand there and pass on foot? */
  open(x: number, z: number, y: number): boolean { return this.feel(x, z, y) === FREE; }
  /** Metres one can walk straight ahead before something is in the way, at most `max`; Infinity when it is free all along. */
  clear(x: number, y: number, z: number, tx: number, tz: number, max = 30): number {
    const dx = tx - x, dz = tz - z, l = Math.hypot(dx, dz), m = Math.min(l, max), n = Math.ceil(m / 0.35), ux = dx / l, uz = dz / l; let ax = 0, az = 0; for (let i = 1; i <= n; i++) { const s = (m * i) / n; if (this.feel(x + ux * s, z + uz * s, y) !== FREE || this.through(ax, az, this.ox, this.oz, ux, uz)) return l - s < 0.35 ? Infinity : s; y = this.q.y; ax = this.ox; az = this.oz; } return Infinity;
  }
  /** Begins to look for a way; `work` goes on with it. */
  ask(x: number, y: number, z: number, tx: number, tz: number): void {
    this.x0 = (x + tx) / 2 - (N * CELL) / 2; this.z0 = (z + tz) / 2 - (N * CELL) / 2; this.kind.fill(0); this.done.fill(0); this.g.fill(1e9); this.n = 0; this.looked = 0; this.way.length = 0; this.hops = false; this.goal.x = tx; this.goal.z = tz; this.end = -1; const i = this.cell(x, z); if (i < 0 || this.cell(tx, tz) < 0) { this.state = 'none'; return; }
    this.start = i; this.px[i] = this.pz[i] = 0; this.kind[i] = FREE; this.y[i] = y; this.g[i] = 0; this.from[i] = -1; this.push(i, 0); this.state = 'busy';
  }
  private cell(x: number, z: number): number { const i = Math.floor((x - this.x0) / CELL), j = Math.floor((z - this.z0) / CELL); return i < 1 || j < 1 || i >= N - 1 || j >= N - 1 ? -1 : j * N + i; }
  private cx(i: number): number { return this.x0 + ((i % N) + 0.5) * CELL; }
  private cz(i: number): number { return this.z0 + (Math.floor(i / N) + 0.5) * CELL; }
  private push(c: number, v: number): void { const { heap: h, val: w } = this; let i = this.n++; while (i) { const p = (i - 1) >> 1; if (w[p] <= v) break; h[i] = h[p]; w[i] = w[p]; i = p; } h[i] = c; w[i] = v; }
  private pop(): number { const { heap: h, val: w } = this, r = h[0], n = --this.n, c = h[n], v = w[n]; let i = 0; for (;;) { let k = 2 * i + 1; if (k >= n) break; if (k + 1 < n && w[k + 1] < w[k]) k++; if (w[k] >= v) break; h[i] = h[k]; w[i] = w[k]; i = k; } h[i] = c; w[i] = v; return r; }

  /** Looks at so many cells more. */
  work(cells: number): void {
    if (this.state !== 'busy') return; const { goal, kind, g, y, done, from, px, pz } = this, stop = this.looked + cells;
    while (this.looked < stop) {
      if (!this.n || this.looked > 9000) { this.state = 'none'; return; } const c = this.pop(); if (done[c]) continue; done[c] = 1; const x = this.cx(c), z = this.cz(c); if (Math.hypot(x - goal.x, z - goal.z) < 0.5 && kind[c] === FREE) { this.end = c; this.trace(); return; }
      const ci = c % N, cj = Math.floor(c / N); if (ci < 1 || cj < 1 || ci >= N - 1 || cj >= N - 1) continue;
      for (let k = 0; k < 8; k++) {
        const dx = NX[k], dz = NZ[k], o = c + dz * N + dx; if (done[o]) continue; if (!kind[o]) this.look(o, y[c]); else if (Math.abs(y[o] - y[c]) > STEP + 0.02 && y[o] > y[c]) continue; if (kind[o] === SHUT) continue;
        if (dx && dz && (kind[c + dx] === SHUT || kind[c + dz * N] === SHUT)) continue; const e = dx && dz ? 0.7071 : 1; // not through the gap between two corners
        if (kind[o] === FREE && kind[c] === FREE && this.through(px[c], pz[c], px[o], pz[o], dx * e, dz * e)) continue;
        const v = g[c] + (dx && dz ? 1.414 : 1) * CELL * (kind[o] === HOP ? 5 : 1) + (kind[o] === HOP && kind[c] !== HOP ? 2.5 : 0); if (v < g[o] - 1e-5) { g[o] = v; from[o] = c; this.push(o, v + 1.05 * Math.hypot(this.cx(o) - goal.x, this.cz(o) - goal.z)); }
      }
    }
  }
  private look(c: number, y: number): void { this.kind[c] = this.feel(this.cx(c), this.cz(c), y); this.y[c] = this.q.y; this.px[c] = this.ox; this.pz[c] = this.oz; this.looked++; }
  /** From the cells to a few corners: from each one as far as the line stays free. */
  private trace(): void {
    const { from, kind, way } = this, l: number[] = []; for (let c = this.end; c >= 0; c = from[c]) l.push(c); l.reverse(); let i = 0; while (i < l.length - 1) { let j = i + 1; if (kind[l[j]] === HOP) { while (j < l.length - 1 && kind[l[j]] === HOP) j++; this.hops = true; } else for (let k = Math.min(l.length - 1, i + 60); k > j; k--) if (this.straight(l[i], l[k])) { j = k; break; } way.push(this.cx(l[j]), this.cz(l[j])); i = j; }
    this.state = 'found';
  }
  private straight(a: number, b: number): boolean { const ax = this.cx(a), az = this.cz(a), dx = this.cx(b) - ax, dz = this.cz(b) - az, l = Math.hypot(dx, dz), n = Math.ceil(l / 0.2); const { y, px, pz } = this; let o = a; for (let i = 1; i <= n; i++) { const x = ax + (dx * i) / n, z = az + (dz * i) / n, c = this.cell(x, z); if (c === o) continue; if (c < 0) return false; if (!this.kind[c]) this.look(c, y[o]); if (this.kind[c] !== FREE || Math.abs(y[c] - y[o]) > STEP || this.through(px[o], pz[o], px[c], pz[c], dx / l, dz / l)) return false; o = c; } return true; }
}
const NX = [1, -1, 0, 0, 1, 1, -1, -1], NZ = [0, 0, 1, -1, 1, -1, 1, -1];
