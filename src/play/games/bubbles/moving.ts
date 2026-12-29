import * as THREE from 'three';
import type { Grasp, Trio } from '../../contracts.ts';
import { frameOf, type Hold } from '../../hands.ts';

/**
 * How hands get from one place to another. A reach is the movement with the least jerk; whoever changes his mind on the way does not stop and begin anew, the second reach is laid over the first one, and both run to their ends (Flash and Henis, 1991).
 * So a movement can be told to go somewhere else at any moment, and nothing ever jumps or stops dead. The places themselves may move meanwhile: the mouth, the neck of a bottle in the other hand.
 * Everything counts left, up and forward, from the chest or from the visitor's own eyes, in metres.
 */
export const jerk = (s: number): number => (s <= 0 ? 0 : s >= 1 ? 1 : s * s * s * (10 + s * (6 * s - 15)));
export const clamp = (x: number, a: number, b: number): number => (x < a ? a : x > b ? b : x);
export const soft = (a: number, b: number, x: number): number => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
export const DEG = Math.PI / 180;

/** Where the palm is and how the hand lies there (+Y along the fingers, +Z out of the palm); how far thumb, index finger and the others are closed; where the tip of the thumb belongs, from the palm; the way the elbow gives; how much of the arm that takes. */
export class Spot {
  readonly p = new THREE.Vector3(); readonly q = new THREE.Quaternion(); readonly c: Trio = [0.2, 0.2, 0.2]; readonly t = new THREE.Vector3(); readonly e = new THREE.Vector3(0, -1, 0); w = 1;
  copy(o: Spot): this { this.p.copy(o.p); this.q.copy(o.q); this.t.copy(o.t); this.e.copy(o.e); for (let i = 0; i < 3; i++) this.c[i] = o.c[i]; this.w = o.w; return this; }
  /** Its frame. */ matrix(out: THREE.Matrix4): THREE.Matrix4 { return out.compose(this.p, this.q, ONE); }
  /** As the figure wants to have it. */
  to(g: Grasp): Grasp { this.p.toArray(g.at); A.set(0, 1, 0).applyQuaternion(this.q).toArray(g.fingers); A.set(0, 0, 1).applyQuaternion(this.q).toArray(g.palm); this.e.toArray((g.elbow ??= [0, 0, 0])); A.copy(this.t).applyQuaternion(this.q).add(this.p).toArray((g.thumb ??= [0, 0, 0])); const c = (g.curl ??= [0, 0, 0]); for (let i = 0; i < 3; i++) c[i] = this.c[i]; g.w = this.w; return g; }
}
const ONE = new THREE.Vector3(1, 1, 1), A = new THREE.Vector3(), Q = new THREE.Quaternion(), M = new THREE.Matrix4(), AXIS = new THREE.Vector3();

/** A hand on a thing, ready for use: from the thing to the hand and back, and all that has to do with fingers. */
export interface Grip { hand: THREE.Matrix4; thing: THREE.Matrix4; curl: Trio; thumb: THREE.Vector3; elbow: Trio }
export function gripOf(h: Hold, thumb: Trio): Grip { const hand = frameOf(h, new THREE.Matrix4()), thing = hand.clone().invert(); return { hand, thing, curl: h.curl, thumb: new THREE.Vector3(...thumb).applyMatrix4(thing), elbow: h.elbow ?? [0, -1, 0] }; }
/** The hand on a thing that stands at `m`. `open`: how far the fingers are off it; `free`: where the thumb is when it touches nothing. */
export function onto(m: THREE.Matrix4, g: Grip, out: Spot, open = 0, free?: THREE.Vector3): Spot {
  M.multiplyMatrices(m, g.hand).decompose(out.p, out.q, A); out.t.copy(g.thumb); if (open && free) out.t.lerp(free, open); for (let i = 0; i < 3; i++) out.c[i] = g.curl[i] * (1 - 0.6 * open); out.e.set(...g.elbow); out.w = 1; return out;
}

