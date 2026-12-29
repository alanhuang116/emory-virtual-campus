import * as THREE from 'three';
import type { EnvironmentState, WorldQuery } from '../../../core/types.ts';
import type { Crowns } from '../../../player/crowns.ts';
import { STRIDE, type Look } from './look.ts';
import { clamp } from './moving.ts';

/**
 * Bubbles in the air. A bubble weighs hardly more than the air in it, so it goes with every breath of wind at once, and only slowly makes a way of its own: it sinks by a hand's breadth a second, large ones that are still full of warm breath not even that.
 * What happens to it afterwards is what happens on a lawn: the film drains, turns thin at the top and breaks; or something is in the way, a blade of grass, a leaf, somebody's sleeve, a raindrop, another bubble.
 * All numbers live in arrays that are made once. Metres, seconds, world axes.
 */
export const DROPS = 56, WALLS = 8;
/** What a bubble is doing. */ const FREE = 0, BURSTS = 1, SITS = 2, /** How fast an opening film draws back, m/s. */ BACK = 10, NU = 1.5e-5;
/** How the air turns and wavers besides the wind: waves of so many metres that are carried along by it, each blowing square to the way it runs, so that nowhere air is made out of nothing. */
const WAVES = [0.45, 0.8, 1.3, 2.1, 3.4, 5.5, 9, 15], K = new Float32Array(WAVES.length * 8);
{ let s = 11; const rnd = (): number => (s = (s * 16807) % 2147483647) / 2147483647, k = new THREE.Vector3(), d = new THREE.Vector3(); let sum = 0; WAVES.forEach((l, i) => { const a = 2.39996 * i + rnd(), e = 0.45 * (rnd() * 2 - 1); k.set(Math.cos(a) * Math.cos(e), Math.sin(e), Math.sin(a) * Math.cos(e)); d.set(rnd() - 0.5, rnd() - 0.5, rnd() - 0.5).cross(k).normalize(); const w = Math.pow(l, 0.36); sum += (w * w) / 2; const m = (2 * Math.PI) / l; K.set([k.x * m, k.y * m, k.z * m, d.x * w, d.y * w * 0.8, d.z * w, rnd() * 6.283, 0.22 * m * Math.sqrt(l) * (rnd() < 0.5 ? -1 : 1)], i * 8); }); const q = 1 / Math.sqrt(sum); for (let i = 0; i < WAVES.length; i++) for (let c = 3; c < 6; c++) K[i * 8 + c] *= q; }

const O = new THREE.Vector3(), D = new THREE.Vector3(), N = new THREE.Vector3(), DOWN = new THREE.Vector3(0, -1, 0);
/** One that still hangs on the ring: a part of a ball, open where the ring is. `open`: the cosine of that opening from its middle; above 1: closed. */
export interface Held { on: boolean; x: number; y: number; z: number; r: number; /** Toward the ring. */ dx: number; dy: number; dz: number; open: number; film: number; thin: number; stir: number; seed: number; turn: number; e2: number; e3: number }
/** Somebody about whom the air flows: feet, speed, half as wide as he is, metres high. */
export interface Body { x: number; y: number; z: number; vx: number; vz: number; r: number; h: number }

export class Drift {
  n = 0; private x: Float32Array; private y: Float32Array; private z: Float32Array; /** Its own speed against the air. */ private wx: Float32Array; private wy: Float32Array; private wz: Float32Array; private r: Float32Array; private age: Float32Array; private life: Float32Array;
  /** How far it is drawn out along an axis, and how fast that changes (as a second number that chases the first); the axis; how pointed it is. */ private q: Float32Array; private p: Float32Array; private ax: Float32Array; private ay: Float32Array; private az: Float32Array; private e3: Float32Array;
  private film: Float32Array; private thin: Float32Array; private stir: Float32Array; private seed: Float32Array; private turn: Float32Array; private spin: Float32Array; private warm: Float32Array; private ice: Float32Array; private chill: Float32Array;
  private hx: Float32Array; private hy: Float32Array; private hz: Float32Array; private hole: Float32Array; private is: Float32Array; private t: Float32Array; private mate: Float32Array; private free: Float32Array;
  private floor: Float32Array; private soft: Float32Array; private px: Float32Array; private py: Float32Array; private pz: Float32Array; private pd: Float32Array; private near: Float32Array; private ux: Float32Array; private uy: Float32Array; private uz: Float32Array; /** The air where it is, before anybody stands in its way: looked up in every second picture. */ private bx: Float32Array; private by: Float32Array; private bz: Float32Array; private all: Float32Array[] = []; private odd = 0;
  /** Drops: place, speed, radius, age; and how high the ground is under them. */ private d = new Float32Array(DROPS * 8); private dg = new Float32Array(DROPS); private dn = 0;
  private time = 0; private dx = 0; private dz = 0; private turnOf = 0; private order: Uint16Array; private far: Float32Array; private sorted = 0; private s = 7;
  /** Whom the air flows round; the first one is the visitor. */ readonly bodies: Body[] = Array.from({ length: 13 }, () => ({ x: 0, y: -99, z: 0, vx: 0, vz: 0, r: 0.2, h: 1.75 })); people = 1; /** Hands that may touch one: x, y, z, how large. */ readonly hands = new Float32Array(16); touches = 0;
  /** So many at most. */ room = 150;
  /** What has been: most of them in the air at the same time, the largest (m across), the longest that one stayed (s). */ most = 0; largest = 0; longest = 0;
  held: Held = { on: false, x: 0, y: 0, z: 0, r: 0.02, dx: 0, dy: 0, dz: 0, open: 0, film: 0.4, thin: 0.5, stir: 0.4, seed: 1, turn: 0, e2: 0, e3: 0 };
  /** One has burst: where, how large, and how much it was heard of. */ burst: (x: number, y: number, z: number, r: number, why: string) => void = () => undefined;

