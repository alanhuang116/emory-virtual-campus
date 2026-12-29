import { G } from '../render/globals.ts';
import type { AnimSet, Gender } from './data.ts';
import { mul, rotate, type Limbs, type V3 } from './limbs.ts';
import { furled, type Rod } from './people.ts';
import { Pose, sample, Skeleton } from './pose.ts';

const clamp = (x: number, a: number, b: number) => (x < a ? a : x > b ? b : x), mix = (a: number, b: number, k: number) => a + (b - a) * k;
const soft = (a: number, b: number, x: number) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
/** The middle of a fist (tools/characters/common.py). */
const FIST = ['L Thumb2', 'L Index1', 'L Mid1', 'L Index2', 'L Mid2'];

/** Where the umbrella of the kit lies in the left hand, as its mesh has it: made by tools/characters/fit_bags.py for somebody who holds it up, with its top over the head. */
export function rodOf(a: AnimSet, g: Gender): Rod {
  const s = new Skeleton(a, g); s.solve(sample(a, a.clip(g, 'umbrella'), 0.5, new Pose())); const { P, D, J } = s, h = a.bone('L Hand'), c = [0, 0, 0], u = [0, 0, 0], top = [0.07, 0.385, 0.13], o = a.bone('Head') * 3;
  for (const b of FIST) for (let k = 0; k < 3; k++) c[k] += P[a.bone(b) * 3 + k] / FIST.length; for (let k = 0; k < 3; k++) u[k] = P[o + k] + top[k] - c[k]; const length = Math.hypot(u[0], u[1], u[2]); for (let k = 0; k < 3; k++) { u[k] /= length; c[k] -= P[h * 3 + k]; }
  const l = Math.hypot(u[0], u[1]), rib = [u[1] / l, -u[0] / l, 0], back = [-D[h * 4], -D[h * 4 + 1], -D[h * 4 + 2], D[h * 4 + 3]], home = (v: V3): Float32Array => rotate(back, 0, v, new Float32Array(3)) as Float32Array, grip = home(c); for (let k = 0; k < 3; k++) grip[k] += J[h * 3 + k]; return { grip, up: home(u), rib: home(rib), length };
}

/** 0 none, 1 closed in the hand, 2 over the head. */
export type Cover = 0 | 1 | 2;
/** Seconds: out of the pocket and back, up and down, opening and closing. */
const OUT = [0.8, 0.8], UP = [0.88, 0.85], OPEN = [0.32, 0.46], /** From here on it has left the pocket, and by then all of it. */ SEEN = 0.42, WHOLE = 0.74;
const W = new Float32Array(3), C = new Float32Array(3), V = new Float32Array(3), Q = new Float32Array(4), R = new Float32Array(4), B = new Float32Array(4), TILT = new Float32Array([Math.sin(0.3), 0, 0, Math.cos(0.3)]);

/**
 * The umbrella of whoever the visitor is.  The left hand takes it from behind the hip, brings it forwards and up, it opens on the way, and then the hand keeps it
 * over the head whatever the rest of the body does: the shoulder sways and bobs with every step, a hand that carries something does so much less.  Closed, it hangs
 * in the hand like a baton while the arm swings.  All of it follows from three numbers that run after what is wanted, so it can be turned round at any moment.
 */
export class Brolly {
  want: Cover = 0; /** How many times faster than at leisure: something may not wait. */ tempo = 1;
  /** How far it has come from the pocket, gone up, and opened: 0 … 1. */ out = 0; up = 0; open = 0;
  readonly rod: Rod; private s = new Float32Array(3); private fresh = true; private t = 0; private pace = 0; private wx = 0; private wz = 0;
  constructor(a: AnimSet, private g: Gender, private limbs: Limbs) { this.rod = rodOf(a, g); }
  /** As if it had been so for a while. */
  settle(c: Cover): void { if (this.want === c && this.out === (c ? 1 : 0) && this.up === (c === 2 ? 1 : 0)) return; this.want = c; this.out = c ? 1 : 0; this.up = this.open = c === 2 ? 1 : 0; this.fresh = true; }
  advance(dt: number): void {
    const f = this.tempo, go = (now: number, to: number, [rise, fall]: number[]): number => now + clamp(to - now, (-dt * f) / fall, (dt * f) / rise), over = this.want === 2 && this.out > 0.62;
    // It opens and closes in front of him, half way up, where nothing is in its way: above, its rim would go through his face.
    this.up = go(this.up, over ? (this.open > 0.75 ? 1 : 0.5) : this.open > 0.12 ? 0.5 : 0, UP); this.open = go(this.open, (over ? this.up > 0.47 : this.up > 0.56 && this.open > 0.5) ? 1 : 0, OPEN); this.out = go(this.out, this.want || this.up > 0.05 || this.open > 0.05 ? 1 : 0, OUT); this.t += dt;
  }
  /** It is to be seen, and how it looks: for `DrawList.push`. */
  get seen(): boolean { return this.out > SEEN; }
  get fold(): number { return furled(this.g === 'f', soft(0, 1, this.open), (this.out - SEEN) / (WHOLE - SEEN)); }
  /** How much of the arm has the shape of one that holds an umbrella up, and how firmly the fingers close about the handle. */
  get lift(): number { return soft(0, 0.5, this.up); }
  get fist(): number { return soft(SEEN - 0.12, SEEN + 0.03, this.out); }

