import type * as THREE from 'three';
import { basis, cross, norm, type Limbs, type Side, type V3 } from './limbs.ts';
import { turn, type Pose } from './pose.ts';
import type { Shoe } from '../player/astride.ts';

const clamp = (x: number, a: number, b: number) => (x < a ? a : x > b ? b : x), mix = (a: number, b: number, k: number) => a + (b - a) * k, soft = (x: number) => x * x * (3 - 2 * x);
/** A bicycle in its own frame: origin on the ground, +Z forward, +X left. */
export interface Bike { seat: THREE.Vector3; bars: [THREE.Vector3, THREE.Vector3]; /** Where the grips are while the wheel stands straight. */ rest?: readonly [THREE.Vector3, THREE.Vector3]; crank: THREE.Vector3; crankLength: number; stance: number }
export interface Riding { crank: number; lean: number; steer: number; coasting: boolean; /** Left and right shoe, as far as they are on the ground and not on their pedals. */ feet?: readonly [Shoe, Shoe] }
const SIDES: Side[] = ['left', 'right'], A = new Float32Array(3), B = new Float32Array(3), LAT = new Float32Array(3), UP = new Float32Array(3), FWD = new Float32Array(3), OUT = new Float32Array(3), POLE = new Float32Array(3), Q = new Float32Array(4), X = new Float32Array(3), Y = new Float32Array(3), Z = new Float32Array(3);
const NECK = 4, HEAD = 5;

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

/** The smallest angle from a to b at which `lack` is no longer above 0; where that never happens, the one with the least. */
function least(a: number, b: number, lack: (g: number) => number): number {
  let u = lack(a); if (u <= 0) return a; let lo = a, best = a; const n = 5, d = (b - a) / n; for (let i = 1; i <= n; i++) { const g = a + d * i, v = lack(g); if (v <= 0) { let hi = g; for (let k = 0; k < 6; k++) { const m = (lo + hi) / 2; if (lack(m) > 0) lo = m; else hi = m; } lack(hi); return hi; } if (v < u) { u = v; best = g; } lo = g; }
  lack(best); return best;
}

/** Somebody on a bicycle: hips on the saddle, hands round the grips, the balls of the feet on the pedals wherever the cranks are. */
export class Rider {
  private stop = 1; private L = 0.5; private key = 0; private rock = 0; /** Into the bend, radians to the right: his shoulders follow the bars, his eyes are there before them. And how far the bicycle leans: his back takes half of it, his head stays level. */ private turnIn = 0; private look = 0; private tilt = 0; /** 0 … 1: he walks it, a foot on either side; which of them carries him, how much deeper his hips have to be for both to reach the ground, and seconds since the last picture. */ private walk = 0; private sway = 0; private aside = 0; private sink = 0; private dt = 0;
  constructor(private l: Limbs) {}
  begin(speed: number): void { this.stop = speed < 0.4 ? 1 : 0; this.key = 0; this.turnIn = this.look = this.tilt = this.aside = this.sink = 0; }
  /** `free`: 1 when his eyes are on the way, 0 when they are on something else. */
  advance(dt: number, speed: number, now: Riding, free = 1): void { this.dt = dt; const f = now.feet; this.walk = f ? soft(Math.min(f[0].on, f[1].on)) : 0; this.sway = f ? 0.035 * (f[1].air - f[0].air) : 0; this.aside += (0.11 * clamp(now.steer, -0.65, 0.65) - this.aside) * (1 - Math.exp(-16 * dt)); /* room for the inner grip, when he walks it round a corner */ this.stop += ((speed < 0.4 ? 1 : 0) - this.stop) * (1 - Math.exp(-(speed < 0.4 ? 7 : 10) * dt)); const way = clamp(now.steer + now.lean, -0.8, 0.8); this.turnIn += (way - this.turnIn) * (1 - Math.exp(-7 * dt)); this.look += (way * free - this.look) * (1 - Math.exp(-11 * dt)); this.tilt = now.lean; this.rock += ((now.coasting ? 0 : clamp(speed / 5, 0.25, 1.2)) - this.rock) * (1 - Math.exp(-3 * dt)); }

