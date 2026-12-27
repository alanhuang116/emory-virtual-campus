import * as THREE from 'three';
import type { EnvironmentState, SurfaceType, WorldQuery } from '../core/types.ts';
import { clamp, fence, smooth, TICK, wrap } from './motor.ts';

const G = 9.81, /** Rider and bicycle, kg. */ MASS = 85, /** ½ρ·CdA/m of somebody sitting upright. */ AIR = 0.0042;
/** Rolling resistance, grip, how fast one rides on it compared with asphalt, and how uneven it is (metres up and down). */
const TYRE: Record<SurfaceType, [number, number, number, number]> = {
  asphalt: [0.006, 0.8, 1, 0], concrete: [0.006, 0.78, 1, 0], track: [0.01, 0.75, 1, 0], metal: [0.007, 0.5, 1, 0], wood: [0.009, 0.6, 0.96, 0.001], brick: [0.009, 0.72, 0.96, 0.0015], stone: [0.01, 0.7, 0.94, 0.002],
  turf: [0.022, 0.6, 0.9, 0.002], gravel: [0.024, 0.5, 0.82, 0.004], dirt: [0.03, 0.52, 0.8, 0.008], grass: [0.042, 0.52, 0.75, 0.009], mulch: [0.07, 0.42, 0.56, 0.013], water: [0.2, 0.3, 0.4, 0],
};
/** Metres per second on a flat road, whoever just pedals on; and what he slows down to while the bars are turned all the way. */
export const FAST = 8.5, ROUND = 3.6;
/** What a bend may ask for sideways, m/s²; how far one sees him lean at most, in radians, for he sits upright, turns the bars and is no racer: less than half of what the bend would need; and so much further than it needs one sees the bars turn. */
const ASIDE = 3.6, LEANS = 0.18, SHOWN = 0.2;
/** Unevenness finer than the height map knows, −1…1: tufts and hollows between 35 cm and a metre. The same place is always the same, so the rear wheel follows the front one. */
const hash = (i: number, j: number): number => { let h = Math.imul(i, 374761393) + Math.imul(j, 668265263); h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 2147483648 - 1; };
const wave = (x: number, z: number): number => { const i = Math.floor(x), j = Math.floor(z), u = x - i, v = z - j, a = u * u * (3 - 2 * u), b = v * v * (3 - 2 * v); return (hash(i, j) * (1 - a) + hash(i + 1, j) * a) * (1 - b) + (hash(i, j + 1) * (1 - a) + hash(i + 1, j + 1) * a) * b; };
const tufts = (x: number, z: number): number => 0.62 * wave(x * 1.15, z * 1.15) + 0.38 * wave(x * 2.9 + 7.3, z * 2.9);
/** Tightest circle at walking pace: 1.3 m; and with his feet on the ground beside it, the bars turned as far as they go. */
const TIGHT = 0.77, WALKED = 1.3, BRAKE = 5.5;
/** A step up to this height is rolled over; more within 80 cm is a stair, a bank or a wall, and he stops before it. */
const KERB = 0.21, STAIR = 0.28;
/** What a wheel gets up on, the front one and the rear one when the front is up already; a drop he does not let a wheel down slowly, and one he never rides over. Only a hop takes him over an edge. */
const UP = 0.26, UP2 = 0.34, SILL = 0.35, SHEER = 1.35, /** So much more when he stands astride and pushes or turns it: he lifts it with his hands. */ LIFT = 0.17; /** Metres per second at which things he stands in push him out, besides the speed at which he rides into them. */ const YIELD = 1.2;
/** Standing with the left foot down. */
const LEAN = -0.075;
const BIN = 0.4, FAR = 40, DOWN = new THREE.Vector3(0, -1, 0);

/** What the rider wants in this tick. */
export interface Ride {
  /** −1…1, right positive. */ steer: number; /** 0…1 */ pedal: number;
  /** 0…1; held at a standstill he pushes himself back. */ brake: number;
  /** Metres per second he will not exceed, for people ahead. */ limit: number; /** Curvature added to go round somebody. */ round: number;
  /** Metres per second at which he walks it along, astride; back is negative, 0: he rides. */ shove: number;
  /** Radians per second at which he lifts it round on the spot, about its middle; right positive. */ swing?: number;
}

