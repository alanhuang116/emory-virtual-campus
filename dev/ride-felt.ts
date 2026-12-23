// The ground as a body feels it: every half metre the surfaces that carry, storey by storey, where somebody stands there who is pushed out of the walls, and whether he gets from one place to the next.
// Used by the checks of the real campus (ride-real.ts) and by the tool that closes the holes in houses (ride-seal.ts). A place is felt when it is first asked for.
import * as THREE from 'three';
import type { WorldQuery } from '../src/core/types.ts';
import { HEIGHT, RADIUS } from '../src/player/motor.ts';
import type { Shells } from './ride-shell.ts';

/** Metres between two places, and what a visitor climbs. */
export const S = 0.5, CLIMB = 1.3;
export const FALL = new THREE.Vector3(0, -1, 0), UP = new THREE.Vector3(0, 1, 0);
/** Enclosed by a house so far that he is inside, and so little that he is outside. */ const IN = 0.6, OUT = 0.4;
const SIDES = [[1, 0], [-1, 0], [0, 1], [0, -1]] as const;

/** Every place has a number: the square times the storeys, plus the storey. The lowest floor is the first, the highest within 16 m of the ground the second, those between them follow from above. */
export class Felt {
  readonly W: number; readonly H: number; readonly N: number;
  /** Height of the floor. */ readonly Y: Float32Array;
  /** x and z of a body that stands here. */ readonly P: Float32Array;
  /** 0 free, 1 pushed aside by something, 2 no place to stand, 3 not felt yet. */ readonly F: Uint8Array;
  /** 1 where the walls only seem to enclose somebody: an open yard, a nook, the ground before a door. */ readonly free: Uint8Array;
  private turn: Float32Array; private q = new THREE.Vector3(); private o = new THREE.Vector3(); private d = new THREE.Vector3(); private ys: number[] = []; private shells: Shells;

  constructor(public world: WorldQuery, shells: Shells, readonly x0: number, readonly z0: number, x1: number, z1: number, readonly M = 2) {
    this.W = Math.floor((x1 - x0) / S); this.H = Math.floor((z1 - z0) / S); this.N = this.W * this.H; const n = this.N * M; this.Y = new Float32Array(n).fill(NaN); this.P = new Float32Array(n * 2); this.F = new Uint8Array(n).fill(3); this.turn = new Float32Array(n).fill(NaN); this.free = new Uint8Array(n); this.shells = shells.near(x0, z0, x1, z1);
  }
  x(c: number): number { return this.x0 + (c % this.W) * S; }
  z(c: number): number { return this.z0 + Math.floor(c / this.W) * S; }
  /** Number of the square, or −1 outside. */
  at(x: number, z: number): number { const i = Math.round((x - this.x0) / S), j = Math.round((z - this.z0) / S); return i < 0 || j < 0 || i >= this.W || j >= this.H ? -1 : j * this.W + i; }
  edge(c: number): boolean { const i = c % this.W, j = (c - i) / this.W; return !i || !j || i === this.W - 1 || j === this.H - 1; }
  /** The square on one of the four sides, or −1. */
  next(c: number, s: number): number { const i = c % this.W, j = (c - i) / this.W, u = i + SIDES[s][0], v = j + SIDES[s][1]; return u < 0 || v < 0 || u >= this.W || v >= this.H ? -1 : v * this.W + u; }
  /** Does somebody stand here? */
  ok(k: number): boolean { if (this.F[k] === 3) this.feel(Math.floor(k / this.M)); return this.F[k] < 2; }
  /** The place under a body, or −1. */
  under(p: THREE.Vector3): number { const c = this.at(p.x, p.z); if (c >= 0) for (let k = c * this.M; k < (c + 1) * this.M; k++) if (this.ok(k) && Math.abs(this.Y[k] - p.y) < 0.7) return k; return -1; }
  /** Something has been built or taken away here: feel it again. */
  forget(x0: number, z0: number, x1: number, z1: number): void { for (let z = z0; z <= z1 + S; z += S) for (let x = x0; x <= x1 + S; x += S) { const c = this.at(x, z); if (c >= 0) for (let k = c * this.M; k < (c + 1) * this.M; k++) { this.F[k] = 3; this.turn[k] = NaN; } } }

