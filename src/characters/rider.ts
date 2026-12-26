import type * as THREE from 'three';
import { basis, cross, norm, type Limbs, type Side, type V3 } from './limbs.ts';
import { turn, type Pose } from './pose.ts';

const clamp = (x: number, a: number, b: number) => (x < a ? a : x > b ? b : x), mix = (a: number, b: number, k: number) => a + (b - a) * k;
/** A bicycle in its own frame: origin on the ground, +Z forward, +X left. */
export interface Bike { seat: THREE.Vector3; bars: [THREE.Vector3, THREE.Vector3]; crank: THREE.Vector3; crankLength: number; stance: number }
export interface Riding { crank: number; lean: number; steer: number; coasting: boolean }
const SIDES: Side[] = ['left', 'right'], A = new Float32Array(3), B = new Float32Array(3), LAT = new Float32Array(3), UP = new Float32Array(3), FWD = new Float32Array(3), OUT = new Float32Array(3), POLE = new Float32Array(3), Q = new Float32Array(4), X = new Float32Array(3), Y = new Float32Array(3), Z = new Float32Array(3);

/** Both hands on a steering wheel: its middle (left, up, forward of the feet), radius, how far its axis leans back towards the driver, and how far it is turned (to the left, radians). Returns how much further forward the shoulders should be, in metres. */
export function drive(p: Pose, l: Limbs, m: V3, rim: number, lean: number, turned: number): number {
  const n = Math.sin(lean), o = Math.cos(lean), P = l.sk.P; UP[0] = 0; UP[1] = o; UP[2] = -n; let lack = -1;
  for (const side of SIDES) {
    const sg = side === 'left' ? 1 : -1, g = sg * 1.45 + turned, s = Math.sin(g), c = Math.cos(g), a = l.arm[side].a * 3; X[0] = s; X[1] = c * n; X[2] = c * o; LAT[0] = c; LAT[1] = -s * n; LAT[2] = -s * o;   // out to the rim, and along it
    for (let i = 0; i < 3; i++) { A[i] = m[i] + X[i] * rim; B[i] = A[i] - P[a + i]; } norm(B); const d = B[0] * LAT[0] + B[1] * LAT[1] + B[2] * LAT[2]; for (let i = 0; i < 3; i++) { B[i] += UP[i] * 0.35 - LAT[i] * d; OUT[i] = -UP[i] - X[i] * 0.35; } POLE[0] = sg * 0.6; POLE[1] = -1; POLE[2] = -0.1; lack = Math.max(lack, l.place(p, side, A, B, OUT, 1, POLE, 0.8)); l.grip(p, side, 0.55, 0.62, 0.8, 1); l.sk.solve(p, l.arm[side].c, l.arm[side].last);
  }
  return lack + 0.05 * l.armLength;
}

/** Legs in a vehicle: the heels rest on its floor, `down` metres under the cushion's top (that is at `seat`) and `ahead` of the hips. A driver has the right foot on a pedal. */
export function heels(p: Pose, l: Limbs, seat: number, down: number, ahead: number, pedal: boolean): void {
  const { P, J } = l.sk, x = P[0], z = P[2]; for (const side of SIDES) {
    const sg = side === 'left' ? 1 : -1, f = l.leg[side], c = f.c * 3, foot = pedal && sg < 0, tip = foot ? -0.72 : pedal ? -0.5 : ahead > 0.4 ? -0.3 : 0, out = sg * 0.12, s = Math.sin(tip), q = Math.cos(tip), so = Math.sin(out), co = Math.cos(out);
    POLE[0] = sg * 0.22; POLE[1] = 1; POLE[2] = 0.2; l.step(p, side, x + (foot ? -0.07 : sg * 0.13), seat - down + J[c + 1] * q - 0.05 * s, z + ahead + (foot ? 0.04 : 0) + J[c + 1] * s + 0.05 * q, 1, POLE, 1);
    X[0] = co; X[1] = 0; X[2] = -so; Y[0] = s * so; Y[1] = q; Y[2] = s * co; Z[0] = q * so; Z[1] = -s; Z[2] = q * co; l.orient(p, f.c, basis(X, Y, Z, Q)); l.sk.solve(p, f.c, f.last);
  }
}