/** The ground under one wheel as it was seen a moment before the wheel got there. Stations are metres travelled. */
class Track {
  /** The ground straight below the axle at the last look: over an edge the wheel still rests on the rim for a hand's breadth. */ below = 0;
  private s = new Float64Array(12).fill(-1e9); private y = new Float32Array(12); private deck = new Uint8Array(12); private n = 0;
  clear(): void { this.s.fill(-1e9); }
  put(s: number, y: number, deck: boolean): void { const i = this.n++ % 12; this.s[i] = s; this.y[i] = y; this.deck[i] = deck ? 1 : 0; }
  /** Height a wheel of radius r has at station s: a round wheel meets an edge before it is over it. `ground` is the exact terrain there. */
  under(s: number, r: number, ground: number): number {
    const S = this.s, Y = this.y; let a = -1, b = -1;
    for (let i = 0; i < 12; i++) { if (S[i] <= s) { if (S[i] > s - 0.8 && (a < 0 || S[i] > S[a])) a = i; } else if (S[i] < s + 0.8 && (b < 0 || S[i] < S[b])) b = i; }
    let y = ground; if (a >= 0 && b >= 0) { if (this.deck[a] || this.deck[b]) y = Y[a] + ((Y[b] - Y[a]) * (s - S[a])) / (S[b] - S[a]); } else if (a >= 0 && this.deck[a]) y = Y[a]; else if (b >= 0 && a < 0 && this.deck[b]) y = Y[b];
    this.below = y; let top = y; for (let i = 0; i < 12; i++) { const d = S[i] - s; if (d < r && d > -r && Y[i] > y + 0.02) top = Math.max(top, Y[i] + Math.sqrt(r * r - d * d) - r); } return top;
  }
}

/** Place and attitude of the frame: the point between the wheels on the ground, radians, right and nose-up positive; metres rolled. */
export interface Attitude { x: number; y: number; z: number; yaw: number; pitch: number; lean: number; steer: number; gone: number; /** Metres the front wheel has rolled, which goes the longer way round. */ front: number }
export const attitude = (): Attitude => ({ x: 0, y: 0, z: 0, yaw: 0, pitch: 0, lean: 0, steer: 0, gone: 0, front: 0 });

/**
 * A bicycle with its rider. It turns because it leans: the bend asked for builds up like a lean does, the faster the slower, and is never tighter than grip allows.
 * Legs, air, tyres, brakes and the hill are forces on 85 kg. Each wheel finds its own ground, so kerbs are climbed one wheel after the other. It never falls;
 * before stairs, banks and walls it stops by itself.
 */
export class Cycle {
  /** Contact of the rear wheel. */ rx = 0; rz = 0; yaw = 0; /** Metres per second along the frame. */ v = 0; /** 1/m, right positive. */ bend = 0; lean = 0; steer = 0; yF = 0; yR = 0; /** Metres rolled, the rear wheel and the front one. */ gone = 0; front0 = 1000; /** He does not ride it, he walks it, a foot on the ground on either side. */ afoot = false; /** 0 … 1: the front wheel goes round further than it points, so he holds it up a little. */ carry = 0; private held = false; /** How much he has been steering lately, 0 … 1: setting it straight costs him no speed, a bend does. */ private round = 0;
  onF = true; onR = true; pedalling = false; /** 0…1 now. */ braking = 0; /** Free way ahead, metres. */ block = 99; surface: SurfaceType = 'asphalt'; bounds: [number, number, number, number] = [-600, -940, 800, 460]; private edge = { x: 0, z: 0 };
  /** People near by: x, z, vx, vz each, and how many. */ folk = new Float32Array(0); folks = 0; /** Moves a point out of moving cars. */ push: ((p: THREE.Vector3, radius: number) => boolean) | null = null; onBump: (strength: number) => void = () => undefined; onEdge: () => void = () => undefined;
  private bendV = 0; private turn = 0; private vF = 0; private vR = 0; private gF = 0; private gR = 0; private back = 0; private down = 0; private hopT = -1; /** From the hop until both wheels are down again: the one way over an edge. */ private leapt = false; private n = 0; private t = 0; private grace = 0; /** How fast one gets on here, and how it shakes: both change within a metre or two, not at the edge of the lawn. */ private ease = 1; private rough = 0; /** The rider wants no shaking. */ calm = false;
  private front = new Track(); private rear = new Track(); private bins = new Int32Array(FAR).fill(-1); private prof = new Float32Array(FAR); private bx = new Float32Array(FAR); private bz = new Float32Array(FAR); private next = 0; /** Feelers to the left, in the middle and to the right, at the height of the axle and just over a kerb: distance; 1 a trunk, 2 a wall met at an angle, 3 a wall across the way; which way round. */ private feel = new Float32Array(6); private kind = new Uint8Array(6); private bow = new Float32Array(6); private first = 0; private side = 0; private clear = 0; private care = false; /** m/s² the brakes are good for on this ground. */ private firm = BRAKE; /** The heading he had before he went round something, and whether he is on the way back to it. */ private aim = 0; private astray = 0;
  private o = new THREE.Vector3(); private d = new THREE.Vector3(); private q = new THREE.Vector3(); private hit = { y: 0, deck: false };
  private was = attitude(); private now = attitude();
  constructor(private world: WorldQuery, private env: Pick<EnvironmentState, 'wind' | 'wetness' | 'snowCover'>, readonly base = 1.02, readonly radius = 0.34) {}