  constructor(readonly cap: number, private world: WorldQuery) {
    const a = (): Float32Array => { const f = new Float32Array(cap); this.all.push(f); return f; }; this.x = a(); this.y = a(); this.z = a(); this.wx = a(); this.wy = a(); this.wz = a(); this.r = a(); this.age = a(); this.life = a(); this.q = a(); this.p = a(); this.ax = a(); this.ay = a(); this.az = a(); this.e3 = a(); this.film = a(); this.thin = a(); this.stir = a(); this.seed = a(); this.turn = a(); this.spin = a(); this.warm = a(); this.ice = a(); this.chill = a();
    this.hx = a(); this.hy = a(); this.hz = a(); this.hole = a(); this.is = a(); this.t = a(); this.mate = a(); this.free = a(); this.floor = a(); this.soft = a(); this.px = a(); this.py = a(); this.pz = a(); this.pd = a(); this.near = a(); this.ux = a(); this.uy = a(); this.uz = a(); this.bx = a(); this.by = a(); this.bz = a(); const all = cap + DROPS + WALLS + 1; this.order = new Uint16Array(all); this.far = new Float32Array(all);
  }
  private rnd(): number { return (this.s = (this.s * 16807) % 2147483647) / 2147483647; }
  clear(): void { this.n = this.dn = 0; this.held.on = false; } reset(): void { this.clear(); this.most = this.largest = this.longest = 0; }

  /** How the air moves at a place. `high`: over the ground. */
  private air(env: EnvironmentState, x: number, y: number, z: number, high: number, out: THREE.Vector3): THREE.Vector3 {
    const h = Math.max(high, 0.02), f = clamp(0.31 * Math.pow(h / 1.5, 0.22), 0.1, 0.72), W = env.wind, X = W.x * f, Z = W.z * f, sun = clamp(env.sunElevation * 2.2, 0, 1) * (1 - env.night) * (1 - 0.8 * env.cloudCover), a = 0.055 + 0.045 * sun + 0.23 * Math.sqrt(X * X + Z * Z), t = this.time; let u = 0, v = 0, w = 0;
    const qx = x - this.dx * 0.8, qz = z - this.dz * 0.8; for (let i = 0; i < K.length; i += 8) { const s = Math.sin(K[i] * qx + K[i + 1] * y + K[i + 2] * qz + K[i + 6] + K[i + 7] * t); u += K[i + 3] * s; v += K[i + 4] * s; w += K[i + 5] * s; }
    const g = h / (h + 0.35); return out.set(X + u * a, (v * a + sun * 0.075 * (0.6 + 0.8 * Math.sin(qx * 0.31 + 1) * Math.sin(qz * 0.27 + t * 0.05))) * g, Z + w * a);
  }