  /** The hand in its place; `p` has been solved. `v`: how fast he goes; `yaw`: how the body stands in the world. */
  pose(p: Pose, dt: number, v: number, yaw: number): void {
    const l = this.limbs, { P, D, J } = l.sk, a = l.arm.left, A = a.a * 3, H = a.c * 3, r = this.rod, s = this.s; if (this.out <= 0.001) { this.fresh = true; return; }
    const k = this.fresh ? 1 : 1 - Math.exp(-dt / 0.13), w1 = G.uEmWind.value, cs = Math.cos(yaw), sn = Math.sin(yaw), gust = w1.z * (0.7 + 0.3 * Math.sin(this.t * 0.9) * (0.4 + w1.w)); for (let i = 0; i < 3; i++) s[i] = clamp(s[i] + (P[A + i] - s[i]) * k, P[A + i] - 0.05, P[A + i] + 0.05); const k2 = this.fresh ? 1 : 1 - Math.exp(-dt / 0.45); this.pace += (v - this.pace) * k2; this.wx += (-(cs * w1.x - sn * w1.y) * gust - this.wx) * k2; this.wz += (-(sn * w1.x + cs * w1.y) * gust - this.wz) * k2; this.fresh = false;
    // Where the grip goes: behind the hip, then in front of the shoulder, then over it. In between, and closed, the arm swings as it would without.
    const hip = soft(0, 0.4, this.out) * (1 - soft(0.6, 1, this.out)), up = this.lift, high = soft(0.5, 1, this.up), arm = 1 - (1 - hip) * (1 - up), m = arm > 0 ? up / (up + hip * (1 - up)) : 0, q = this.pace, run = soft(2.2, 4, q), fast = soft(4.6, 6.2, q), walk = soft(0.3, 1.4, q), t = l.leg.left.a * 3, bulge = 0.28 * m * (1 - m);
    C[0] = mix(P[t] + 0.1, s[0] - 0.025, m) + bulge; C[1] = mix(P[t + 1] + 0.07, s[1] + mix(-0.24, -0.095, high), m); C[2] = mix(P[t + 2] - 0.13, s[2] + mix(0.36, 0.195 + 0.06 * run, high), m);
    // Which way the shaft points: forwards and up while it opens, then over the head; into the wind, and before him when he runs.
    const x = mix(-0.08, -0.105 + 0.08 * this.wx + 0.012 * Math.sin(this.t * 1.7), high), z = mix(1.15, -0.05 + 0.05 * walk + 0.18 * run + 0.07 * fast + 0.1 * this.wz + 0.01 * Math.sin(this.t * 1.3 + 1), high), n = 1 / Math.hypot(x, 1, z); V[0] = x * n; V[1] = n; V[2] = z * n;
    const o = a.c * 4; rotate(D, o, r.up, W); /* the shortest turn from where it points now */ Q[0] = W[1] * V[2] - W[2] * V[1]; Q[1] = W[2] * V[0] - W[0] * V[2]; Q[2] = W[0] * V[1] - W[1] * V[0]; Q[3] = 1 + W[0] * V[0] + W[1] * V[1] + W[2] * V[2]; unit(Q); mul(Q, 0, D, o, R, 0); mul(TILT, 0, D, o, B, 0); between(B, R, up, Q);
    for (let i = 0; i < 3; i++) W[i] = r.grip[i] - J[H + i]; rotate(Q, 0, W, W); POLE[0] = mix(0.6, 0.42, m); POLE[1] = mix(-0.1, -1, m); POLE[2] = mix(-1, -0.35, m);
    l.reach(p, 'left', C[0] - W[0], C[1] - W[1], C[2] - W[2], arm, POLE, 0.85 * arm); l.orient(p, a.c, Q, this.fist); l.sk.solve(p, a.c, a.last);
  }
}
const POLE = new Float32Array(3);
function unit(q: Float32Array): void { const l = 1 / (Math.hypot(q[0], q[1], q[2], q[3]) || 1); for (let k = 0; k < 4; k++) q[k] *= l; }
/** Part of the way from one turn to another. */
function between(a: Float32Array, b: Float32Array, k: number, out: Float32Array): void { const s = a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3] < 0 ? -k : k; for (let i = 0; i < 4; i++) out[i] = a[i] * (1 - k) + b[i] * s; unit(out); }