  /** Put it down with its middle at x, z. `free`: metres it may roll before racks and walls count. */
  place(x: number, z: number, yaw: number, from: number, free = 0, lean = LEAN): void {
    const s = Math.sin(yaw), c = -Math.cos(yaw), h = this.base / 2; this.rx = x - s * h; this.rz = z - c * h; this.yaw = yaw; this.v = this.bend = this.bendV = this.turn = this.vF = this.vR = this.back = this.braking = 0; this.hopT = -1; this.leapt = this.afoot = this.held = false; this.round = 0; this.onF = this.onR = true; this.gone = this.front0 = 1000; this.grace = free;
    this.front.clear(); this.rear.clear(); this.bins.fill(-1); this.floor(x + s * h, z + c * h, from + 0.45); this.yF = this.gF = this.hit.y; this.floor(this.rx, this.rz, from + 0.45); this.yR = this.gR = this.hit.y;
    this.down = 1; this.ease = TYRE[this.world.surfaceAt(this.rx, this.rz)][2]; this.rough = 0; this.lean = lean; this.steer = 0; this.fill(this.now); this.fill(this.was); this.block = 99; this.feel.fill(99); this.kind.fill(0); this.side = 0;
  }
  /** Both wheels off the ground for a moment, the front one first. */
  hop(): void { if (this.onF && this.onR && this.hopT < 0 && Math.abs(this.v) > 0.6) { this.hopT = 0; this.leapt = true; } }
  get air(): boolean { return !this.onF && !this.onR; }

  private floor(x: number, z: number, from: number): void {
    const w = this.world, g = w.groundHeight(x, z), h = w.raycast(this.o.set(x, from, z), DOWN, 1.7), t = this.hit; if (h && (g > from || h.point.y > g)) { t.y = h.point.y; t.deck = true; } else { t.y = g; t.deck = false; }
  }