  /** The air goes round somebody, and whoever walks pushes some of it before him. Returns how far from him this place is; 9: far enough. */
  private round(B: Body, x: number, y: number, z: number, S: THREE.Vector3): number { const X = x - B.x, Z = z - B.z, d2 = X * X + Z * Z, up = y - B.y; if (d2 > 1.7 || up < -0.1 || up > B.h + 0.35) return 9; const a = B.r + 0.07, d = Math.sqrt(d2) || 1e-3, nx = X / d, nz = Z / d, rx = S.x - B.vx, rz = S.z - B.vz, k = ((0.85 * a * a) / Math.max(d2, a * a)) * (1 - clamp((up - B.h) / 0.35, 0, 1)), n = rx * nx + rz * nz; S.x += k * (rx - 2 * n * nx); S.z += k * (rz - 2 * n * nz); return d; }
  /** A new one, just off the ring. `v`: how fast it goes, against the ground. Returns its number, or -1. */
  add(env: EnvironmentState, x: number, y: number, z: number, vx: number, vy: number, vz: number, r: number, drawn: number, ax: number, ay: number, az: number, pointed: number, film: number, stir: number, seed: number, turn: number): number {
    while (this.n >= Math.min(this.cap, this.room)) this.oldest(); const i = this.n++, g = this.world.groundHeight(x, z); this.air(env, x, y, z, y - g, O); this.bx[i] = O.x; this.by[i] = O.y; this.bz[i] = O.z; for (let b = 0; b < this.people; b++) this.round(this.bodies[b], x, y, z, O); /* he stands in the wind himself: before his face there is less of it */ this.x[i] = x; this.y[i] = y; this.z[i] = z; this.wx[i] = vx - O.x; this.wy[i] = vy - O.y; this.wz[i] = vz - O.z; this.ux[i] = O.x; this.uy[i] = O.y; this.uz[i] = O.z; this.r[i] = r; this.age[i] = 0;
    // dry air and sun drink the film, damp air keeps it; small ones have less to lose at the top
    const damp = clamp(0.6 * env.wetness + 0.5 * Math.min(1, env.fog * 40) + 0.3 * env.night, 0, 1), k = (1 + 0.65 * damp) * (1 - 0.28 * clamp(env.sunElevation * 1.6, 0, 1) * (1 - env.cloudCover) * (1 - damp)); this.life[i] = clamp(15 * Math.exp(0.42 * (this.rnd() + this.rnd() + this.rnd() - 1.5) * 2) * k * (1 - 0.18 * clamp((r - 0.04) / 0.05, 0, 1)), 5, 48);
    this.q[i] = drawn; this.p[i] = 0; this.ax[i] = ax; this.ay[i] = ay; this.az[i] = az; this.e3[i] = pointed; this.film[i] = film; this.thin[i] = 0.35 + 0.3 * this.rnd(); this.stir[i] = stir; this.seed[i] = seed; this.turn[i] = turn; this.spin[i] = (this.rnd() - 0.5) * 1.6; this.warm[i] = 1; this.ice[i] = 0; this.chill[i] = 0; this.hx[i] = 0; this.hy[i] = 1; this.hz[i] = 0; this.hole[i] = 2; this.is[i] = FREE; this.t[i] = 0; this.mate[i] = -1; this.free[i] = 0.35; this.floor[i] = g; this.soft[i] = 1; this.px[i] = this.py[i] = this.pz[i] = 0; this.pd[i] = -1e6; this.near[i] = this.rnd() * 0.3;
    if (r * 2 > this.largest) this.largest = r * 2; this.count(); return i;
  }
  private count(): void { let k = 0; for (let i = 0; i < this.n; i++) if (this.is[i] !== BURSTS) k++; if (k > this.most) this.most = k; }
  /** How many there are now. */ get aloft(): number { let k = 0; for (let i = 0; i < this.n; i++) if (this.is[i] !== BURSTS) k++; return k; }
  /** The longest that one has stayed so far, whether it is gone or still on its way; seconds. */ get lasted(): number { let t = this.longest; for (let i = 0; i < this.n; i++) if (this.is[i] !== BURSTS && this.age[i] > t) t = this.age[i]; return t; }
  /** Room for a new one: the oldest of those that are far away goes. */
  private oldest(): void { let best = -1, m = -1; for (let i = 0; i < this.n; i++) { const v = this.age[i] / this.life[i]; if (v > m) { m = v; best = i; } } if (best >= 0) this.gone(best); }
  private gone(i: number): void { const l = --this.n, m = this.mate[i]; if (m >= 0) this.mate[m] = -1; if (i !== l) { for (const q of this.all) q[i] = q[l]; const k = this.mate[i]; if (k >= 0) this.mate[k] = i; } }

  /** The film opens at the side that looks this way. */
  pop(i: number, nx: number, ny: number, nz: number, why: string): void {
    if (this.is[i] === BURSTS) return; const m = this.mate[i]; if (m >= 0) { this.mate[m] = this.mate[i] = -1; this.hole[m] = 2; this.q[m] = -0.22; this.p[m] = 0; this.ax[m] = -this.hx[m]; this.ay[m] = -this.hy[m]; this.az[m] = -this.hz[m]; this.free[m] = 0.4; } const l = Math.hypot(nx, ny, nz) || 1; this.is[i] = BURSTS; this.t[i] = 0; this.hx[i] = nx / l; this.hy[i] = ny / l; this.hz[i] = nz / l; this.hole[i] = 0.72; if (this.age[i] > this.longest) this.longest = this.age[i]; this.burst(this.x[i], this.y[i], this.z[i], this.r[i], why); this.splash(i);
  }
  /** What was the film flies on as a few fine drops, away from where it opened. */
  private splash(i: number): void {
    const e = this.eye, dx = this.x[i] - e.x, dy = this.y[i] - e.y, dz = this.z[i] - e.z, far = Math.hypot(dx, dy, dz); if (far > 7) return; const r = this.r[i], many = Math.round((6 + 12 * clamp(r / 0.05, 0, 1.4)) * (1 - far / 9)); if (this.ice[i] > 0.5) return;
    for (let k = 0; k < many; k++) { const o = (this.dn < DROPS ? this.dn++ : Math.floor(this.rnd() * DROPS)) * 8, d = this.d, a = this.rnd() * 6.283, c = 0.6 - 1.55 * this.rnd(), s = Math.sqrt(Math.max(0, 1 - c * c)); N.set(this.hx[i], this.hy[i], this.hz[i]); D.set(N.z, N.x, -N.y).cross(N).normalize(); O.crossVectors(N, D); D.multiplyScalar(Math.cos(a) * s).addScaledVector(O, Math.sin(a) * s).addScaledVector(N, c); d[o] = this.x[i] + D.x * r; d[o + 1] = this.y[i] + D.y * r; d[o + 2] = this.z[i] + D.z * r; D.addScaledVector(N, -c - 0.7).multiplyScalar(0.5 + 1.1 * this.rnd()); d[o + 3] = this.ux[i] + D.x; d[o + 4] = this.uy[i] + D.y; d[o + 5] = this.uz[i] + D.z; d[o + 6] = 0.00012 + 0.00032 * this.rnd() * this.rnd(); d[o + 7] = 0; this.dg[o / 8] = this.floor[i]; }
  }
  /** Drops from elsewhere: off the wand, out of the ring. */
  drip(x: number, y: number, z: number, vx: number, vy: number, vz: number, r: number): void { const o = (this.dn < DROPS ? this.dn++ : Math.floor(this.rnd() * DROPS)) * 8, d = this.d; d[o] = x; d[o + 1] = y; d[o + 2] = z; d[o + 3] = vx; d[o + 4] = vy; d[o + 5] = vz; d[o + 6] = r; d[o + 7] = 0; this.dg[o / 8] = this.world.groundHeight(x, z); }
  private eye = new THREE.Vector3();