/** Somebody on a bicycle: hips on the saddle, hands round the grips, the balls of the feet on the pedals wherever the cranks are. */
export class Rider {
  private stop = 1; private L = 0.5; private key = 0; private turnIn = 0; private rock = 0;
  constructor(private l: Limbs) {}
  begin(speed: number): void { this.stop = speed < 0.4 ? 1 : 0; this.key = 0; this.turnIn = 0; }
  advance(dt: number, speed: number, now: Riding): void { this.stop += ((speed < 0.4 ? 1 : 0) - this.stop) * (1 - Math.exp(-(speed < 0.4 ? 7 : 10) * dt)); this.turnIn += (clamp(now.steer * 0.8 + now.lean * 0.4, -0.6, 0.6) - this.turnIn) * (1 - Math.exp(-6 * dt)); this.rock += ((now.coasting ? 0 : clamp(speed / 5, 0.25, 1.2)) - this.rock) * (1 - Math.exp(-3 * dt)); }

  private trunk(p: Pose, b: Bike, k: number, L: number, s: number, c: number, q: number): void {   // hips and back: L radians forward at the shoulders
    const hip = 0.1 + 0.34 * L, up = 0.092, st = this.stop; p.root[0] = (b.seat.x / k) + 0.07 * st + c * 0.012; p.root[1] = b.seat.y / k + up - 0.07 * st; p.root[2] = b.seat.z / k + 0.035 + 0.17 * st; for (let i = 0; i < 24; i++) p.q[i] = i % 4 === 3 ? 1 : 0;
    turn(p, 0, hip, -this.turnIn * 0.1, s * 0.03 + q); const r = (L - hip) / 3; turn(p, 1, r, this.turnIn * 0.05, -s * 0.012 - q / 3); turn(p, 2, r * 1.1, this.turnIn * 0.05, -s * 0.012 - q / 3); turn(p, 3, r * 0.9, this.turnIn * 0.05, -s * 0.01 - q / 3);
  }
  /** Replaces the whole pose. `up`: the world's up in the bicycle's frame, `k`: size of the rider. */
  pose(p: Pose, b: Bike, now: Riding, up: V3, k = 1): void {
    const l = this.l, sk = l.sk, { P, J } = sk, th = now.crank, sw = Math.sin(th) * this.rock, st = this.stop;
    // How far to lean depends on the arms and the bicycle; it stays the same until either changes.
    const gx = (b.bars[0].z + b.bars[1].z) / 2 / k, gy = (b.bars[0].y + b.bars[1].y) / 2 / k, key = Math.round(gy * 90) * 1e4 + Math.round((b.seat.y / k) * 90) * 100 + Math.round((b.seat.z / k) * 50); if (key !== this.key) {
      this.key = key; const s0 = this.stop; this.stop = 0; let lo = 0.12, hi = 1.05; const arm = l.armLength * 0.93, half = Math.abs(b.bars[0].x - b.bars[1].x) / 2 / k; for (let i = 0; i < 9; i++) { const m = (lo + hi) / 2; this.trunk(p, b, k, m, 0, 0, 0); sk.solve(p, 0, 11); const S = l.arm.left.a * 3, d = Math.hypot(P[S] - half, P[S + 1] - gy, P[S + 2] - gx); if (d > arm) lo = m; else hi = m; } this.L = (lo + hi) / 2; this.stop = s0;
    }
    const L = mix(this.L, this.L * 0.5, st) + Math.cos(th * 2) * 0.008 * this.rock; this.trunk(p, b, k, L, sw, Math.sin(th) * this.rock, 0); turn(p, 4, -L * 0.42, 0, 0); turn(p, 5, -L * 0.4, this.turnIn * 0.5, 0); sk.solve(p);
    // Feet.
    for (const side of SIDES) {
      const f = l.leg[side], sg = side === 'left' ? 1 : -1, a = side === 'right' ? th : th + Math.PI, r = b.crankLength / k, px = (sg * b.stance) / k, py = b.crank.y / k - r * Math.sin(a), pz = b.crank.z / k + r * Math.cos(a), hip = f.a * 3, c = f.c * 3, t = f.last * 3; let ph = 0.25 + 0.17 * Math.cos(a - 2.5); const ground = side === 'left' ? st : 0;
      for (let i = 0; i < 6; i++) {
        const s = Math.sin(ph), q = Math.cos(ph), by = J[t + 1] + 0.013, ey = J[c + 1] - J[t + 1], ez = J[c + 2] - J[t + 2]; A[0] = px; A[1] = py + q * by + q * ey - s * ez; A[2] = pz + s * by + s * ey + q * ez;   // ankle over a shoe that is tipped forward by ph
        const d = Math.hypot(A[0] - P[hip], A[1] - P[hip + 1], A[2] - P[hip + 2]); if (d < l.legLength * 0.992 || ph > 0.75) break; ph += 0.09;
      }
      let tip = ph, out = sg * 0.07;
      if (ground > 0.01) {   // standing still: one foot on the ground beside the bicycle
        const gx2 = px + 0.17 / k, gz = b.crank.z / k + 0.07 / k, gy2 = -(up[0] * gx2 + up[2] * gz) / up[1]; let g = 0.05; for (let i = 0; i < 6; i++) { const s = Math.sin(g), q = Math.cos(g), by = J[t + 1], ey = J[c + 1] - J[t + 1], ez = J[c + 2] - J[t + 2]; B[0] = gx2; B[1] = gy2 + q * by + q * ey - s * ez; B[2] = gz + s * by + s * ey + q * ez; if (Math.hypot(B[0] - P[hip], B[1] - P[hip + 1], B[2] - P[hip + 2]) < l.legLength * 0.992 || g > 0.7) break; g += 0.11; }
        const arc = Math.sin(ground * Math.PI) * 0.05; for (let i = 0; i < 3; i++) A[i] = mix(A[i], B[i], ground); A[0] += arc; A[1] += arc * 0.6; tip = mix(tip, g, ground); out += 0.12 * ground;
      }
      POLE[0] = sg * (0.1 + 0.12 * ground); POLE[1] = 0.2; POLE[2] = 1; l.step(p, side, A[0], A[1], A[2], 1, POLE, 1); const s = Math.sin(tip), q = Math.cos(tip), so = Math.sin(out), co = Math.cos(out); X[0] = co; X[1] = 0; X[2] = -so; Y[0] = s * so; Y[1] = q; Y[2] = s * co; Z[0] = q * so; Z[1] = -s; Z[2] = q * co; l.orient(p, f.c, basis(X, Y, Z, Q)); sk.solve(p, f.c, f.last);
    }
    // Hands: the bar runs through the palm, knuckles forward, elbows low and a little out.
    for (let i = 0; i < 3; i++) LAT[i] = b.bars[0].getComponent(i) - b.bars[1].getComponent(i); norm(LAT); UP[0] = 0; UP[1] = 1; UP[2] = 0; cross(LAT, UP, FWD); norm(FWD); cross(FWD, LAT, UP);
    for (const side of SIDES) {
      const g = b.bars[side === 'left' ? 0 : 1], sg = side === 'left' ? 1 : -1; for (let i = 0; i < 3; i++) { A[i] = g.getComponent(i) / k; B[i] = FWD[i] * 0.93 - UP[i] * 0.34 - LAT[i] * sg * 0.12; OUT[i] = -UP[i] * 0.93 - FWD[i] * 0.34; } POLE[0] = sg * 0.75; POLE[1] = -1; POLE[2] = -0.15; l.place(p, side, A, B, OUT, 1, POLE, 0.8); l.grip(p, side, 0.55, 0.62, 0.8, 1);
    }
  }
}