  private trunk(p: Pose, b: Bike, k: number, L: number, s: number, c: number): void {   // hips and back: L radians forward at the shoulders
    const hip = 0.1 + 0.34 * L, up = 0.092, st = this.stop; p.root[0] = (b.seat.x / k) + mix(0.07 * st, this.sway + this.aside, this.walk) + c * 0.012; p.root[1] = b.seat.y / k + up - 0.07 * st; p.root[2] = b.seat.z / k + 0.035 + 0.17 * st; for (let i = 0; i < 24; i++) p.q[i] = i % 4 === 3 ? 1 : 0;
    turn(p, 0, hip, -this.turnIn * 0.05, s * 0.03); const r = (L - hip) / 3, y = -this.turnIn * 0.1, o = -s * 0.012 - this.tilt * 0.17 - this.turnIn * 0.043; /* bent forward and turned, the shoulders would come round to the inside: he keeps them over the saddle */ turn(p, 1, r, y, o); turn(p, 2, r * 1.1, y, o); turn(p, 3, r * 0.9, y, o);
  }
  /** The ankle over a shoe whose ball is at x, y, z and points to the left by `yaw`, its heel up by `tip`; c, t: places of ankle and toes among the joints. */
  private ankle(o: Float32Array, x: number, y: number, z: number, yaw: number, tip: number, c: number, t: number): void {
    const J = this.l.sk.J, s = Math.sin(tip), q = Math.cos(tip), by = J[t + 1], ey = J[c + 1] - by, ez = J[c + 2] - J[t + 2], back = s * by + s * ey + q * ez; o[0] = x + back * Math.sin(yaw); o[1] = y + q * by + q * ey - s * ez; o[2] = z + back * Math.cos(yaw);
  }
  /** Replaces the whole pose. `up`: the world's up in the bicycle's frame, `k`: size of the rider. */
  pose(p: Pose, b: Bike, now: Riding, up: V3, k = 1): void {
    const l = this.l, sk = l.sk, { P, J } = sk, th = now.crank, sw = Math.sin(th) * this.rock, st = this.stop;
    // How far to lean depends on the arms and the bicycle; it stays the same until either changes.
    const R = b.rest ?? b.bars, gx = (R[0].z + R[1].z) / 2 / k, gy = (R[0].y + R[1].y) / 2 / k, key = Math.round(gy * 90) * 1e4 + Math.round((b.seat.y / k) * 90) * 100 + Math.round((b.seat.z / k) * 50); if (key !== this.key) {
      this.key = key; const s0 = this.stop, t0 = this.turnIn, l0 = this.tilt; this.stop = this.turnIn = this.tilt = 0; let lo = 0.12, hi = 1.05; const arm = l.armLength * 0.93, half = Math.abs(R[0].x - R[1].x) / 2 / k; for (let i = 0; i < 9; i++) { const m = (lo + hi) / 2; this.trunk(p, b, k, m, 0, 0); sk.solve(p, 0, 11); const S = l.arm.left.a * 3, d = Math.hypot(P[S] - half, P[S + 1] - gy, P[S + 2] - gx); if (d > arm) lo = m; else hi = m; } this.L = (lo + hi) / 2; this.stop = s0; this.turnIn = t0; this.tilt = l0;
    }
    const L = mix(this.L, this.L * 0.5, st) + Math.cos(th * 2) * 0.008 * this.rock; this.trunk(p, b, k, L, sw, Math.sin(th) * this.rock); turn(p, NECK, -L * 0.42, -this.look * 0.2, -this.tilt * 0.15); sk.solve(p, 0, HEAD);
    { // The head: where the way goes, and level whatever is under him.
      const g = -this.look * 0.85, d = 0.18 * L, s = Math.sin(d), c = Math.cos(d); for (let i = 0; i < 3; i++) UP[i] = up[i] * 0.8 + (i === 1 ? 0.2 : 0); norm(UP); FWD[0] = Math.sin(g); FWD[1] = 0; FWD[2] = Math.cos(g); cross(UP, FWD, X); norm(X); cross(X, UP, FWD); for (let i = 0; i < 3; i++) Z[i] = FWD[i] * c - UP[i] * s; cross(Z, X, Y); l.orient(p, HEAD, basis(X, Y, Z, Q)); sk.solve(p);
    }
    const shoes = now.feet;
    if (shoes && this.walk > 0) { // no higher than both legs reach the ground
      let low = 0; for (let i = 0; i < 2; i++) { const h = shoes[i], f = l.leg[SIDES[i]], hip = f.a * 3; this.ankle(B, h.x / k, h.y / k, h.z / k, h.yaw, Math.max(0.16, h.tip), f.c * 3, f.last * 3); const dx = B[0] - P[hip], dz = B[2] - P[hip + 2]; low = Math.max(low, P[hip + 1] - B[1] - Math.sqrt(Math.max(0.04, (l.legLength * 0.985) ** 2 - dx * dx - dz * dz))); }
      this.sink += (Math.min(0.2, low) - this.sink) * (this.sink ? 1 - Math.exp(-14 * this.dt) : 1); p.root[1] -= this.sink * this.walk; sk.solve(p);
    } else this.sink = 0;
    // Feet. The heel comes up no further than the leg needs to reach its place.
    const { legLength } = l; for (const side of SIDES) {
      const f = l.leg[side], sg = side === 'left' ? 1 : -1, a = side === 'right' ? th : th + Math.PI, r = b.crankLength / k, px = (sg * (b.stance + 0.006)) / k, py = b.crank.y / k - r * Math.sin(a), pz = b.crank.z / k + r * Math.cos(a), hip = f.a * 3, c = f.c * 3, t = f.last * 3; let ph = 0.25 + 0.17 * Math.cos(a - 2.5); const shoe = shoes?.[side === 'left' ? 0 : 1], ground = shoe ? soft(shoe.on) : side === 'left' ? st : 0;
      const lack = (o: Float32Array): number => Math.hypot(o[0] - P[hip], o[1] - P[hip + 1], o[2] - P[hip + 2]) - legLength * 0.992, tread = (g: number): number => { this.ankle(A, px, py + 0.013 * Math.cos(g), pz + 0.013 * Math.sin(g), 0, g, c, t); return lack(A); };
      ph = least(ph, 0.8, tread);
      let tip = ph, out = sg * 0.07;
      if (ground > 0.01) {   // standing still: one foot on the ground beside the bicycle; walking it: both
        const gx2 = shoe ? shoe.x / k : px + 0.17 / k, gz = shoe ? shoe.z / k : b.crank.z / k + 0.07 / k, gy2 = shoe ? shoe.y / k : -(up[0] * gx2 + up[2] * gz) / up[1], way = shoe ? shoe.yaw : 0; const g = least(shoe ? shoe.tip : 0.05, 0.75, (v) => { this.ankle(B, gx2, gy2, gz, way, v, c, t); return lack(B); });
        const arc = Math.sin(ground * Math.PI), over = soft(Math.min(1, ground / 0.7)), down = soft(Math.max(0, (ground - 0.35) / 0.65)); /* round the pedal, not through it: out before down, up before in */ A[0] = mix(A[0], B[0], over) + sg * arc * 0.03; A[1] = mix(A[1], B[1], down) + arc * 0.05; A[2] = mix(A[2], B[2], ground); tip = mix(tip, g, ground); out = shoe ? mix(out, way, ground) : out + 0.12 * ground;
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