  update(dt: number, env: EnvironmentState, eye: THREE.Vector3, crowns: Crowns | null): void {
    if (dt <= 0) return; if (dt > 0.05) dt = 0.05; this.time += dt; this.odd ^= 1; this.dx += env.wind.x * 0.31 * dt; this.dz += env.wind.z * 0.31 * dt; this.eye.copy(eye); const { x, y, z, wx, wy, wz, r, age, life, q, p, e3, thin, stir, turn, spin, warm, hole, is, t, free, floor, soft, near, ux, uy, uz, px, py, pz, pd, bx, by, bz, odd, world } = this, S = O, rain = env.rain, snow = env.snowfall, cold = env.degrees ?? 9; let rays = 2;
    for (let i = this.n - 1; i >= 0; i--) {
      const R = r[i]; age[i] += dt; if (is[i] === BURSTS) { t[i] += Math.min(dt, (0.36 * Math.PI * R) / BACK); const a = 0.76 + (t[i] * BACK) / R; if (a >= 2.7) { this.gone(i); continue; } hole[i] = Math.cos(a); x[i] += ux[i] * dt; y[i] += uy[i] * dt; z[i] += uz[i] * dt; continue; }
      const u = age[i] / life[i], high = y[i] - floor[i];
      if (is[i] === SITS) { q[i] *= Math.exp(-3 * dt); thin[i] += dt * 0.12; if (u >= 1 || rain > 0.05 && this.rnd() < dt * 2.5 * rain) this.pop(i, 0.2, 1, 0.1, 'thin'); continue; }
      // ---- the air here ----
      if (((i ^ odd) & 1) === 0) { this.air(env, x[i], y[i], z[i], high, S); bx[i] = S.x; by[i] = S.y; bz[i] = S.z; } else S.set(bx[i], by[i], bz[i]); if (pd[i] > -1e5) { const far = px[i] * x[i] + py[i] * y[i] + pz[i] * z[i] - pd[i] - R, c = clamp(far / 0.9, 0, 1), into = S.x * px[i] + S.y * py[i] + S.z * pz[i]; if (into < 0) { const k = into * (1 - c); S.x -= px[i] * k; S.y -= py[i] * k; S.z -= pz[i] * k; } if (far < 0.004) { this.pop(i, -px[i], -py[i], -pz[i], 'wall'); continue; } }
      let hit = false; for (let b = 0; b < this.people; b++) { const B = this.bodies[b], d = this.round(B, x[i], y[i], z[i], S), up = y[i] - B.y; if (d < B.r * (up > 1.42 ? 0.62 : 1) + R * 0.9 && up < B.h && (b > 0 || age[i] > 0.7)) { this.pop(i, B.x - x[i], 0, B.z - z[i], 'somebody'); hit = true; break; } } if (hit) continue;
      for (let b = 0; b < this.touches; b++) { const o = b * 4, X = x[i] - this.hands[o], Y = y[i] - this.hands[o + 1], Z = z[i] - this.hands[o + 2]; const s = this.hands[o + 3] + R; if (X * X + Y * Y + Z * Z < s * s && age[i] > 0.6) { this.pop(i, -X, -Y, -Z, 'hand'); hit = true; break; } } if (hit) continue;
      ux[i] = S.x; uy[i] = S.y; uz[i] = S.z;
      // ---- its own way through it ----
      const sp = Math.sqrt(wx[i] * wx[i] + wy[i] * wy[i] + wz[i] * wz[i]), k0 = 4.05e-5 / (R * R), Re = (2 * R) / NU, young = age[i] < 0.6 ? 0.55 + 0.75 * age[i] : 1, k = k0 * (1 + 0.15 * Math.pow(Re * sp, 0.687)) * young, f = 1 / (1 + k * dt), sinks = (0.03 + 0.045 * Math.sqrt(R / 0.01)) * (1 - 0.3 * u) * (1 + 0.5 * this.ice[i]); warm[i] *= Math.exp((-dt * 0.03) / (3.2 * R + 0.03 * 0.6)); const g = k0 * (1 + 0.15 * Math.pow(Re * sinks, 0.687)) * sinks * (1 - warm[i] * clamp(R / 0.05, 0.15, 1.45)); wx[i] *= f; wz[i] *= f; wy[i] = (wy[i] - g * dt) * f; x[i] += (S.x + wx[i]) * dt; y[i] += (S.y + wy[i]) * dt; z[i] += (S.z + wz[i]) * dt;
      // ---- its shape and its film ----
      const om = 0.47 / (R * Math.sqrt(R)), c = Math.cos(om * dt), s = Math.sin(om * dt), fade = Math.exp(-om * dt * 0.045 - dt * 0.35), a0 = q[i] * c + p[i] * s; p[i] = (p[i] * c - q[i] * s) * fade; q[i] = a0 * fade; e3[i] *= Math.exp(-om * dt * 0.09 - dt); if (R > 0.02) { const j = 0.05 * Math.sqrt(dt) * (R / 0.06) * (0.4 + sp + 0.25 * Math.sqrt(S.x * S.x + S.z * S.z)) * (this.rnd() + this.rnd() - 1); p[i] += j; }
      thin[i] += dt * (0.5 + 2.4 * u * u) * (1.6 / life[i]); stir[i] += (0.16 - stir[i]) * (1 - Math.exp(-dt / 4.5)); turn[i] += spin[i] * dt; spin[i] += ((this.rnd() - 0.5) * 1.2 - spin[i] * 0.25) * dt; free[i] -= dt; // whatever swirls in it comes to rest
      if (cold <= -5) { this.chill[i] += dt; const from = clamp(20 + (cold + 5) * 0.75, 7, 20); if (this.chill[i] > from) { this.ice[i] = Math.min(1, this.ice[i] + dt / 6); life[i] += dt; } }
      if (u >= 1) { this.pop(i, 0.25 * (this.rnd() - 0.5), 1, 0.25 * (this.rnd() - 0.5), 'thin'); continue; }
      // ---- what is in its way ----
      const X = x[i] - eye.x, Y = y[i] - eye.y, Z = z[i] - eye.z, e2 = X * X + Y * Y + Z * Z; if (e2 < (R + 0.1) * (R + 0.1) && age[i] > 0.5) { this.pop(i, -X, -Y, -Z, 'lens'); continue; } if (e2 > 4900) { if (age[i] > this.longest) this.longest = age[i]; this.gone(i); continue; }
      if (rain > 0.02 && this.rnd() < dt * rain * 370 * 3.1416 * R * R * (is[i] === FREE ? 1 : 0)) { this.pop(i, 0, 1, 0, 'rain'); continue; } if (snow > 0.02 && this.rnd() < dt * snow * 45 * 3.1416 * R * R) { this.pop(i, 0, 1, 0, 'snow'); continue; }
      if (y[i] - R < floor[i] + soft[i] * 0.06) { if (soft[i] < 0.5 && env.wetness > 0.35 && rain < 0.05 && this.rnd() < 0.75 || this.ice[i] > 0.8) this.sit(i, u); else this.pop(i, 0, -1, 0, 'ground'); continue; }
      if ((near[i] -= dt) <= 0) { // by turns, for these questions cost more than all the rest
        const w = world.groundHeight(x[i], z[i]); near[i] = high < 1 ? 0.12 : 0.3; if (w > floor[i] || high > 3) floor[i] = w; soft[i] = SOFT.has(world.surfaceAt(x[i], z[i])) ? 1 : 0; if (crowns && y[i] - w > 0.6) { O.set(x[i], y[i], z[i]); if (crowns.out(O, 0.02, N) > 0.22 && this.rnd() < near[i] * 2.4 * (0.12 + Math.sqrt(ux[i] * ux[i] + uy[i] * uy[i] + uz[i] * uz[i]))) { this.pop(i, -ux[i], -uy[i], -uz[i] + 0.01, 'leaf'); continue; } }
      }
    }
    // Two of them ask the world by rays in every picture: is there a wall ahead, and on what will it come down?
    for (let k = 0; k < this.n && rays > 0; k++) {
      const i = this.turnOf = (this.turnOf + 1) % this.n; if (is[i] !== FREE) continue; rays--; const v = Math.sqrt(ux[i] * ux[i] + uz[i] * uz[i]); O.set(x[i], y[i], z[i]); if (rays) { if (v < 0.03) continue; D.set(ux[i] / v, 0, uz[i] / v); const h = world.raycast(O, D, 0.6 + 1.8 * v); if (h) { px[i] = h.normal.x; py[i] = h.normal.y; pz[i] = h.normal.z; pd[i] = h.point.x * px[i] + h.point.y * py[i] + h.point.z * pz[i]; } else if (pd[i] > -1e5 && px[i] * x[i] + py[i] * y[i] + pz[i] * z[i] - pd[i] > 1) pd[i] = -1e6; }
      else { const h = world.raycast(O, DOWN, Math.min(3, Math.max(0.05, y[i] - world.groundHeight(x[i], z[i])))); if (h) { floor[i] = h.point.y; soft[i] = 0; } else floor[i] = world.groundHeight(x[i], z[i]); }
    }
    this.meet(dt); this.fall(dt, env);
  }
  /** On something wet it does not break at once but stands there as a dome. */
  private sit(i: number, u: number): void { this.is[i] = SITS; if (this.mate[i] >= 0) { const m = this.mate[i]; this.mate[m] = this.mate[i] = -1; this.hole[m] = 2; } const iced = this.ice[i] > 0.8; this.y[i] = this.floor[i] + (iced ? this.r[i] * 0.9 : 0.002); if (!iced) { this.r[i] *= 1.26; this.hx[i] = 0; this.hy[i] = -1; this.hz[i] = 0; this.hole[i] = 0; } this.ax[i] = 0; this.ay[i] = 1; this.az[i] = 0; this.q[i] = 0.12; this.e3[i] = 0; this.life[i] = this.age[i] + (iced ? 9 : 2.5 + 5 * this.rnd()) * (1.2 - u); this.ux[i] = this.uy[i] = this.uz[i] = 0; }

