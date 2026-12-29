import * as THREE from 'three';
import type { Grasp, Trio } from './contracts.ts';

/**
 * Movements of hands that are planned beforehand: a line of keys for each hand, read at a time, and the places where a hand holds a thing.
 * Everything counts left, up and forward from the chest (or whatever the grasp counts from), in metres of somebody of ordinary size.
 */

/** Seconds; how much of the arm is taken; the middle of the palm; where the fingers point; where the palm looks; thumb, index finger, the others: 0 stretched … 1 closed. */
export type Key = readonly [t: number, w: number, x: number, y: number, z: number, fx: number, fy: number, fz: number, px: number, py: number, pz: number, thumb: number, index: number, others: number];

/** The slope of a curve in one of its keys: none where it turns round or rests, so nothing swings beyond where it was meant to go. */
function slope(k: readonly (readonly number[])[], i: number, c: number): number {
  if (i <= 0 || i >= k.length - 1) return 0; const a = k[i - 1], b = k[i], d = k[i + 1], h0 = b[0] - a[0], h1 = d[0] - b[0], s0 = (b[c] - a[c]) / h0, s1 = (d[c] - b[c]) / h1; if (s0 * s1 <= 0) return 0; const w0 = 2 * h1 + h0, w1 = h1 + 2 * h0; return (w0 + w1) / (w0 / s0 + w1 / s1);
}
/** Column `c` of keys whose first column is the time, at `t`: smooth, and still before the first and after the last. */
export function glide(k: readonly (readonly number[])[], t: number, c: number): number {
  const n = k.length; if (t <= k[0][0]) return k[0][c]; if (t >= k[n - 1][0]) return k[n - 1][c]; let i = 0; while (k[i + 1][0] < t) i++; const a = k[i], b = k[i + 1], h = b[0] - a[0], u = (t - a[0]) / h, v = u * u, w = v * u;
  return (2 * w - 3 * v + 1) * a[c] + (w - 2 * v + u) * h * slope(k, i, c) + (3 * v - 2 * w) * b[c] + (w - v) * h * slope(k, i + 1, c);
}
/** A grasp that nobody has filled yet. */
export function grasp(from: Grasp['from'] = 'chest'): Grasp { return { from, at: [0, 0, 0], fingers: [0, 0, 1], palm: [0, 1, 0], curl: [0.2, 0.2, 0.2], w: 0 }; }
/** The hand as the keys have it at `t`. */
export function follow(k: readonly Key[], t: number, out: Grasp): Grasp {
  const g = (c: number): number => glide(k, t, c), { at, fingers: f, palm: p } = out, q = (out.curl ??= [0, 0, 0]); out.w = g(1); for (let i = 0; i < 3; i++) { at[i] = g(2 + i); f[i] = g(5 + i); p[i] = g(8 + i); q[i] = g(11 + i); } return out;
}
/** `k` of the way from one hand to the other; both count from the same. The result lies in the first. */
export function toward(a: Grasp, b: Grasp, k: number): Grasp {
  if (k <= 0) return a; const m = (x: Trio, y: Trio): void => { for (let i = 0; i < 3; i++) x[i] += (y[i] - x[i]) * k; }; m(a.at, b.at); m(a.fingers, b.fingers); m(a.palm, b.palm); if (a.curl && b.curl) m(a.curl, b.curl); a.w = (a.w ?? 1) + ((b.w ?? 1) - (a.w ?? 1)) * k; if (k > 0.5) { a.thumb = b.thumb; a.elbow = b.elbow; } return a;
}

/** Where a hand holds a thing, in the thing's own frame, as the description of its model says. */
export interface Hold { at: Trio; fingers: Trio; palm: Trio; curl: Trio; elbow?: Trio }
const X = new THREE.Vector3(), Y = new THREE.Vector3(), Z = new THREE.Vector3(), N = new THREE.Matrix4();
/** The frame of a hand at such a hold: origin in the palm, +Y along the fingers, +Z out of the palm. */
export function frameOf(h: { at: ArrayLike<number>; fingers: ArrayLike<number>; palm: ArrayLike<number> }, out: THREE.Matrix4): THREE.Matrix4 {
  Y.set(h.fingers[0], h.fingers[1], h.fingers[2]).normalize(); Z.set(h.palm[0], h.palm[1], h.palm[2]).addScaledVector(Y, -(h.palm[0] * Y.x + h.palm[1] * Y.y + h.palm[2] * Y.z)).normalize(); X.crossVectors(Y, Z); return out.makeBasis(X, Y, Z).setPosition(h.at[0], h.at[1], h.at[2]);
}
/** The hand that holds a thing standing at `m`, which is given in the frame the grasp counts from. */
export function holding(m: THREE.Matrix4, h: Hold, out: Grasp): Grasp {
  const { at, fingers: f, palm: p } = out; X.set(...h.at).applyMatrix4(m).toArray(at); X.set(...h.fingers).transformDirection(m).toArray(f); X.set(...h.palm).transformDirection(m).toArray(p); const c = (out.curl ??= [0, 0, 0]); out.w = 1; for (let i = 0; i < 3; i++) c[i] = h.curl[i]; if (h.elbow) X.set(...h.elbow).toArray((out.elbow ??= [0, 0, 0])); return out;
}
/** Where a thing is that lies so in a hand: `hand` as `Actor.hand` gives it. */
export function held(hand: THREE.Matrix4, h: Hold, out: THREE.Matrix4): THREE.Matrix4 { return out.multiplyMatrices(hand, frameOf(h, N).invert()); }