  step(w: Ride): void {
    const { base: L, radius: r } = this, dt = TICK; Object.assign(this.was, this.now); this.n++; this.t += dt; const sx = Math.sin(this.yaw), sz = -Math.cos(this.yaw), fx = this.rx + sx * L, fz = this.rz + sz * L; this.sense(fx, fz, sx, sz);
    const pitch = Math.atan2(this.yF - this.yR, L), air = this.air, env = this.env; this.surface = this.world.surfaceAt(this.rx, this.rz); const [drag, dry, pace, tuft] = TYRE[this.surface], near = Math.min(1, (0.6 + Math.abs(this.v)) * dt); this.ease += (pace - this.ease) * near; this.rough += ((this.calm || air ? 0 : tuft) - this.rough) * near; const grip = dry * (1 - 0.35 * env.wetness) * (1 - 0.55 * env.snowCover), firm = (this.firm = Math.min(BRAKE, grip * G * 0.8));
    // ---- along: legs, hill, air, tyres, brakes ----
    let v = this.v; this.pedalling = w.pedal > 0.05 && w.brake < 0.05 && this.block > 0.55 && !air; this.round += (Math.abs(this.turn) - this.round) * Math.min(1, dt / 0.25); const best = FAST * this.ease, top = Math.min(best * w.pedal, best - Math.max(0, best - ROUND) * smooth(0.45, 1, this.round)), rel = v - (env.wind.x * sx + env.wind.z * sz);
    if (w.shove) this.held = true; if (this.held && !air) { v += clamp(w.shove - v, -3 * dt, 3 * dt); this.braking = this.back = 0; this.pedalling = false; this.held = !!w.shove || (v !== 0 && w.pedal <= 0.05 && w.brake < 0.5); } /* whoever walks it also stops it, on a hill too */ else if (!air) {
      let a = -G * Math.sin(pitch) - AIR * rel * Math.abs(rel), b = w.brake * (v > 0 ? 1 : 0); if (v > 0.2) { // he minds the stairs, the people and his own speed
        const need = (v * v) / (2 * Math.max(0.06, this.block - 0.3)); this.care = need > (this.care ? 0.4 : this.side ? 3.6 : 2.2) || this.block < 0.32; if (this.care) b = Math.max(b, (need + Math.max(0, -G * Math.sin(pitch))) / firm); if (v > w.limit) b = Math.max(b, clamp((v - w.limit) * 0.9, 0, 0.8)); const keep = 12.5 * this.ease; if (v > keep && w.pedal > 0) b = Math.max(b, (v - keep) * 0.4); if (w.pedal > 0.05 && this.round > 0.3) b = Math.max(b, clamp((v - top - 0.3) * 0.6, 0, 0.52)); /* into a bend he takes some speed off, and rides on behind it */
      }
      const over = this.yR - this.yF > 0.42 && v >= 0; if (over) { b = 0; v = Math.max(v, 1.2); } // the front wheel is down over an edge: now the rear one has to follow
      if (b > 0.05) this.pedalling = false; const watt = 520 * (1 + 0.6 * (1 - smooth(1, 4.5, v))); if (this.pedalling && v < top) a += ((Math.min(330, watt / Math.max(0.8, v)) + 0.85 * MASS * G * Math.max(0, Math.sin(pitch)) * (1 - smooth(0.8, 1.6, v))) * clamp((top - v) / 0.5, 0, 1)) / MASS; // on a bank he stands up in the pedals: he always gets going again
      this.braking = Math.min(1, b); const stop = firm * this.braking + (drag + 0.02 * env.snowCover) * G + (!this.pedalling && Math.abs(v) < 1.4 ? 0.5 : 0); v += a * dt; const k = stop * dt; v = Math.abs(v) <= k ? 0 : v - Math.sign(v) * k;
      if (!this.pedalling && this.back <= 0 && Math.abs(v) < 0.3) v = 0; // a foot on the ground holds him, also on a hill
      this.back = w.brake > 0.5 && w.pedal <= 0.05 && this.v <= 0.06 ? this.back + dt : 0; if (this.back > 0.25) v = Math.max(-0.85 / (1 + 0.31 * Math.abs(this.bend)), this.v - 2.5 * dt); /* also up a hill */ else if (this.back > 0 && this.v >= 0) v = 0; else if (this.v < 0 && this.back <= 0) v = Math.min(0, this.v + 3 * dt);
    }
    // ---- across: the bars, and the bend that comes with them ----
    this.afoot = this.held || !!w.swing || this.back > 0 || v < 0; this.turn += clamp(w.steer - this.turn, -5 * dt, 5 * dt); const s2 = Math.max(0.01, v * v), most = Math.min(this.afoot ? WALKED : TIGHT, Math.min(ASIDE, grip * G * 0.62) / s2), j = this.first, d = this.feel[j] + r; let past = 0; // as long as the visitor does not steer he goes round trunks and turns in along walls by himself
    if (w.pedal > 0.05 && Math.abs(w.steer) < 0.2) past = this.kind[j] === 1 ? (this.side * 1.9) / Math.max(4, d * d) : this.kind[j] === 2 ? this.bow[j] / Math.max(0.8, d - 0.6) : 0; past += w.round; if (Math.abs(w.steer) > 0.05 || v < 0.5 || this.kind[j] === 2) this.astray = 0; else if (past) { if (!this.astray) this.aim = this.yaw; this.astray = 1; } else if (this.astray) { const e = wrap(this.aim - this.yaw); if (Math.abs(e) < 0.012 || Math.abs(e) > 1.2) this.astray = 0; else past = clamp((e * 2.4) / Math.max(1.5, v), -0.22, 0.22); } // and back to his own line behind it
    const want = clamp(this.turn * most + past, -most, most), om = 10 - 2.5 * smooth(2, 8, v);
    if (!air) { this.bendV += (om * om * (want - this.bend) - 1.9 * om * this.bendV) * dt; this.bend += this.bendV * dt; }
    let rate = v * this.bend; const slow = 1 - Math.min(1, Math.abs(v) / 0.45); if (slow > 0 && !air && !this.afoot && w.pedal > 0.05) rate += clamp(this.turn + Math.sign(past), -1, 1) * 0.85 * slow; // pushes off to that side
    const px = this.rx, pz = this.rz, pa = this.yaw, m = pa + rate * dt * 0.5, go = v * Math.cos(pitch) * dt; this.yaw = wrap(this.yaw + rate * dt); this.rx += Math.sin(m) * go; this.rz -= Math.cos(m) * go; this.gone += v * dt; this.front0 += Math.sign(v) * Math.hypot(v, rate * L) * dt; this.v = v; if (this.grace > 0) this.grace -= Math.abs(v) * dt;
    if (w.swing && !air) { const h = L / 2, x = this.rx + Math.sin(this.yaw) * h, z = this.rz - Math.cos(this.yaw) * h; this.yaw = wrap(this.yaw + w.swing * dt); this.rx = x - Math.sin(this.yaw) * h; this.rz = z + Math.cos(this.yaw) * h; this.turn += (Math.sign(w.swing) - this.turn) * 5 * dt; this.look(); this.bins.fill(-1); this.feel.fill(99); this.kind.fill(0); this.side = this.astray = 0; } // nothing he knew of the way ahead holds any longer
    const mx = this.rx, mz = this.rz; this.collide(this.grace > 0, w.pedal > 0.05); if (mx !== this.rx || mz !== this.rz) { const real = ((this.rx - px) * Math.sin(m) - (this.rz - pz) * Math.cos(m)) / dt, d = this.v - Math.sign(this.v) * clamp(real * Math.sign(this.v), 0, Math.abs(this.v)); /* a push gives no speed */ if (Math.abs(d) > 0.25) this.v -= d * Math.min(1, 14 * dt); } // wheels and feet do not turn on the spot when he is held between two racks
    const e = this.edge; e.x = this.rx; e.z = this.rz; if (fence(e, px, pz, this.bounds)) { this.rx = e.x; this.rz = e.z; this.v *= 0.9; this.onEdge(); }
    // ---- up and down, each wheel for itself ----
    if (this.hopT >= 0) {
      const was = this.hopT; this.hopT += dt; if (was < 0.07 && this.hopT >= 0.07) { this.vF = 2.55; this.yF += 0.012; this.onF = false; } if (was < 0.12 && this.hopT >= 0.12) { this.vR = 2.45; this.yR += 0.012; this.onR = false; this.hopT = -1; }
    }
    let gF = this.underF(), gR = this.underR(), bump = 0;
    const lift = w.shove || w.swing || this.back > 0.25 ? LIFT : 0, sill = Math.abs(v) < 2.5 ? SILL + lift : SHEER; if (gF > this.yF + UP + lift || gR > this.yR + (this.yF > this.yR + 0.12 ? UP2 : UP) + lift || (!this.leapt && ((this.front.below < this.yF - sill && this.yF < this.gF + 0.25) || (this.rear.below < Math.min(this.yR, this.yF + 0.1) - sill && this.yR < this.gR + 0.25)))) { this.rx = px; this.rz = pz; this.yaw = pa; this.gone -= v * dt; this.v = v = 0; if (w.swing) this.look(); gF = this.underF(); gR = this.underR(); } // met from the side, backward or while turning on the spot: too high or too deep for a wheel
    this.vF -= G * dt; let y = this.yF + this.vF * dt; if (y <= gF) {
      const hard = -this.vF + Math.max(0, (gF - this.gF) / dt); if (hard > 0.9 || !this.onF) bump = Math.max(bump, hard); y = Math.min(gF, Math.max(y, this.yF) + (0.7 + Math.abs(v)) * dt); this.vF = clamp((gF - this.gF) / dt, -3, 1.5) * (gF > this.gF + 0.004 ? 0.5 : 1); this.onF = true;
    } else if (y > gF + 0.012) this.onF = false; this.yF = y; this.gF = gF;
    this.vR -= G * dt; y = this.yR + this.vR * dt; if (y <= gR) {
      const hard = -this.vR + Math.max(0, (gR - this.gR) / dt); if (hard > 0.9 || !this.onR) bump = Math.max(bump, hard * 0.8); y = Math.min(gR, Math.max(y, this.yR) + (0.7 + Math.abs(v)) * dt); this.vR = clamp((gR - this.gR) / dt, -3, 1.5) * (gR > this.gR + 0.004 ? 0.5 : 1); this.onR = true;
    } else if (y > gR + 0.012) this.onR = false; this.yR = y; this.gR = gR; if (this.leapt && this.hopT < 0 && this.onF && this.onR) this.leapt = false;
    if (bump > 0.9 && this.t > 0.18) { this.t = 0; this.v *= 1 - 0.05 * Math.min(2, bump); this.onBump(clamp((bump - 0.7) / 3.2, 0.05, 1)); }
    // ---- what is seen: the bars turn first, the bicycle comes round behind them and leans a little; a hint of the wobble at walking pace, a foot on the ground at rest ----
    this.down += ((Math.abs(v) < 0.4 && !this.afoot ? 1 : 0) - this.down) * 6 * dt; const wob = this.afoot ? 0 : smooth(0.2, 0.7, Math.abs(v)) * (1 - smooth(1.2, 2.8, Math.abs(v))) * Math.sin(this.n * TICK * 7.2);
    const lean = LEANS * Math.tanh((3.2 * v * v * this.bend) / G); this.lean += ((lean + 0.02 * wob) * (1 - this.down) + LEAN * this.down - this.lean) * 22 * dt;
    const half = (this.bend + want) / 2, own = Math.atan(L * half), st = own + (this.afoot ? 0 : SHOWN * clamp(half / most, -1, 1) * Math.max(0, 1 - Math.abs(own) / 0.68) * smooth(0.4, 1.6, v)) + 0.05 * wob + this.turn * 0.55 * slow, far = this.afoot ? 0.62 : 0.5; /* further round, the inner grip would be in his belly, or in the thigh that comes up */ this.steer += clamp((clamp(st, -far, far) - this.steer) * 20, -3.2, 3.2) * dt; /* no faster than arms do it */
    this.carry = this.afoot ? smooth(0.06, 0.24, Math.abs(Math.atan(L * this.bend)) - Math.abs(this.steer)) * smooth(0.05, 0.3, Math.abs(v)) : 0; this.fill(this.now);
  }
  /** Lifted round, the wheels stand where they never rolled: what is below them there, also on a bridge. */
  private look(): void { const L = this.base; this.front.clear(); this.rear.clear(); this.floor(this.rx + Math.sin(this.yaw) * L, this.rz - Math.cos(this.yaw) * L, this.yF + 0.45); this.front.put(this.gone, this.hit.y, this.hit.deck); this.floor(this.rx, this.rz, this.yR + 0.45); this.rear.put(this.gone, this.hit.y, this.hit.deck); }
  /** Height of the ground that carries the front wheel now, and the rear one. */
  private underF(): number { const L = this.base; return this.front.under(this.gone, this.radius, this.world.groundHeight(this.rx + Math.sin(this.yaw) * L, this.rz - Math.cos(this.yaw) * L)); }
  private underR(): number { return this.rear.under(this.gone, this.radius, this.world.groundHeight(this.rx, this.rz)); }
  /** Where it stands once nobody holds it any more: both wheels on what is below and beside them, looked at afresh, for they may have come round in a tight circle; what is higher than a rim they already lean on is a wall beside them. */
  rest(a: Attitude): void {
    const s = Math.sin(this.yaw), c = -Math.cos(this.yaw), r = this.radius; for (const front of [true, false]) { const t = front ? this.front : this.rear, y = front ? this.yF : this.yR, l = front ? this.base : 0; t.clear(); for (let i = -2; i <= 2; i++) { const d = i * 0.12; this.floor(this.rx + s * (l + d), this.rz + c * (l + d), y + 0.45); if (!i || this.hit.y + Math.sqrt(r * r - d * d) - r < y + 0.05) t.put(this.gone + d, this.hit.y, this.hit.deck); } }
    this.yF = this.underF(); this.yR = this.underR(); this.fill(a);
  }
  private fill(a: Attitude): void { const h = this.base / 2, s = Math.sin(this.yaw), c = -Math.cos(this.yaw); a.x = this.rx + s * h; a.z = this.rz + c * h; a.y = (this.yF + this.yR) / 2; a.yaw = this.yaw; a.pitch = Math.atan2(this.yF - this.yR, this.base); a.lean = this.lean; a.steer = this.steer; a.gone = this.gone; a.front = this.front0; }
  /** Between the last two ticks. */
  attitude(k: number, o: Attitude): Attitude {
    const a = this.was, b = this.now, m = (x: number, y: number): number => x + (y - x) * k; o.x = m(a.x, b.x); o.y = m(a.y, b.y); o.z = m(a.z, b.z); o.yaw = wrap(a.yaw + wrap(b.yaw - a.yaw) * k); o.pitch = m(a.pitch, b.pitch); o.lean = m(a.lean, b.lean); o.steer = m(a.steer, b.steer); o.gone = m(a.gone, b.gone); o.front = m(a.front, b.front);
    if (this.rough > 1e-4) { const h = this.base / 2, s = Math.sin(o.yaw) * h, c = -Math.cos(o.yaw) * h, f = tufts(o.x + s, o.z + c) * this.rough, r = tufts(o.x - s, o.z - c) * this.rough; o.y += (f + r) / 2; o.pitch += (f - r) / this.base; } return o; // only what is seen: the way he rides stays as it is
  }