export type Where = (out: Spot) => void;
interface Leg { to: Where; t: number; T: number; /** Not straight there but round something: so far aside half way. */ bow: THREE.Vector3 | null; at: Spot; /** The turn from the last place to this one as it was in the last picture; both places move, and when that turn passes half a circle it goes on the same way round. */ q: THREE.Quaternion; fresh: boolean }
/** So many reaches may be told beforehand: putting everything away takes eleven. */ const LEGS = 20;
/** One hand. */
export class Mover {
  private legs: Leg[] = Array.from({ length: LEGS }, () => ({ to: () => undefined, t: 0, T: 1, bow: null, at: new Spot(), q: new THREE.Quaternion(), fresh: true })); private n = 1; private clock = 0; readonly now = new Spot();
  /** There at once. */ set(to: Where): void { this.n = 1; this.legs[0].to = to; }
  /** From where it is then to that place, in `T` seconds, `after` seconds from now. `bow`: in a curve. */
  go(to: Where, T: number, after = 0, bow: THREE.Vector3 | null = null): void { const L = this.legs; if (this.n === L.length) { const l = L.shift()!; L.push(l); this.n--; } const l = L[this.n++]; l.to = to; l.t = this.clock + after; l.T = T; l.bow = bow; l.fresh = true; }
  /** What has not begun yet does not happen. */ stop(): void { while (this.n > 1 && this.legs[this.n - 1].t >= this.clock) this.n--; }
  /** Where it is on its way to in the end. */ get goal(): Where { return this.legs[this.n - 1].to; }
  /** Seconds until it is there. */ get left(): number { let s = 0; for (let i = 1; i < this.n; i++) s = Math.max(s, this.legs[i].t + this.legs[i].T - this.clock); return s; }
  step(dt: number): void { this.clock += dt; const L = this.legs; while (this.n > 1 && this.clock >= L[1].t + L[1].T) { const l = L.shift()!; L.push(l); this.n--; } }
  /** The hand as all reaches together have it. */
  read(out: Spot = this.now): Spot {
    const L = this.legs; L[0].to(L[0].at); out.copy(L[0].at);
    for (let i = 1; i < this.n; i++) {
      const b = L[i], a = L[i - 1], s = jerk((this.clock - b.t) / b.T); if (this.clock <= b.t) { b.at.copy(a.at); continue; } b.to(b.at); const u = a.at, v = b.at; out.p.addScaledVector(v.p, s).addScaledVector(u.p, -s); if (b.bow) out.p.addScaledVector(b.bow, 4 * s * (1 - s)); out.t.addScaledVector(v.t, s).addScaledVector(u.t, -s); out.e.addScaledVector(v.e, s).addScaledVector(u.e, -s); for (let k = 0; k < 3; k++) out.c[k] += (v.c[k] - u.c[k]) * s; out.w += (v.w - u.w) * s;
      Q.copy(u.q).conjugate().premultiply(v.q); if (b.fresh ? Q.w < 0 : Q.dot(b.q) < 0) Q.set(-Q.x, -Q.y, -Q.z, -Q.w); b.q.copy(Q); b.fresh = false; const half = Math.acos(clamp(Q.w, -1, 1)), n = Math.sin(half); if (n > 1e-5) { AXIS.set(Q.x / n, Q.y / n, Q.z / n); out.q.premultiply(Q.setFromAxisAngle(AXIS, 2 * half * s)); }
    }
    out.w = clamp(out.w, 0, 1); return out;
  }
}
/** Some numbers that go together, in the same way. */
export class Line {
  readonly now: Float32Array; private legs: { to: Float32Array; t: number; T: number }[]; private n = 1; private clock = 0;
  constructor(from: readonly number[]) { this.now = Float32Array.from(from); this.legs = Array.from({ length: LEGS }, () => ({ to: Float32Array.from(from), t: 0, T: 1 })); }
  set(...to: number[]): void { this.n = 1; this.legs[0].to.set(to); this.now.set(this.legs[0].to); }
  go(T: number, after: number, ...to: number[]): void { const L = this.legs; if (this.n === L.length) { const l = L.shift()!; L.push(l); this.n--; } const l = L[this.n++]; l.to.set(to); l.t = this.clock + after; l.T = T; }
  stop(): void { while (this.n > 1 && this.legs[this.n - 1].t >= this.clock) this.n--; }
  step(dt: number): Float32Array {
    this.clock += dt; const L = this.legs, o = this.now; while (this.n > 1 && this.clock >= L[1].t + L[1].T) { const l = L.shift()!; L.push(l); this.n--; }
    o.set(L[0].to); for (let i = 1; i < this.n; i++) { const s = jerk((this.clock - L[i].t) / L[i].T); if (s > 0) for (let k = 0; k < o.length; k++) o[k] += (L[i].to[k] - L[i - 1].to[k]) * s; } return o;
  }
}
/** A thing that stands somewhere: leaning to his right and toward him, turned to the left; and all of that turned to the left once more by `round`; degrees. */
export const stand = (x: number, y: number, z: number, right = 0, toward = 0, turn = 0, round = 0): THREE.Matrix4 => new THREE.Matrix4().makeTranslation(x, y, z).multiply(M.makeRotationY(round * DEG)).multiply(M.makeRotationZ(right * DEG)).multiply(M.makeRotationX(-toward * DEG)).multiply(M.makeRotationY(turn * DEG));
