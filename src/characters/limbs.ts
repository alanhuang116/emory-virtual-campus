import { BONE_COUNT, type AnimSet, type Gender } from './data.ts';
import type { Pose, Skeleton } from './pose.ts';

/**
 * Hands and feet that go where the world is: a hand to a point, a foot onto a slope or a step.  Everything works on a solved Skeleton
 * in model space (X left, Y up, Z forward) and writes the result back into the pose, so it can be used on top of any clip.
 */

const clamp = (x: number, a: number, b: number) => (x < a ? a : x > b ? b : x);
export type V3 = Float32Array | number[];
export type Side = 'left' | 'right';
/** Bone numbers of one limb: root, middle, end, and the range that hangs on it. */
interface Limb { a: number; b: number; c: number; last: number }

/** out ← a · b */
export function mul(a: ArrayLike<number>, i: number, b: ArrayLike<number>, j: number, out: Float32Array, k: number): void {
  const ax = a[i], ay = a[i + 1], az = a[i + 2], aw = a[i + 3], x = b[j], y = b[j + 1], z = b[j + 2], w = b[j + 3];
  out[k] = aw * x + ax * w + ay * z - az * y; out[k + 1] = aw * y - ax * z + ay * w + az * x; out[k + 2] = aw * z + ax * y - ay * x + az * w; out[k + 3] = aw * w - ax * x - ay * y - az * z;
}
/** The quaternion of a rotation matrix given by its columns x, y, z. */
export function basis(x: V3, y: V3, z: V3, out: Float32Array): Float32Array {
  const a = x[0], b = y[0], c = z[0], d = x[1], e = y[1], f = z[1], g = x[2], h = y[2], i = z[2], t = a + e + i;
  if (t > 0) { const s = 0.5 / Math.sqrt(t + 1); out[3] = 0.25 / s; out[0] = (h - f) * s; out[1] = (c - g) * s; out[2] = (d - b) * s; }
  else if (a > e && a > i) { const s = 2 * Math.sqrt(1 + a - e - i); out[3] = (h - f) / s; out[0] = 0.25 * s; out[1] = (b + d) / s; out[2] = (c + g) / s; }
  else if (e > i) { const s = 2 * Math.sqrt(1 + e - a - i); out[3] = (c - g) / s; out[0] = (b + d) / s; out[1] = 0.25 * s; out[2] = (f + h) / s; }
  else { const s = 2 * Math.sqrt(1 + i - a - e); out[3] = (d - b) / s; out[0] = (c + g) / s; out[1] = (f + h) / s; out[2] = 0.25 * s; }
  return out;
}
export const norm = (v: V3): number => { const l = Math.hypot(v[0], v[1], v[2]); if (l > 1e-9) { v[0] /= l; v[1] /= l; v[2] /= l; } return l; };
export const cross = (a: V3, b: V3, o: V3): V3 => { const x = a[1] * b[2] - a[2] * b[1], y = a[2] * b[0] - a[0] * b[2], z = a[0] * b[1] - a[1] * b[0]; o[0] = x; o[1] = y; o[2] = z; return o; };
const dot = (a: V3, b: V3): number => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];

/** Rest-pose geometry that is the same for everybody of one build: the frame of a palm and the axis a finger bends about. */
class Hand {
  readonly origin = new Float32Array(3); readonly q = new Float32Array(4); readonly bend = new Float32Array(3); readonly x = new Float32Array(3); readonly y = new Float32Array(3); readonly z = new Float32Array(3); readonly bones: { hand: number; thumb: [number, number]; index: [number, number]; mid: [number, number] };
  constructor(a: AnimSet, J: Float32Array, side: Side) {
    const s = side === 'left' ? 'L ' : 'R ', n = (b: string): number => a.bone(s + b), at = (b: number): Float32Array => J.subarray(b * 3, b * 3 + 3); this.bones = { hand: n('Hand'), thumb: [n('Thumb1'), n('Thumb2')], index: [n('Index1'), n('Index2')], mid: [n('Mid1'), n('Mid2')] };
    const h = at(this.bones.hand), m = at(this.bones.mid[0]), i = at(this.bones.index[0]), y = this.y, z = this.z, x = this.x, sg = side === 'left' ? 1 : -1; for (let k = 0; k < 3; k++) { y[k] = m[k] - h[k]; x[k] = i[k] - m[k]; } norm(y); cross(y, x, z); for (let k = 0; k < 3; k++) z[k] *= sg; norm(z); cross(y, z, x);
    for (let k = 0; k < 3; k++) { this.origin[k] = h[k] + (m[k] - h[k]) * 0.85 + z[k] * 0.028; this.bend[k] = x[k]; } basis(x, y, z, this.q);   // closing a finger takes +Y (along it) to +Z (out of the palm): a turn about x = y × z
  }
}