  /** Two that touch: most of them spring back, some stay together with a wall between them, some break. Of all the pairs one half is asked in this picture, the other half in the next. */
  private meet(dt: number): void {
    const { x, y, z, wx, wy, wz, r, is, mate, free, hx, hy, hz, hole, q, ax, ay, az } = this;
    for (let i = 1 + this.odd; i < this.n; i += 2) { if (is[i] !== FREE) continue; const X = x[i], Y = y[i], Z = z[i], R = r[i]; for (let j = 0; j < i; j++) {
      const dy = y[j] - Y; if (dy > 0.2 || dy < -0.2) continue; const dx = x[j] - X, dz = z[j] - Z, s = R + r[j], d2 = dx * dx + dy * dy + dz * dz; if (d2 > s * s || is[j] !== FREE || mate[i] === j) continue; const d = Math.sqrt(d2) || 1e-4, nx = dx / d, ny = dy / d, nz = dz / d;
      if (free[i] > 0 || free[j] > 0) { const k = (s - d) * 0.5 * Math.min(1, dt * 28); x[i] -= nx * k; y[i] -= ny * k; z[i] -= nz * k; x[j] += nx * k; y[j] += ny * k; z[j] += nz * k; continue; }
      const a = this.rnd(), into = (wx[i] + this.ux[i] - wx[j] - this.ux[j]) * nx + (wy[i] + this.uy[i] - wy[j] - this.uy[j]) * ny + (wz[i] + this.uz[i] - wz[j] - this.uz[j]) * nz;
      if (a < 0.13) { this.pop(r[i] < r[j] ? i : j, r[i] < r[j] ? nx : -nx, r[i] < r[j] ? ny : -ny, r[i] < r[j] ? nz : -nz, 'bubble'); break; }
      if (a < 0.45 && mate[i] < 0 && mate[j] < 0 && this.ice[i] + this.ice[j] < 0.1) { mate[i] = j; mate[j] = i; q[i] = q[j] = 0; free[i] = free[j] = 0; continue; }
      const A = r[i] * r[i] * r[i], B = r[j] * r[j] * r[j], M = A + B, push = 0.06 + 1.7 * Math.max(0, into), ki = (push * B) / M, kj = (push * A) / M; wx[i] -= nx * ki; wy[i] -= ny * ki; wz[i] -= nz * ki; wx[j] += nx * kj; wy[j] += ny * kj; wz[j] += nz * kj; free[i] = free[j] = 0.45; ax[i] = ax[j] = nx; ay[i] = ay[j] = ny; az[i] = az[j] = nz; q[i] -= 0.1; q[j] -= 0.1;
    } }
    for (let i = 0; i < this.n; i++) { const j = mate[i]; if (j < i || j < 0) continue; const a = r[i], b = r[j], want = Math.sqrt(a * a + b * b - a * b); let dx = x[j] - x[i], dy = y[j] - y[i], dz = z[j] - z[i]; const d = Math.sqrt(dx * dx + dy * dy + dz * dz) || 1e-4; dx /= d; dy /= d; dz /= d; const A = a * a * a, B = b * b * b, M = A + B, k = (d - want) * (1 - Math.exp(-16 * dt)), now = d - k; x[i] += (dx * k * B) / M; y[i] += (dy * k * B) / M; z[i] += (dz * k * B) / M; x[j] -= (dx * k * A) / M; y[j] -= (dy * k * A) / M; z[j] -= (dz * k * A) / M;
      const e = 1 - Math.exp(-7 * dt); let m = (wx[i] * A + wx[j] * B) / M; wx[i] += (m - wx[i]) * e; wx[j] += (m - wx[j]) * e; m = (wy[i] * A + wy[j] * B) / M; wy[i] += (m - wy[i]) * e; wy[j] += (m - wy[j]) * e; m = (wz[i] * A + wz[j] * B) / M; wz[i] += (m - wz[i]) * e; wz[j] += (m - wz[j]) * e; hx[i] = dx; hy[i] = dy; hz[i] = dz; hx[j] = -dx; hy[j] = -dy; hz[j] = -dz; hole[i] = clamp((now * now + a * a - b * b) / (2 * now * a), -0.95, 1); hole[j] = clamp((now * now + b * b - a * a) / (2 * now * b), -0.95, 1); q[i] = q[j] = 0; }
  }
  private fall(dt: number, env: EnvironmentState): void { const d = this.d; for (let i = this.dn - 1; i >= 0; i--) { const o = i * 8, R = d[o + 6], tau = (0.03 * R * R) / 2.5e-9 / (1 + 5500 * R), k = 1 / (1 + dt / tau); d[o + 7] += dt; d[o + 3] = env.wind.x * 0.25 + (d[o + 3] - env.wind.x * 0.25) * k; d[o + 4] = (d[o + 4] - 9.81 * dt) * k; d[o + 5] = env.wind.z * 0.25 + (d[o + 5] - env.wind.z * 0.25) * k; d[o] += d[o + 3] * dt; d[o + 1] += d[o + 4] * dt; d[o + 2] += d[o + 5] * dt; if (d[o + 1] < this.dg[i] || d[o + 7] > 1.6) { const l = --this.dn * 8; if (l !== o) { d.copyWithin(o, l, l + 8); this.dg[i] = this.dg[this.dn]; } } } }