  /** Looks at the ground in front of the wheels and at the way ahead, one or two rays a tick. */
  private sense(fx: number, fz: number, sx: number, sz: number): void {
    const v = this.v, still = Math.abs(v) < 0.35, dir = v < 0 ? -1 : 1, a = still ? 0 : dir * (0.3 + 0.012 * Math.abs(v)), k = this.n % 6;
    if (k % 2 === 0) { if (still && Math.abs(this.turn) > 0.05) this.front.clear(); this.floor(fx + sx * a, fz + sz * a, this.yF + 0.45); this.front.put(this.gone + a, this.hit.y, this.hit.deck); }
    else { this.floor(this.rx + sx * a, this.rz + sz * a, this.yR + 0.45); this.rear.put(this.gone + a, this.hit.y, this.hit.deck); }
    if (dir < 0) { this.block = 99; this.side = 0; return; } const reach = (v * v) / (1.45 * this.firm) + 1.7, b0 = Math.ceil(this.gone / BIN), b1 = Math.min(b0 + FAR - 4, Math.floor((this.gone + reach) / BIN));
    let b = b0; while (b <= b1 && this.bins[b % FAR] === b) b++; if (b > b1) for (let i = b0; i <= b1; i++) { const d = i * BIN - this.gone, y = this.yaw + this.bend * d * 0.5; if (Math.abs(fx + Math.sin(y) * d - this.bx[i % FAR]) + Math.abs(fz - Math.cos(y) * d - this.bz[i % FAR]) > 0.16) { b = i; break; } } // he goes another way than he did when he looked there
    for (let two = 0; two < 2 && (b <= b1 || (!two && k % 3 === 0)); two++) { // the profile of the way he is about to go, in steps of 40 cm
      if (b > b1) { if (this.next < b0 || this.next > b1) this.next = b0; b = this.next++; }
      const d = b * BIN - this.gone, y = this.yaw + this.bend * d * 0.5, i = b % FAR; this.floor((this.bx[i] = fx + Math.sin(y) * d), (this.bz[i] = fz - Math.cos(y) * d), (this.bins[(b - 1) % FAR] === b - 1 ? this.prof[(b - 1) % FAR] : this.yF) + 0.55); this.bins[i] = b; this.prof[i] = this.hit.y; b++;
    }
    const { feel, kind, bow } = this, run = v * TICK; for (let i = 0; i < 6; i++) feel[i] -= run; if (this.n & 1) { // walls, benches, cars, trunks at the height of the axle; the edging of a bed or a low step, too narrow for the profile, just over what a wheel gets up on
      const low = (this.n & 3) === 3, i = ((this.n >> 2) % 3) + (low ? 3 : 0), e = ((i % 3) - 1) * 0.34, b = Math.min(b1, b0 + 9), far = this.bins[b % FAR] === b ? b * BIN - this.gone : 0, up = far > 0.5 ? clamp((this.prof[b % FAR] - this.yF) / far, -0.4, 0.4) : 0, l = Math.hypot(1, up), y = this.yaw + this.bend * Math.min(2, reach) * 0.4, dx = Math.sin(y), dz = -Math.cos(y);
      const h = this.world.raycast(this.o.set(fx - sz * e, this.yF + (low ? 0.25 : this.radius + 0.06), fz + sx * e), this.d.set(dx / l, up / l, dz / l), Math.max(reach, 1.2 * v + 1.7) + 0.3); feel[i] = 99; kind[i] = 0;
      if (h && Math.abs(h.normal.y) < 0.5 && this.grace <= 0 && !(low && h.surface === 'wood')) {
        const face = -(h.normal.x * dx + h.normal.z * dz), across = h.normal.z * dx - h.normal.x * dz; feel[i] = h.distance - this.radius; if (h.surface === 'wood') { kind[i] = 1; bow[i] = across * 0.25 - e; } else if (face > 0.75) { const end = e !== 0 && feel[low ? 4 : 1] > feel[i] + 0.4; kind[i] = end ? 2 : 3; if (end) bow[i] = -Math.sign(e) * 0.55; } /* only the end of something, beside his way: he goes round it */ else if (face > 0.02) { kind[i] = 2; bow[i] = (Math.sign(across) * (1 - Math.sqrt(1 - face * face))) / face; } else feel[i] = 99;
      }
      let j = 0; for (let q = 1; q < 6; q++) if (feel[q] < feel[j]) j = q; this.first = j; if (kind[j] === 1) { if (!this.side) this.side = bow[j] < 0 ? -1 : 1; this.clear = 0; } else if (++this.clear > 4 || kind[j]) this.side = 0; // he does not change his mind about the side of a trunk
    }
    let free = 99, last = this.yF; for (let i = 0; i < 6; i++) if (kind[i] & 1 && feel[i] < free) free = feel[i]; for (let b = b0; b <= b1; b++) { // stairs, banks and drops: too much up or down within 80 cm
      if (this.bins[b % FAR] !== b) break; const y = this.prof[b % FAR], y2 = this.bins[(b - 2) % FAR] === b - 2 ? this.prof[(b - 2) % FAR] : this.yF, d = b * BIN - this.gone, x1 = fx + sx * d, z1 = fz + sz * d;
      if (Math.abs(y - y2) > STAIR || y - last > KERB + 0.12 * BIN || (this.world.surfaceAt(x1, z1) === 'water' && y - this.world.groundHeight(x1, z1) < 0.3)) { free = Math.min(free, d - 2 * BIN + 0.05); break; } last = y;
    }
    this.block = Math.max(0, free);
  }