  private feel(c: number): void {
    const { world, M, Y, P, F, q, o, ys } = this, x = this.x(c), z = this.z(c), g = world.groundHeight(x, z); let n = 0; ys.length = 0; F.fill(2, c * M, (c + 1) * M);
    for (let y = g + 16; ys.length < 12; ) { const h = world.raycast(o.set(x, y, z), FALL, y - g); if (!h || h.point.y <= g) break; if (!ys.length || ys[ys.length - 1] - h.point.y > 0.3) ys.push(h.point.y); y = h.point.y - 0.05; } if (!ys.length || ys[ys.length - 1] - g > 0.3) ys.push(g);
    const put = (i: number): void => {
      const y = ys[i]; if (y === undefined || n >= M || (i > 0 && ys[i - 1] - y < 1.7)) return; if (y === g && world.surfaceAt(x, z) === 'water') return; // no head room, or a pond
      q.set(x, y, z); world.resolveCapsule(q, RADIUS, HEIGHT); const push = Math.hypot(q.x - x, q.z - z), k = c * M + n; if (push > 0.45 || (Math.abs(world.floorHeight(q.x, q.z, y + 0.45) - y) > 0.45 && !world.raycast(o.set(q.x, y + 0.4, q.z), FALL, 0.8))) return; Y[k] = y; P[k * 2] = q.x; P[k * 2 + 1] = q.z; F[k] = push > 0.004 ? 1 : 0; n++;
    };
    put(ys.length - 1); for (let i = 0; i < ys.length - 1; i++) put(i);
  }
  /** Height of what is over his head here, or Infinity. */
  ceiling(k: number): number { const h = this.world.raycast(this.o.set(this.P[k * 2], this.Y[k] + 0.5, this.P[k * 2 + 1]), UP, 5); return h ? h.point.y : Infinity; }
  /** Is there room for a body whose feet are at this height? */
  room(x: number, y: number, z: number, r: number): boolean { const q = this.q.set(x, y, z); this.world.resolveCapsule(q, RADIUS, HEIGHT); return Math.hypot(q.x - x, q.z - z) < r; }
  /** Does he get from one place to the next? Only a wall beside which one of the two is pushed away can lie between them. */
  pass(a: number, b: number, most = CLIMB): boolean {
    if (!this.ok(b)) return false; const { world, Y, P, F, q, o, d } = this, ya = Y[a], yb = Y[b], dy = yb - ya; if (!(dy <= most)) return false; const xa = P[a * 2], za = P[a * 2 + 1], xb = P[b * 2], zb = P[b * 2 + 1], dx = xb - xa, dz = zb - za, w = Math.hypot(dx, dz);
    if ((F[a] || F[b]) && w > 0.02) {
      d.set(dx / w, 0, dz / w); if (dy > 0.45) { if (world.raycast(o.set(xa, yb + 0.5, za), d, w)) return false; } else {
        const t = world.raycast(o.set(xa, ya + 0.5, za), d, w); if (t) { if (t.surface === 'wood') return false; if (world.raycast(o.set(xa, ya + 0.95, za), d, w)) { if (world.raycast(o.set(xa, ya + 1.78, za), d, w)) return false; const top = world.raycast(o.set(xa + d.x * (t.distance + 0.2), ya + 1.32, za + d.z * (t.distance + 0.2)), FALL, 1.28); if (!top || top.normal.y < 0.8) return false; } }
      }
    }
    if (dy < -0.45) { q.set(xb, ya, zb); world.resolveCapsule(q, RADIUS, HEIGHT); if (Math.hypot(q.x - xb, q.z - zb) > 0.4 || world.raycast(o.set(q.x, ya + 0.45, q.z), FALL, 0.15 - dy)) return false; return true; } // a wall may push him aside while he falls
    if (dy > 0.45 && !this.room(xa, yb, za, 0.3)) return false; return !(F[a] || F[b] || Math.abs(dy) > 0.45) || this.room((xa + xb) / 2, Math.max(ya, yb), (za + zb) / 2, 0.2);
  }
  /** How far the walls of a house enclose this place: 1 inside, 0 outside, half in a hole of the wall (ride-shell.ts). */
  shut(k: number): number { const { turn, P, Y } = this; if (this.free[k]) return 0; if (turn[k] !== turn[k]) turn[k] = this.around(P[k * 2], Y[k], P[k * 2 + 1]); return turn[k]; }
  /** The same for a body anywhere. */
  around(x: number, y: number, z: number): number { return this.shells.at(x, y, z); }
  inside(k: number): boolean { return this.shut(k) > IN; }
  outside(k: number): boolean { return this.shut(k) < OUT; }
}