  /** Of those that are in the air: the one most worth looking after, large and not far. */
  finest(from: THREE.Vector3): number { let best = 0, n = -1; for (let i = 0; i < this.n; i++) { if (this.is[i] !== FREE) continue; const X = this.x[i] - from.x, Y = this.y[i] - from.y, Z = this.z[i] - from.z, d = Math.sqrt(X * X + Y * Y + Z * Z), v = this.r[i] / (0.6 + 0.25 * d) / (1 + 0.1 * this.age[i]); if (v > best) { best = v; n = i; } } return n; }
  /** The nearest one to a place within `max`: its number, or -1. */
  nearest(px: number, py: number, pz: number, max: number, least = 0): number { let best = max * max, n = -1; for (let i = 0; i < this.n; i++) { if (this.is[i] !== FREE || this.r[i] < least) continue; const X = this.x[i] - px, Y = this.y[i] - py, Z = this.z[i] - pz, d = X * X + Y * Y + Z * Z; if (d < best) { best = d; n = i; } } return n; }
  /** The one that somebody whose head is here and who stands that way (degrees) would look at: within `max`, and not behind him by more than `side` radians. */
  fairest(from: THREE.Vector3, max: number, heading: number, side: number): number { const h = (heading * Math.PI) / 180, fx = Math.sin(h), fz = -Math.cos(h), c = Math.cos(side); let best = 0, n = -1; for (let i = 0; i < this.n; i++) { if (this.is[i] !== FREE) continue; const X = this.x[i] - from.x, Y = this.y[i] - from.y, Z = this.z[i] - from.z, d = Math.sqrt(X * X + Y * Y + Z * Z), f = Math.sqrt(X * X + Z * Z) || 1; if (d > max || d < 0.25 || X * fx + Z * fz < c * f) continue; const v = (0.012 + this.r[i]) / (0.5 + d); if (v > best) { best = v; n = i; } } return n; }
  /** How it goes now, m/s. */ goes(i: number, out: THREE.Vector3): THREE.Vector3 { return out.set(this.ux[i] + this.wx[i], this.uy[i] + this.wy[i], this.uz[i] + this.wz[i]); }
  where(i: number, out: THREE.Vector3): THREE.Vector3 { return out.set(this.x[i], this.y[i], this.z[i]); } size(i: number): number { return this.r[i]; } /** Something that stays the same as long as the bubble does. */ name(i: number): number { return this.seed[i]; } find(name: number): number { for (let i = 0; i < this.n; i++) if (this.seed[i] === name && this.is[i] === FREE) return i; return -1; }