  /** Moves a point out of the people near by. */
  private apart(q: THREE.Vector3): boolean { let hit = false; const f = this.folk; for (let i = 0; i < this.folks; i++) { const dx = q.x - f[i * 4], dz = q.z - f[i * 4 + 1], d2 = dx * dx + dz * dz; if (d2 >= 0.4 || d2 < 1e-6) continue; const d = Math.sqrt(d2), k = (0.63 - d) / d; q.x += dx * k; q.z += dz * k; hit = true; } return hit; }
  /** Front wheel, middle and rear wheel keep out of walls and people. The front is turned aside, so he slides along what he meets at an angle. */
  private collide(free: boolean, on: boolean): void {
    const { q, world: w } = this, L = this.base, x0 = this.rx, z0 = this.rz, a0 = this.yaw; let into = 0, rub = 0, hit = 0, shoved = false;
    for (let i = 0; i < 3; i++) {
      const s = Math.sin(this.yaw), c = -Math.cos(this.yaw), o = i === 0 ? L + 0.1 : i === 1 ? L / 2 : -0.08, side = i === 1 ? this.lean * 1.1 : 0, x = this.rx + s * o - c * side, z = this.rz + c * o + s * side, foot = (i === 0 ? this.yF : i === 1 ? (this.yF + this.yR) / 2 : this.yR) - 0.04; q.set(x, foot, z); // the round end of the capsule reaches down to 26 cm over the ground: what is lower the wheels roll over
      const a = !free && w.resolveCapsule(q, 0.3, 1.7), b = i !== 1 && this.apart(q), c2 = (this.n & 1) === (i & 1) && i !== 2 && this.push ? this.push(q, 0.35) : false; if (!a && !b && !c2) continue;
      if (c2) shoved = true; const dx = q.x - x, dz = q.z - z, along = dx * s + dz * c, across = dx * -c + dz * s, l = Math.hypot(along, across); if (l < 1e-6) continue; hit = Math.max(hit, l / TICK); this.rx += s * along; this.rz += c * along;
      if (i === 0) { const t = clamp((across / L) * 1.5, -0.25, 0.25); this.yaw = wrap(this.yaw + t + (on && Math.abs(this.v) < 0.6 && Math.abs(across) > 0.15 * Math.abs(along) ? 0.9 * TICK * Math.sign(across) : 0)); rub += Math.abs(t); /* caught at a corner he turns off it */ into = Math.max(into, (-along / TICK) * smooth(0.45, 0.85, (along * along) / (l * l))); } else { this.rx += -c * across; this.rz += s * across; if (i === 2 && this.v < 0) into = Math.max(into, (along / TICK) * smooth(0.45, 0.85, (along * along) / (l * l))); }
    }
    if (!hit) return; const v = this.v;
    if (!shoved) { // What he stands in already, when the rack counts again behind him, gives him back gently, not in one tick.
      const dx = this.rx - x0, dz = this.rz - z0, da = wrap(this.yaw - a0), far = Math.hypot(dx, dz), k = ((YIELD + 1.2 * Math.max(0, far > 1e-6 ? (v * (dz * Math.cos(a0) - dx * Math.sin(a0))) / far : 0)) * TICK) / Math.max(far, Math.abs(da) * L, 1e-6);
      if (k < 1) { this.rx = x0 + dx * k; this.rz = z0 + dz * k; this.yaw = wrap(a0 + da * k); hit *= k; }
    }
    if (v > 0) this.v = Math.max(0, v * (1 - 0.5 * rub) - Math.min(v, into) - 0.6 * TICK); else if (v < 0) this.v = Math.min(0, v + Math.min(-v, into) + 0.6 * TICK); // what the change of direction and the rubbing cost
    if (hit > 1.4 && v > 1.4 && this.t > 0.3) { this.t = 0; this.onBump(clamp(hit / 7, 0.1, 1)); } this.bend *= 1 - 6 * TICK; this.bendV *= 1 - 6 * TICK;
  }
}
