import { rotate, type Limbs, type Side } from './limbs.ts';
import type { Pose } from './pose.ts';

const clamp = (x: number, a: number, b: number) => (x < a ? a : x > b ? b : x), soft = (a: number, b: number, x: number) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
/** Where a body stands: feet, direction (0 = +Z, left positive), size. */
export interface Stand { x: number; y: number; z: number; yaw: number; scale: number }
/** Height of whatever one can stand on at x, z, searched from a little above y. */
export type Ground = (x: number, z: number, y: number) => number;
const SIDES: Side[] = ['left', 'right'], V = new Float32Array(3), H = new Float32Array(3), B = new Float32Array(3), Q = new Float32Array(4), ANK = new Float32Array(6), OFF = new Float32Array(2), SUP = new Float32Array(2), TILT = new Float32Array(2);

/**
 * Feet on uneven ground.  Clips are walked on a flat floor; here every foot is moved up or down to the ground that is really under it,
 * the shoe takes the slope, and the hips sink as far as the lower foot needs.  Heights are followed in the world, so a planted foot does not swim.
 */
export class Feet {
  private h = new Float32Array(2); private tilt = new Float32Array(2); private drop = 0; private w = -1; private fresh = true; private at = new Float32Array(12).fill(1e9);
  reset(): void { this.fresh = true; }
  /** One look at the ground, or the last one if the point has hardly moved. */
  private look(k: number, x: number, z: number, y: number, g: Ground): number { const c = this.at, o = k * 3; if (Math.abs(c[o] - x) + Math.abs(c[o + 1] - z) < 0.02) return c[o + 2]; c[o] = x; c[o + 1] = z; return (c[o + 2] = g(x, z, y + 0.55)); }

  /** `p` has been solved into `l.sk`. `on`: 1 while the feet carry the body, 0 in the air, on a seat, on a bicycle. dt = 0 repeats the last answer. */
  apply(p: Pose, l: Limbs, s: Stand, g: Ground, on: number, speed: number, dt: number): void {
    if (this.w < 0) this.w = on; else this.w += (on - this.w) * (1 - Math.exp(-(on > this.w ? 9 : 16) * dt)); if (this.w < 0.004) { this.fresh = true; return; }
    const { P, D, J } = l.sk, c = Math.cos(s.yaw) * s.scale, n = Math.sin(s.yaw) * s.scale;
    for (let i = 0; i < 2; i++) {
      const f = l.leg[SIDES[i]], a = f.c * 3, b = f.last * 3; V[0] = 0; V[1] = -J[a + 1]; V[2] = -0.05; rotate(D, f.c * 4, V, H); V[1] = -J[b + 1]; V[2] = 0.03; rotate(D, f.last * 4, V, B); for (let k = 0; k < 3; k++) { H[k] += P[a + k]; B[k] += P[b + k]; ANK[i * 3 + k] = P[a + k]; }
      const lift = Math.max(0, Math.min(H[1], B[1])), planted = 1 - soft(0.02, 0.1, lift); SUP[i] = planted;
      if (dt > 0 || this.fresh) {
        const hx = s.x + c * H[0] + n * H[2], hz = s.z - n * H[0] + c * H[2], bx = s.x + c * B[0] + n * B[2], bz = s.z - n * B[0] + c * B[2], gh = this.look(i, hx, hz, s.y, g), gb = this.look(2 + i, bx, bz, s.y, g), run = Math.max(0.1, Math.hypot(bx - hx, bz - hz)); let y: number, t = 0;
        if (Math.abs(gh - gb) > 0.07 + run * 0.35) { const hi = Math.max(gh, gb), lo = Math.min(gh, gb); y = hi - s.y > 0.42 ? lo : hi; }   // the edge of a step carries the foot
        else { y = gh + (gb - gh) * 0.3; t = Math.atan2(gh - gb, run); }
        if (planted < 0.75 && speed > 0.3) { const q = this.look(4 + i, bx + (n / s.scale) * 0.17, bz + (c / s.scale) * 0.17, s.y, g); if (q > y && q - s.y < 0.42) y = q; }   // a swinging foot is already lifted over the next step
        y = clamp(y, s.y - 0.5, s.y + 0.42); if (this.fresh) { this.h[i] = y; this.tilt[i] = t; } else { this.h[i] += (y - this.h[i]) * (1 - Math.exp(-(y > this.h[i] ? 24 : 15 + 12 * planted) * dt)); this.tilt[i] += (clamp(t, -0.55, 0.55) - this.tilt[i]) * (1 - Math.exp(-16 * dt)); }
      }
      OFF[i] = clamp((this.h[i] - s.y) / s.scale, -0.5, 0.42); TILT[i] = this.tilt[i] * (0.3 + 0.7 * planted) * this.w;
    }
    const low = Math.min(OFF[0], OFF[1]), sum = SUP[0] + SUP[1] + 0.02, mean = (OFF[0] * (SUP[0] + 0.01) + OFF[1] * (SUP[1] + 0.01)) / sum, want = mean + (low - mean) * Math.min(SUP[0], SUP[1]); if (this.fresh) this.drop = want; else if (dt > 0) this.drop += (want - this.drop) * (1 - Math.exp(-13 * dt)); this.fresh = false;
    if (Math.abs(this.drop) + Math.abs(OFF[0]) + Math.abs(OFF[1]) + Math.abs(TILT[0]) + Math.abs(TILT[1]) < 0.004) return;
    p.root[1] += this.drop * this.w; l.sk.solve(p);
    for (let i = 0; i < 2; i++) {
      const f = l.leg[SIDES[i]], o = f.c * 4, half = TILT[i] / 2, sx = Math.sin(half), cx = Math.cos(half); Q[0] = cx * D[o] + sx * D[o + 3]; Q[1] = cx * D[o + 1] - sx * D[o + 2]; Q[2] = cx * D[o + 2] + sx * D[o + 1]; Q[3] = cx * D[o + 3] - sx * D[o];
      l.step(p, SIDES[i], ANK[i * 3], ANK[i * 3 + 1] + OFF[i] * this.w, ANK[i * 3 + 2]); l.orient(p, f.c, Q); l.sk.solve(p, f.c, f.last);
    }
  }
}