const T = { u: new Float32Array(3), v: new Float32Array(3), n: new Float32Array(3), t: new Float32Array(3), w: new Float32Array(3), q: new Float32Array(4), r: new Float32Array(4), s: new Float32Array(4) };

export class Limbs {
  readonly arm: Record<Side, Limb>; readonly leg: Record<Side, Limb>; readonly palm: Record<Side, Hand>; readonly armLength: number; readonly legLength: number; readonly footLength: number; private par: Int8Array; private hinge: Record<Side, Float32Array>;
  constructor(readonly anim: AnimSet, readonly g: Gender, readonly sk: Skeleton) {
    const n = (b: string): number => anim.bone(b), J = sk.J, len = (a: number, b: number): number => Math.hypot(J[a * 3] - J[b * 3], J[a * 3 + 1] - J[b * 3 + 1], J[a * 3 + 2] - J[b * 3 + 2]); this.par = anim.parent;
    const limb = (a: string, b: string, c: string, last: string): Limb => ({ a: n(a), b: n(b), c: n(c), last: n(last) }), tail = (s: string): string => anim.bones.filter((x) => x.startsWith(s) && anim.bone(x) < (s === 'L ' ? 20 : 30) && anim.bone(x) >= (s === 'L ' ? 10 : 20)).pop()!;
    this.arm = { left: limb('L UpperArm', 'L Forearm', 'L Hand', tail('L ')), right: limb('R UpperArm', 'R Forearm', 'R Hand', tail('R ')) }; this.leg = { left: limb('L Thigh', 'L Calf', 'L Foot', 'L Toe'), right: limb('R Thigh', 'R Calf', 'R Foot', 'R Toe') };
    this.palm = { left: new Hand(anim, J, 'left'), right: new Hand(anim, J, 'right') }; this.armLength = len(this.arm.left.a, this.arm.left.b) + len(this.arm.left.b, this.arm.left.c); this.legLength = len(this.leg.left.a, this.leg.left.b) + len(this.leg.left.b, this.leg.left.c); this.footLength = J[this.leg.left.last * 3 + 2] - J[this.leg.left.c * 3 + 2];
    const h = (l: Limb): Float32Array => { const u = [0, 1, 2].map((k) => J[l.b * 3 + k] - J[l.a * 3 + k]); const o = new Float32Array(3); cross(u, [0, 0, 1], o); norm(o); return o; }; this.hinge = { left: h(this.arm.left), right: h(this.arm.right) };
  }
  /** Turn a bone, and all that hangs on it, by a model-space rotation. The skeleton has to be solved again afterwards. */
  turn(p: Pose, b: number, r: ArrayLike<number>): void { const D = this.sk.D, u = this.par[b], t = T.s; mul(r, 0, D, b * 4, t, 0); if (u < 0) { p.q.set(t, b * 4); return; } const c = T.r; c[0] = -D[u * 4]; c[1] = -D[u * 4 + 1]; c[2] = -D[u * 4 + 2]; c[3] = D[u * 4 + 3]; mul(c, 0, t, 0, p.q, b * 4); }
  /** Give a bone a model-space orientation (a turn away from the rest pose), partly if w < 1. */
  orient(p: Pose, b: number, d: ArrayLike<number>, w = 1): void {
    const D = this.sk.D, u = this.par[b] * 4, c = T.r, t = T.s, q = p.q, o = b * 4; c[0] = -D[u]; c[1] = -D[u + 1]; c[2] = -D[u + 2]; c[3] = D[u + 3]; mul(c, 0, d, 0, t, 0); const s = t[0] * q[o] + t[1] * q[o + 1] + t[2] * q[o + 2] + t[3] * q[o + 3] < 0 ? -w : w; let l = 0;
    for (let k = 0; k < 4; k++) { q[o + k] = q[o + k] * (1 - w) + t[k] * s; l += q[o + k] ** 2; } l = 1 / Math.sqrt(l); for (let k = 0; k < 4; k++) q[o + k] *= l;
  }
  private axis(n: V3, angle: number): Float32Array { const s = Math.sin(angle / 2), q = T.q; q[0] = n[0] * s; q[1] = n[1] * s; q[2] = n[2] * s; q[3] = Math.cos(angle / 2); return q; }
  /** Smallest turn from direction a to direction b (both unit length). */
  private arc(a: V3, b: V3): Float32Array { const q = T.q, d = dot(a, b); cross(a, b, q); q[3] = 1 + d; const l = Math.hypot(q[0], q[1], q[2], q[3]); if (l < 1e-6) { q[0] = 1; q[1] = q[2] = q[3] = 0; return q; } for (let k = 0; k < 4; k++) q[k] /= l; return q; }

