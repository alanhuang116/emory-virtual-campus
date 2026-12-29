import * as THREE from 'three';
import { DART } from './gear.ts';

const G = 9.81, TAU = Math.PI * 2, P = new THREE.Vector3(), Z = new THREE.Vector3(), Q = new THREE.Quaternion(), E = new THREE.Euler(0, 0, 0, 'YXZ'), ONE = new THREE.Vector3(1, 1, 1), clamp = (x: number, a: number, b: number): number => (x < a ? a : x > b ? b : x);
/** Metres a second on the way to the board. */
export const SPEED = 6.4;
/** Cycles a second and seconds until little is left: the tail in the air, and the dart that has just struck. */
const WAG = 8.5, WAG_OUT = 0.11, HUM = 18, HUM_OUT = 0.07;

/**
 * One dart after it has left the hand, in the frame of the lane: +Z towards the board, +X to the left of whoever throws, +Y up, origin on the ground under the face of the board.
 * It flies a true parabola: how fast it leaves and how steeply follows from where it is, where it has to strike and how fast it goes. Its feathers turn it into the wind, so the tip rises first and then sinks.
 */
export class Flight {
  /** Seconds since it left the hand, and until it strikes. */ t = 0; time = 0.36; private p0 = new THREE.Vector3(); private v0 = new THREE.Vector3(); /** Where its tip strikes. */ readonly spot = new THREE.Vector3(); /** Nose up, to the left, about its own length: in the hand; how it sits in the board. */ private a = { pitch: 0, yaw: 0, roll: 0 }; private b = { pitch: 0, yaw: 0, roll: 0 }; private spin = 0; private side = 0; private lift = 1;
  /** Thrown back by a wire: how it falls, and how it lies. */ private back: { v: THREE.Vector3; at: THREE.Vector3; pitch: number; yaw: number; tumble: number; turn: number; ground: number; hops: number; lies: boolean; t: number } | null = null;
  /** The ground has it. */ get lies(): boolean { return this.back?.lies ?? false; }
  /** `m`: where it is in the hand. `chance`: 0 … 1. */
  begin(m: THREE.Matrix4, x: number, y: number, z: number, speed: number, chance: () => number): void {
    this.t = 0; this.back = null; this.p0.setFromMatrixPosition(m); this.spot.set(x, y, z); Q.setFromRotationMatrix(m); E.setFromQuaternion(Q); this.a.pitch = -E.x; this.a.yaw = E.y; this.a.roll = E.z; this.spin = (chance() - 0.5) * 16; const c = chance() * TAU; this.side = 0.07 * Math.cos(c); this.lift = Math.sin(c);
    const far = Math.hypot(x - this.p0.x, z - this.p0.z); this.time = clamp(far / speed, 0.18, 0.8); const T = this.time; this.b.yaw = Math.atan2(x - this.p0.x, z - this.p0.z) + (chance() - 0.5) * 0.09;
    for (let i = 0; i < 2; i++) { const s = this.way(this.b.pitch, this.b.yaw, P).multiplyScalar(-(DART.tip - DART.deep)).add(this.spot).sub(this.p0); this.v0.set(s.x / T, s.y / T + (G * T) / 2, s.z / T); this.b.pitch = 0.72 * Math.atan2(this.v0.y - G * T, this.v0.z) + (i ? (chance() - 0.5) * 0.1 : 0); } /* once more, because how it sits decides where its middle is */
    const e = this.way(this.b.pitch, this.b.yaw, P).multiplyScalar(-(DART.tip - DART.deep)).add(this.spot).sub(this.p0); this.v0.set(e.x / T, e.y / T + (G * T) / 2, e.z / T); this.b.roll = this.a.roll + this.spin * T;
  }
  /** How steeply it leaves, radians. */ static climb(far: number, rise: number, speed = SPEED): number { const T = far / speed; return Math.atan2(rise / T + (G * T) / 2, speed); }
  private way(pitch: number, yaw: number, out: THREE.Vector3): THREE.Vector3 { return out.set(Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), Math.cos(yaw) * Math.cos(pitch)); }
  private set(p: THREE.Vector3, pitch: number, yaw: number, roll: number, out: THREE.Matrix4): THREE.Matrix4 { return out.compose(p, Q.setFromEuler(E.set(-pitch, yaw, roll, 'YXZ')), ONE); }
  /** The wire throws it back; `ground`: how high that is where it will come down. The heavy end sinks first, and it falls over, so that it lies with its tip towards whoever has thrown it, a little to his left: as a right hand likes to pick it up. */
  bounce(ground: number, chance: () => number): void {
    const { b } = this, v = new THREE.Vector3((chance() - 0.5) * 0.8, 0.35 + chance() * 0.5, -(0.7 + chance() * 0.6)), at = this.way(b.pitch, b.yaw, new THREE.Vector3()).multiplyScalar(-DART.tip).add(this.spot), fall = (v.y + Math.sqrt(v.y * v.y + 2 * G * Math.max(0.1, at.y - ground))) / G;
    this.back = { v, at, pitch: b.pitch, yaw: b.yaw, tumble: -(Math.PI + (chance() - 0.5) * 0.5 + b.pitch) / fall, turn: (-0.72 + (chance() - 0.5) * 0.9 - b.yaw) / fall, ground, hops: 0, lies: false, t: 0 };
  }
  /** Seconds since it struck; below 0 it is still on its way. */ get since(): number { return this.t - this.time; }
  /** Goes on. Returns the speed with which it has just met the ground, 0 otherwise. */
  step(dt: number): number {
    this.t += dt; const b = this.back; if (!b || b.lies || this.since <= 0) return 0; let hard = 0; for (let left = Math.min(dt, this.since); left > 1e-5; left -= 1 / 240) {
      const h = Math.min(left, 1 / 240); b.t += h; b.v.y -= G * h; b.at.addScaledVector(b.v, h); b.pitch += b.tumble * h; b.yaw += b.turn * h; const low = b.ground + 0.004 + 0.03 * Math.abs(Math.sin(b.pitch)); if (b.at.y < low && b.v.y < 0) { b.at.y = low; hard = Math.max(hard, -b.v.y); if (-b.v.y < 0.55 || b.hops > 3) { b.lies = true; break; } b.hops++; b.v.set(b.v.x * 0.55, -b.v.y * 0.3, b.v.z * 0.55); b.tumble *= -0.3; b.turn *= 0.35; }
    } return hard;
  }
  /** Where it is now. */
  pose(out: THREE.Matrix4): THREE.Matrix4 {
    const { a, b, back, time: T } = this, t = this.t; if (back && t > T) { if (back.lies) { const n = Math.round(back.pitch / Math.PI); back.pitch += (n * Math.PI + (n % 2 ? -LYING : LYING) - back.pitch) * 0.25; back.at.y += (back.ground + 0.007 - back.at.y) * 0.25; } return this.set(back.at, back.pitch, back.yaw, b.roll, out); }
    if (t <= T) {
      const s = Math.max(0, t), v = this.v0, pitch = 0.9 * Math.atan2(v.y - G * s, Math.hypot(v.x, v.z)), yaw = Math.atan2(v.x, v.z), k = Math.exp(-s / WAG_OUT) * Math.cos(TAU * WAG * s), end = clamp((s / T - 0.55) / 0.45, 0, 1), q = end * end * (3 - 2 * end), wag = Math.exp(-s / WAG_OUT) * Math.sin(TAU * WAG * s); P.set(this.p0.x + v.x * s, this.p0.y + v.y * s - (G * s * s) / 2, this.p0.z + v.z * s); const v0 = 0.9 * Math.atan2(v.y, Math.hypot(v.x, v.z));
      return this.set(P, (pitch + (a.pitch - v0) * k + 0.05 * this.lift * wag) * (1 - q) + b.pitch * q, (yaw + (a.yaw - yaw) * k + this.side * wag) * (1 - q) + b.yaw * q, a.roll + this.spin * s, out);
    }
    const s = t - T, w = s < 0.6 ? 0.085 * Math.exp(-s / HUM_OUT) * Math.sin(TAU * HUM * s) : 0, pitch = b.pitch + w, yaw = b.yaw + w * 0.35 * Math.sign(this.side || 1); this.way(pitch, yaw, Z); P.copy(this.spot).addScaledVector(Z, -(DART.tip - DART.deep)); return this.set(P, pitch, yaw, b.roll, out);
  }
}
/** On the ground it rests on its barrel and on the edge of its feathers. */ const LYING = -0.13;