  /** For the picture: from the farthest to the nearest. */
  write(look: Look, dt: number): void {
    const { x, y, z, r, mate, order, far, hx, hy, hz, hole } = this, e = look.at, n = this.n, H = this.held; let m = n + this.dn; const hung = H.on ? m++ : -1; let walls = 0; for (let i = 0; i < n && walls < WALLS; i++) if (mate[i] > i) { WALL[walls++] = i; m++; } const first = n + this.dn + (H.on ? 1 : 0); if (m !== this.sorted) { for (let i = 0; i < m; i++) order[i] = i; this.sorted = m; }
    for (let i = 0; i < m; i++) { let X, Y, Z; if (i < n) { X = x[i]; Y = y[i]; Z = z[i]; } else if (i === hung) { const l = Math.min(0, H.open) * H.r; X = H.x + H.dx * l; Y = H.y + H.dy * l; Z = H.z + H.dz * l; } else if (i >= first) { const a = WALL[i - first], b = mate[a]; X = (x[a] + x[b]) / 2; Y = (y[a] + y[b]) / 2; Z = (z[a] + z[b]) / 2; } else { const o = (i - n) * 8; X = this.d[o]; Y = this.d[o + 1]; Z = this.d[o + 2]; } X -= e.x; Y -= e.y; Z -= e.z; far[i] = X * X + Y * Y + Z * Z; }
    for (let gap = m > 40 ? 40 : m > 13 ? 13 : 4; gap > 0; gap = gap === 40 ? 13 : gap === 13 ? 4 : gap === 4 ? 1 : 0) for (let i = gap; i < m; i++) { const o = order[i], f = far[o]; let j = i; while (j >= gap && far[order[j - gap]] < f) { order[j] = order[j - gap]; j -= gap; } order[j] = o; }
    const D = look.data, most = D.length / STRIDE, skip = Math.max(0, m - most); let o = 0;
    for (let s = skip; s < m; s++, o += STRIDE) { const i = order[s];
      if (i < n) { const R = r[i], w = (0.47 / (R * Math.sqrt(R))) * dt, w4 = (w * w) / 1.69, show = 1 / (1 + w4 * w4), u = this.age[i] / this.life[i]; D[o] = x[i]; D[o + 1] = y[i]; D[o + 2] = z[i]; D[o + 3] = R; D[o + 4] = this.ax[i]; D[o + 5] = this.ay[i]; D[o + 6] = this.az[i]; D[o + 7] = this.is[i] === SITS ? 0 : clamp(this.q[i], -0.5, 0.6) * show; D[o + 8] = this.film[i] * (1 - 0.62 * u); D[o + 9] = this.thin[i] + 2.2 * clamp((u - 0.86) / 0.14, 0, 1); D[o + 10] = this.stir[i]; D[o + 11] = this.seed[i]; D[o + 12] = hx[i]; D[o + 13] = hy[i]; D[o + 14] = hz[i]; D[o + 15] = hole[i]; D[o + 16] = clamp(this.e3[i], -0.3, 0.3) * show; D[o + 17] = this.turn[i]; D[o + 18] = this.ice[i]; D[o + 19] = 0; }
      else if (i === hung) { D[o] = H.x; D[o + 1] = H.y; D[o + 2] = H.z; D[o + 3] = H.r; D[o + 4] = -H.dx; D[o + 5] = -H.dy; D[o + 6] = -H.dz; D[o + 7] = H.e2; D[o + 8] = H.film; D[o + 9] = H.thin; D[o + 10] = H.stir; D[o + 11] = H.seed; D[o + 12] = H.dx; D[o + 13] = H.dy; D[o + 14] = H.dz; D[o + 15] = H.open; D[o + 16] = H.e3; D[o + 17] = H.turn; D[o + 18] = 0; D[o + 19] = 0; }
      else if (i >= first) { // the wall between two: a piece of a ball that bulges into the larger one
        const p = WALL[i - first], j = mate[p], a = r[p] < r[j] ? p : j, b = a === p ? j : p, R = Math.min((r[a] * r[b]) / Math.max(1e-6, r[b] - r[a]), 25 * r[a]), c = hole[a], rho = r[a] * Math.sqrt(Math.max(0, 1 - c * c)), back = Math.sqrt(Math.max(0, R * R - rho * rho)), nx = hx[a], ny = hy[a], nz = hz[a], l = r[a] * c - back; D[o] = x[a] + nx * l; D[o + 1] = y[a] + ny * l; D[o + 2] = z[a] + nz * l; D[o + 3] = R; D[o + 4] = nx; D[o + 5] = ny; D[o + 6] = nz; D[o + 7] = 0; D[o + 8] = 0.6 * this.film[a]; D[o + 9] = 0.12; D[o + 10] = this.stir[a]; D[o + 11] = this.seed[a] + 3; D[o + 12] = -nx; D[o + 13] = -ny; D[o + 14] = -nz; D[o + 15] = -back / R; D[o + 16] = D[o + 17] = D[o + 18] = D[o + 19] = 0; }
      else { const k = (i - n) * 8, d = this.d; D[o] = d[k]; D[o + 1] = d[k + 1]; D[o + 2] = d[k + 2]; D[o + 3] = d[k + 6] * (1 - clamp((d[k + 7] - 1.1) / 0.5, 0, 1)); D[o + 4] = 0; D[o + 5] = 1; D[o + 6] = 0; D[o + 7] = 0; D[o + 12] = 0; D[o + 13] = 1; D[o + 14] = 0; D[o + 15] = 2; D[o + 16] = 0; D[o + 19] = 1; }
    }
    look.count = m - skip;
  }
}
const WALL = new Int16Array(WALLS), SOFT = new Set(['grass', 'mulch', 'dirt', 'turf']);