  /**
   * Bend a limb so that its end joint comes to a point.  The elbow or knee stays in the plane it is in, or turns towards `pole` (a direction) by `pull`.
   * Points out of reach are approached with an almost straight limb.  Returns how much is missing: metres beyond the length of the limb, negative if there is some to spare.
   */
  private bend(p: Pose, l: Limb, hinge: V3, x: number, y: number, z: number, w: number, pole: V3 | null, pull: number): number {
    const { P, D } = this.sk, { u, v, n, t } = T, A = l.a * 3, B = l.b * 3, C = l.c * 3; for (let k = 0; k < 3; k++) { u[k] = P[B + k] - P[A + k]; v[k] = P[C + k] - P[B + k]; } const a = Math.hypot(u[0], u[1], u[2]), b = Math.hypot(v[0], v[1], v[2]);
    t[0] = P[C] + (x - P[C]) * w - P[A]; t[1] = P[C + 1] + (y - P[C + 1]) * w - P[A + 1]; t[2] = P[C + 2] + (z - P[C + 2]) * w - P[A + 2]; const reach = Math.hypot(t[0], t[1], t[2]) || 1e-3, d = clamp(reach, Math.abs(a - b) + 0.02, (a + b) * 0.9985); for (let k = 0; k < 3; k++) t[k] /= reach;
    cross(u, v, n); const h = T.w; rotate(D, l.a * 4, hinge, h); { const bent = norm(n) / (a * b), q = clamp((bent - 0.03) / 0.22, 0, 1), k = dot(n, h) < 0 ? 0 : q * q * (3 - 2 * q); if (k < 1) { for (let i = 0; i < 3; i++) n[i] = n[i] * k + h[i] * (1 - k); norm(n); } }   // a limb that is almost straight has no plane of its own, and one that is bent a little to the wrong side goes back to the right one: knees and elbows are hinges
    cross(u, v, h); const now = Math.atan2(dot(h, n), dot(u, v)), then = Math.PI - Math.acos(clamp((a * a + b * b - d * d) / (2 * a * b), -1, 1)); this.turn(p, l.b, this.axis(n, then - now)); this.sk.solve(p, l.b, l.last);
    for (let k = 0; k < 3; k++) u[k] = P[C + k] - P[A + k]; norm(u); this.turn(p, l.a, this.arc(u, t)); this.sk.solve(p, l.a, l.last);
    if (pole && pull > 0) {   // swing the middle joint round the line from root to end
      for (let k = 0; k < 3; k++) u[k] = P[B + k] - P[A + k]; const c = dot(u, t), e = dot(pole, t); for (let k = 0; k < 3; k++) { u[k] -= t[k] * c; v[k] = pole[k] - t[k] * e; } if (norm(u) > 0.01 && norm(v) > 0.05) { cross(u, v, n); const s = dot(n, t), g = Math.atan2(s, dot(u, v)); this.turn(p, l.a, this.axis(t, g * pull)); this.sk.solve(p, l.a, l.last); }
    }
    return reach - a - b;
  }
  reach(p: Pose, side: Side, x: number, y: number, z: number, w = 1, pole: V3 | null = null, pull = 1): number { return this.bend(p, this.arm[side], this.hinge[side], x, y, z, w, pole, pull); }
  step(p: Pose, side: Side, x: number, y: number, z: number, w = 1, pole: V3 | null = null, pull = 1): void { this.bend(p, this.leg[side], KNEE, x, y, z, w, pole, pull); }

  /** Soles that rest on the ground although the seat is lower or higher than the one the movement was made for. `up`: how far the ground is above the plane this body stands on. A foot in the air stays there. */
  plant(p: Pose, up: number): void {
    const { P, D, J } = this.sk; for (const side of ['left', 'right'] as const) {
      const f = this.leg[side], a = f.c * 3, o = f.c * 4, k = 1 - clamp((P[a + 1] - J[a + 1] - 0.02) / 0.06, 0, 1); if (k < 0.02) continue; for (let i = 0; i < 4; i++) SOLE[i] = D[o + i]; this.step(p, side, P[a], P[a + 1] + up * k, P[a + 2]); this.orient(p, f.c, SOLE); this.sk.solve(p, f.c, f.last);
    }
  }

  /** Put the palm somewhere: `at` its origin, `fingers` where the fingers point, `out` where the palm looks (made square to the fingers). Returns what the arm lacks to get there, in metres. */
  place(p: Pose, side: Side, at: V3, fingers: V3, out: V3, w = 1, pole: V3 | null = null, pull = 1): number {
    if (w <= 0) return -1; const l = this.arm[side]; this.wrist(side, at, fingers, out, W); const gap = this.reach(p, side, W[0], W[1], W[2], w, pole, pull); this.orient(p, l.c, R, w); this.sk.solve(p, l.c, l.last); return gap;
  }
  /** The shoulder itself, raised with the collar bone by so many radians. */
  shrug(p: Pose, side: Side, up: number): void { const l = this.arm[side], h = side === 'left' ? up / 2 : -up / 2, q = T.q; q[0] = q[1] = 0; q[2] = Math.sin(h); q[3] = Math.cos(h); this.turn(p, this.par[l.a], q); this.sk.solve(p, this.par[l.a], l.last); }
  /**
   * An arm turns in its shoulder, and a hand on its forearm, about their own length, and the skin there is wrung like a cloth. The elbow takes over `k` (0 … 1) of both, where between two bent pieces nobody sees it:
   * the upper arm goes back and the forearm goes along with the hand. Every joint, and the hand, stays where it is.
   */
  unwind(p: Pose, side: Side, k: number): void {
    const { D, J } = this.sk, l = this.arm[side], r = T.r, s = T.s, along = (from: number, to: number): void => { for (let i = 0; i < 3; i++) V[i] = J[to * 3 + i] - J[from * 3 + i]; norm(V); }, turned = (a: number, b: number): number => { r[0] = -D[a * 4]; r[1] = -D[a * 4 + 1]; r[2] = -D[a * 4 + 2]; r[3] = D[a * 4 + 3]; mul(r, 0, D, b * 4, s, 0); const t = 2 * Math.atan2(s[0] * V[0] + s[1] * V[1] + s[2] * V[2], s[3]); return t > Math.PI ? t - 2 * Math.PI : t < -Math.PI ? t + 2 * Math.PI : t; };
    for (let i = 0; i < 4; i++) KEPT[i] = D[l.c * 4 + i]; along(l.b, l.c); const wrist = turned(l.b, l.c); mul(D, l.b * 4, this.axis(V, wrist * k), 0, FORE, 0); along(l.a, l.b); const top = turned(this.par[l.a], l.a); mul(D, l.a * 4, this.axis(V, -top * k), 0, R, 0);
    this.orient(p, l.a, R); this.sk.solve(p, l.a, l.last); this.orient(p, l.b, FORE); this.sk.solve(p, l.b, l.last); this.orient(p, l.c, KEPT); this.sk.solve(p, l.c, l.last);
  }
  /** Where the wrist is when the palm is in that place → `to`. */
  wrist(side: Side, at: V3, fingers: V3, out: V3, to: V3): void {
    const h = this.palm[side], l = this.arm[side], y = Y, z = Z, x = X, q = Q; for (let k = 0; k < 3; k++) y[k] = fingers[k]; norm(y); const c = dot(out, y); for (let k = 0; k < 3; k++) z[k] = out[k] - y[k] * c; if (norm(z) < 1e-4) { z[0] = 0; z[1] = -1; z[2] = 0; } cross(y, z, x);
    basis(x, y, z, q); const r = h.q, d = R; Q2[0] = -r[0]; Q2[1] = -r[1]; Q2[2] = -r[2]; Q2[3] = r[3]; mul(q, 0, Q2, 0, d, 0); const J = this.sk.J, o = l.c * 3; for (let k = 0; k < 3; k++) V[k] = h.origin[k] - J[o + k]; rotate(d, 0, V, V); for (let k = 0; k < 3; k++) to[k] = at[k] - V[k];
  }
  /** Where the palm is now, and its axes. */
  palmAt(side: Side, at: V3, y?: V3, z?: V3): void { const h = this.palm[side], c = this.arm[side].c, { D, P, J } = this.sk; for (let k = 0; k < 3; k++) W[k] = h.origin[k] - J[c * 3 + k]; rotate(D, c * 4, W, W); for (let k = 0; k < 3; k++) at[k] = P[c * 3 + k] + W[k]; if (y) rotate(D, c * 4, h.y, y); if (z) rotate(D, c * 4, h.z, z); }
  /** Close the fingers: 0 flat … 1 fist. Replaces what the clip did with them, as far as w goes. */
  grip(p: Pose, side: Side, thumb: number, index: number, others: number, w = 1): void {
    if (w <= 0) return; const h = this.palm[side], b = h.bones, one = (bone: number, angle: number, ax: V3): void => { const q = p.q, o = bone * 4, s = Math.sin(angle / 2), t = [ax[0] * s, ax[1] * s, ax[2] * s, Math.cos(angle / 2)], f = q[o] * t[0] + q[o + 1] * t[1] + q[o + 2] * t[2] + q[o + 3] * t[3] < 0 ? -w : w; let l = 0; for (let k = 0; k < 4; k++) { q[o + k] = q[o + k] * (1 - w) + t[k] * f; l += q[o + k] ** 2; } l = 1 / Math.sqrt(l); for (let k = 0; k < 4; k++) q[o + k] *= l; };
    one(b.index[0], index * 1.25, h.bend); one(b.index[1], index * 1.45, h.bend); one(b.mid[0], others * 1.3, h.bend); one(b.mid[1], others * 1.5, h.bend); for (let k = 0; k < 3; k++) W[k] = h.bend[k] * 0.75 + h.y[k] * (side === 'left' ? -0.65 : 0.65); norm(W); one(b.thumb[0], thumb * 0.7, W); one(b.thumb[1], thumb * 0.8, W);
  }
  /** The tip of the thumb on a point, as far as its root lets it. Call it last: after `grip`. */
  press(p: Pose, side: Side, at: V3, w = 1): void {
    if (w <= 0) return; const [a, b] = this.palm[side].bones.thumb, { P, D, J } = this.sk, { u, v } = T, A = a * 3, B = b * 3; this.sk.solve(p, a, b); for (let k = 0; k < 3; k++) W[k] = J[B + k] - J[A + k]; norm(W); rotate(D, b * 4, W, W);
    for (let k = 0; k < 3; k++) { u[k] = P[B + k] + W[k] * TIP - P[A + k]; v[k] = at[k] - P[A + k]; } norm(u); norm(v); const q = this.arc(u, v), s = Math.hypot(q[0], q[1], q[2]), h = Math.min(0.4, Math.atan2(s, q[3])) * w; if (s < 1e-5) return; const m = Math.sin(h) / s; q[0] *= m; q[1] *= m; q[2] *= m; q[3] = Math.cos(h); this.turn(p, a, q); this.sk.solve(p, a, b);
  }
}
/** From the last joint of a thumb to its tip, metres. */
const TIP = 0.031, SOLE = new Float32Array(4), KEPT = new Float32Array(4), FORE = new Float32Array(4), KNEE = new Float32Array([1, 0, 0]), X = new Float32Array(3), Y = new Float32Array(3), Z = new Float32Array(3), Q = new Float32Array(4), Q2 = new Float32Array(4), R = new Float32Array(4), W = new Float32Array(3), V = new Float32Array(3);
/** out ← q · v · q⁻¹ */
export function rotate(q: ArrayLike<number>, i: number, v: V3, out: V3): V3 {
  const x = q[i], y = q[i + 1], z = q[i + 2], w = q[i + 3], a = v[0], b = v[1], c = v[2], tx = 2 * (y * c - z * b), ty = 2 * (z * a - x * c), tz = 2 * (x * b - y * a); out[0] = a + w * tx + y * tz - z * ty; out[1] = b + w * ty + z * tx - x * tz; out[2] = c + w * tz + x * ty - y * tx; return out;
}
export const BONES = BONE_COUNT;
