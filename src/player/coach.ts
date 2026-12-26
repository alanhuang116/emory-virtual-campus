import type { WorldQuery } from '../core/types.ts';
import { clamp, TICK, wrap } from './motor.ts';

/** The campus shuttle in metres: between the axles, from the front axle to the front bumper, from the rear axle to the rear one, half its width, half its track. */
export const BUS = { base: 5.6, front: 2.15, rear: 2.95, half: 1.295, track: 1.1305 };
/** Half the length of the vehicle, and from the rear axle to its middle. */
export const HALF = (BUS.base + BUS.front + BUS.rear) / 2, MID = HALF - BUS.rear;
/** Sideways m/s² the driver allows himself in a bend, braking he plans with, the fastest he ever drives. */
const SIDE = 1.35, SOFT = 1.0, TOP = 11.6;
/** How quickly he presses the pedal, m/s³. The last piece before a stop is rolled out: so many seconds, so many metres. */
const JERK = 1.1, ROLL = 0.85, REST = SOFT * ROLL * ROLL;
/** The speed that belongs to so many metres left. */
const rollout = (d: number): number => (d < REST ? Math.max(0, d) / ROLL : Math.sqrt(2 * SOFT * (d - REST / 2)));

/** Where the way crosses a stop line. */
export interface Rule { /** Metres along the way. */ s: number; /** 1 stop sign, 2 traffic light, 3 no sign, but the bus reaches into other lanes there. */ kind: number; group: number; /** Others may cross it. */ meets: boolean; /** Metres across the junction. */ len: number }
/** The vehicle at one place of its way. */
export interface Stance {
  /** On the ground under the rear axle, and under the front one. */ x: number; z: number; fx: number; fz: number;
  /** Radians, 0 north, positive right: the body, and the way under the front wheels. */ yaw: number; course: number; /** How it bends there, 1/m, positive right. */ bend: number;
  /** Height of the ground under the wheels: front left, front right, rear left, rear right. */ h: Float64Array;
}
export const stance = (): Stance => ({ x: 0, z: 0, fx: 0, fz: 0, yaw: 0, course: 0, bend: 0, h: new Float64Array(4) });

/**
 * One line of the shuttle: a closed curve that the middle of the front axle follows, a point every metre. The rear axle is dragged behind as on any vehicle, the wheels
 * stand on the real ground. All of it depends on the station alone, so the bus passes the same places at every frame rate. Between the points everything is a
 * uniform cubic B-spline: no kink in the way, the slope or their rate of change.
 */
export class Route {
  readonly n: number; readonly step: number; /** Metres per second at each point: limits, bends, and braking for them. */ readonly v: Float32Array; private bend: Float32Array; private rear: Float32Array; private y: Float32Array; private raw: Float32Array; private base: Float32Array;
  constructor(readonly id: string, readonly len: number, private p: Float32Array, limits: readonly [number, number][], readonly rules: readonly Rule[], readonly cross: readonly number[], private world: WorldQuery) {
    const n = this.n = p.length / 2, step = this.step = len / n, v = this.v = new Float32Array(n), k = this.bend = new Float32Array(n), r = this.rear = new Float32Array(n * 2), g = this.base = new Float32Array(n); this.y = new Float32Array(n * 4).fill(NaN); this.raw = new Float32Array(n * 4).fill(NaN);
    let j = 0; for (let i = 0; i < n; i++) {
      while (j + 1 < limits.length && limits[j + 1][0] <= i * step) j++; const a = ((i + n - 2) % n) * 2, b = i * 2, c = ((i + 2) % n) * 2, d0 = Math.atan2(p[b] - p[a], p[a + 1] - p[b + 1]), d1 = Math.atan2(p[c] - p[b], p[b + 1] - p[c + 1]); k[i] = wrap(d1 - d0) / (2 * step); v[i] = Math.min(limits[j]?.[1] ?? TOP, TOP, Math.sqrt(SIDE / Math.max(1e-4, Math.abs(k[i]))));
    }
    for (let i = 2 * n; i-- > 0; ) v[i % n] = Math.min(v[i % n], Math.sqrt(v[(i + 1) % n] ** 2 + 2 * SOFT * step)); for (let i = 0; i < 2 * n; i++) v[(i + 1) % n] = Math.min(v[(i + 1) % n], Math.sqrt(v[i % n] ** 2 + 2.4 * step));
    // the rear axle is pulled toward the front one; two rounds, so that it does not matter where it began
    let x = p[0] - (p[2] - p[0]) * 5, z = p[1] - (p[3] - p[1]) * 5; for (let i = 0; i < 2 * n; i++) { const a = (i % n) * 2, b = ((i + 1) % n) * 2; for (let q = 1; q <= 4; q++) { const fx = p[a] + ((p[b] - p[a]) * q) / 4, fz = p[a + 1] + ((p[b + 1] - p[a + 1]) * q) / 4, d = BUS.base / Math.hypot(fx - x, fz - z); x = fx - (fx - x) * d; z = fz - (fz - z) * d; } r[b] = x; r[b + 1] = z; }
    // about where the road is: the ground, but never steeper than a road, so that it goes over a railway and not down to it
    for (let i = 0; i < n; i++) g[i] = world.groundHeight(p[i * 2], p[i * 2 + 1]); for (let i = 1; i < 2 * n; i++) g[i % n] = Math.max(g[i % n], g[(i - 1) % n] - 0.11 * step); for (let i = 2 * n; i-- > 0; ) g[i % n] = Math.max(g[i % n], g[(i + 1) % n] - 0.11 * step);
  }
  mod(s: number): number { return ((s % this.len) + this.len) % this.len; }
  /** The whole round: x and z of a point every `step` metres, the first one once more at the end. */
  get round(): Float32Array { const l = new Float32Array(this.p.length + 2); l.set(this.p); l[this.p.length] = this.p[0]; l[this.p.length + 1] = this.p[1]; return l; }
  /** Metres from station a on to station b, −len/2 … len/2. */
  ahead(a: number, b: number): number { const d = this.mod(b - a); return d > this.len / 2 ? d - this.len : d; }
  /** What the road allows at a station. */
  speed(s: number): number { const u = this.mod(s) / this.step, i = Math.floor(u), t = u - i, v = this.v, n = this.n; return v[i % n] + (v[(i + 1) % n] - v[i % n]) * t; }
  /** The way itself: a place and a unit direction. */
  at(s: number, o: { x: number; z: number; tx: number; tz: number }): void {
    const u = this.mod(s) / this.step, i = Math.floor(u), n = this.n, p = this.p, a = ((i + n - 1) % n) * 2, b = (i % n) * 2, c = ((i + 1) % n) * 2, d = ((i + 2) % n) * 2; weights(u - i); o.x = p[a] * W[0] + p[b] * W[1] + p[c] * W[2] + p[d] * W[3]; o.z = p[a + 1] * W[0] + p[b + 1] * W[1] + p[c + 1] * W[2] + p[d + 1] * W[3];
    const tx = p[a] * W[4] + p[b] * W[5] + p[c] * W[6] + p[d] * W[7], tz = p[a + 1] * W[4] + p[b + 1] * W[5] + p[c + 1] * W[6] + p[d + 1] * W[7], l = Math.hypot(tx, tz) || 1; o.tx = tx / l; o.tz = tz / l;
  }
  /** The box of the vehicle with its front axle at station s: its middle and where it points. In a bend it covers much more than the way itself. */
  body(s: number, o: { x: number; z: number; tx: number; tz: number }): void {
    const u = this.mod(s) / this.step, i = Math.floor(u), n = this.n, p = this.p, r = this.rear; weights(u - i); let fx = 0, fz = 0, x = 0, z = 0; for (let k = 0; k < 4; k++) { const j = ((i + n - 1 + k) % n) * 2; fx += p[j] * W[k]; fz += p[j + 1] * W[k]; x += r[j] * W[k]; z += r[j + 1] * W[k]; } const l = Math.hypot(fx - x, fz - z) || 1; o.tx = (fx - x) / l; o.tz = (fz - z) / l; o.x = x + o.tx * MID; o.z = z + o.tz * MID;
  }
  /** Station of the place on the way nearest to a point, looked for between two stations, and how far to the right of it the point lies. */
  locate(x: number, z: number, from: number, to: number, o: { s: number; l: number }): void {
    let best = 1e9, s = from; const p = this.p, n = this.n; for (let q = from; q <= to; q += 4) { const i = (Math.round(this.mod(q) / this.step) % n) * 2, d = (p[i] - x) ** 2 + (p[i + 1] - z) ** 2; if (d < best) { best = d; s = q; } }
    for (let k = 0; k < 3; k++) { this.at(s, A); s += clamp((x - A.x) * A.tx + (z - A.z) * A.tz, -4, 4); } this.at(s, A); o.s = s; o.l = (z - A.z) * A.tx - (x - A.x) * A.tz;
  }
  /** Heights under the wheels are worked out when the bus comes near. A big wheel does not follow a hole or a step: it goes over them as over a ramp. */
  private ground(i: number): void {
    const { y, raw, n } = this; if (y[i * 4] === y[i * 4]) return; for (let k = -4; k <= 4; k++) this.touch((i + k + n) % n);
    for (let q = 0; q < 4; q++) { let sum = 0; for (let j = -1; j <= 1; j++) { let top = -1e9; for (let k = -3; k <= 3; k++) top = Math.max(top, raw[((i + j + k + n) % n) * 4 + q] - 0.1 * Math.abs(k)); sum += top * (j ? 1 : 2); } y[i * 4 + q] = sum / 4; }
  }
  /** Four rays for every metre of the way, once. */
  private touch(i: number): void {
    const { p, rear: r, raw: y, world: w } = this, a = i * 2, b = i * 4; if (y[b] === y[b]) return; let dx = p[a] - r[a], dz = p[a + 1] - r[a + 1]; const l = BUS.track / Math.hypot(dx, dz), top = this.base[i] + 2.2; dx *= l; dz *= l; const back = this.base[(i + this.n - Math.round(BUS.base / this.step)) % this.n] + 2.2;
    y[b] = w.floorHeight(p[a] + dz, p[a + 1] - dx, top); y[b + 1] = w.floorHeight(p[a] - dz, p[a + 1] + dx, top); y[b + 2] = w.floorHeight(r[a] + dz, r[a + 1] - dx, back); y[b + 3] = w.floorHeight(r[a] - dz, r[a + 1] + dx, back);
  }
  /** Looks up what is missing up to so many metres ahead, a few metres at a time; true when all is there. */
  fill(s: number, ahead: number, most = 2): boolean { const i = Math.floor(this.mod(s) / this.step), m = Math.ceil(ahead / this.step); for (let k = -1; k <= m; k++) { const j = (i + k + this.n) % this.n; if (this.y[j * 4] !== this.y[j * 4]) { if (most-- <= 0) return false; this.ground(j); } } return true; }
  /** The whole vehicle with its front axle at station s. */
  place(s: number, o: Stance): void {
    const u = this.mod(s) / this.step, i = Math.floor(u), n = this.n, { p, rear: r, y, bend: k } = this, a = (i + n - 1) % n, b = i % n, c = (i + 1) % n, d = (i + 2) % n; this.ground(a); this.ground(b); this.ground(c); this.ground(d); weights(u - i); const [w0, w1, w2, w3] = W;
    o.fx = p[a * 2] * w0 + p[b * 2] * w1 + p[c * 2] * w2 + p[d * 2] * w3; o.fz = p[a * 2 + 1] * w0 + p[b * 2 + 1] * w1 + p[c * 2 + 1] * w2 + p[d * 2 + 1] * w3; o.x = r[a * 2] * w0 + r[b * 2] * w1 + r[c * 2] * w2 + r[d * 2] * w3; o.z = r[a * 2 + 1] * w0 + r[b * 2 + 1] * w1 + r[c * 2 + 1] * w2 + r[d * 2 + 1] * w3;
    o.course = Math.atan2(p[a * 2] * W[4] + p[b * 2] * W[5] + p[c * 2] * W[6] + p[d * 2] * W[7], -(p[a * 2 + 1] * W[4] + p[b * 2 + 1] * W[5] + p[c * 2 + 1] * W[6] + p[d * 2 + 1] * W[7])); o.yaw = Math.atan2(o.fx - o.x, o.z - o.fz); o.bend = k[a] * w0 + k[b] * w1 + k[c] * w2 + k[d] * w3;
    for (let q = 0; q < 4; q++) o.h[q] = y[a * 4 + q] * w0 + y[b * 4 + q] * w1 + y[c * 4 + q] * w2 + y[d * 4 + q] * w3;
  }
}
/** A stop that is served: where the front axle stands then, and where its sign is. */
export interface Halt { s: number; name: { en: string; zh: string }; x: number; z: number; route: Route }
/** public/assets/play/shuttle.bin, made by tools/play/shuttle_path.py: the length of a JSON header, the header, then the points of every line. */
export function readRoutes(b: ArrayBuffer, world: WorldQuery): { routes: Route[]; halts: Halt[] } {
  interface Line { id: string; n: number; len: number; limit: [number, number][]; stops: { s: number; name: [string, string]; sign: [number, number] }[]; rules: [number, number, number, number, number][]; cross: number[] }
  const n = new DataView(b).getUint32(0, true), h = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, n))) as { lines: Line[] }, routes: Route[] = [], halts: Halt[] = []; let o = 4 + n;
  for (const l of h.lines) { const r = new Route(l.id, l.len, new Float32Array(b, o, l.n * 2), l.limit, l.rules.map(([s, kind, group, meets, len]) => ({ s, kind, group, meets: !!meets, len })), l.cross, world); o += l.n * 8; routes.push(r); for (const q of l.stops) halts.push({ s: q.s, name: { en: q.name[0], zh: q.name[1] }, x: q.sign[0], z: q.sign[1], route: r }); } return { routes, halts };
}
/** Uniform cubic B-spline: four weights of the place, four of the direction. */
const W = [0, 0, 0, 0, 0, 0, 0, 0], A = { x: 0, z: 0, tx: 0, tz: 0 };
function weights(t: number): void { const q = 1 - t, t2 = t * t; W[0] = (q * q * q) / 6; W[1] = (3 * t2 * t - 6 * t2 + 4) / 6; W[2] = (-3 * t2 * t + 3 * t2 + 3 * t + 1) / 6; W[3] = (t2 * t) / 6; W[4] = -q * q / 2; W[5] = (3 * t2 - 4 * t) / 2; W[6] = (-3 * t2 + 2 * t + 1) / 2; W[7] = t2 / 2; }

/** A weight on a damped spring that is moved at its foot: `x` where it is, `v` how fast. */
class Spring {
  x = 0; v = 0; was = 0; private foot = 0; constructor(private om: number, private zeta: number) {}
  set(x: number): void { this.x = this.was = this.foot = x; this.v = 0; }
  /** `push`: where it would rest beside its foot. */
  step(foot: number, push: number, dt: number): void { const f = (foot - this.foot) / dt; this.foot = foot; this.was = this.x; this.v += (this.om * this.om * (foot + push - this.x) + 2 * this.zeta * this.om * (f - this.v)) * dt; this.x += this.v * dt; }
}
const TAU = Math.PI * 2;
/** Waves of an asphalt road: metres long, millimetres high. The left and the right track differ. */
const ROUGH = [[15.7, 3.4], [9.3, 2.6], [5.9, 2.1], [3.7, 1.7], [2.3, 1.3], [1.35, 0.9]].map(([l, h], i) => ({ k: TAU / l, h: h / 1000, a: i * 2.4, b: i * 4.1 + 1.3 }));

/** What the cabin does over the wheels, and the whole vehicle in the picture. */
export interface Frame extends Stance { /** Rear axle, height of the ground. */ y: number; /** Radians: nose up, and leaning to the right, of the road under it. */ pitch: number; roll: number; /** One pair of wheels across the corners stands so much higher. */ twist: number; /** Metres and radians the cabin moves on its springs, beside the road. */ heave: number; nod: number; sway: number; /** Radians the front wheels point beside the body, positive right. */ steer: number; /** Metres driven. */ gone: number }
export const frame = (): Frame => ({ ...stance(), y: 0, pitch: 0, roll: 0, twist: 0, heave: 0, nod: 0, sway: 0, steer: 0, gone: 0 });

/** The shuttle on the road: how fast it goes, and how its cabin moves on the springs. Everything goes in ticks, the picture is drawn between the last two. */
export class Coach {
  /** Station of the front axle; goes on beyond the end of the line. */ s = 0; v = 0; /** m/s². */ a = 0; /** 0 closed … 1 open. */ door = 0;
  /** The front axle must not pass this station, nor the vehicle drive faster than this. */ wall = Infinity; slow = Infinity; private held = false; /** The brakes are on. */ get braking(): boolean { return this.a < -0.3 || (this.v < 0.05 && this.held); }
  private s0 = 0; private gone = 0; private gone0 = 0; private q = stance(); private heave = new Spring(TAU * 1.25, 0.3); private nod = new Spring(TAU * 1.3, 0.34); private sway = new Spring(TAU * 0.85, 0.3); private foot = [0, 0, 0];
  constructor(readonly route: Route) {}
  put(s: number, v = 0): void { this.s = this.s0 = s; this.v = v; this.a = 0; this.gone = this.gone0 = 0; this.wall = this.slow = Infinity; const f = this.foot; this.feet(f); this.heave.set(f[0]); this.nod.set(f[1]); this.sway.set(f[2]); }
  get bumper(): number { return this.s + BUS.front; } /** Height of the road under its front. */ get level(): number { return (this.q.h[0] + this.q.h[1]) / 2; }
  /** Metres it needs to stand, braking as a driver with standing passengers does. */
  get stopping(): number { return (this.v * this.v) / (2 * SOFT) + 0.9 * this.v + 0.4; }

  /** One tick. `free` false: he stays where he is. */
  step(free: boolean): void {
    const { route, v } = this, dt = TICK; let want: number, jerk = JERK;
    if (!free) { want = v > 0 ? -1.2 : 0; this.held = true; }
    else {
      const road = Math.min(route.speed(this.s + 0.9 * v), route.speed(this.s), this.slow), up = Math.min(0.95, 6.8 / (v + 3)); want = clamp((road - v) / 0.8, -1.35, up); const left = this.wall - this.s;
      if (left < 150) { // how fast it may be there to roll out softly, seen from where it will be when the brakes have taken hold
        const ff = left < REST ? -Math.max(0, left) / (ROLL * ROLL) : -SOFT, t = Math.max(0, (this.a - ff) / JERK), x = (v + (this.a / 2 - (JERK * t) / 6) * t) * t, need = (v * v) / (2 * Math.max(0.15, left)); let k = ff + 2.2 * (rollout(left - x) - v - (this.a - (JERK * t) / 2) * t);
        if (need > 1.7) { k = -Math.min(6.5, need * 1.2); jerk = 9; } if (k < want) want = k; if (left < 0.02 || (v === 0 && left < 0.7)) want = Math.min(want, v > 0 ? -0.6 : 0); // no creeping after it once stands
      }
      if (want < -1.7) jerk = 9; this.held = v < 0.05 && want <= 0.05;
    }
    this.a += clamp(want - this.a, -jerk * dt, (this.a < 0 ? 2.2 : jerk) * dt); let n = v + this.a * dt; if (n <= 0.02 && want <= 0.02) { n = 0; this.a = 0; } if (n < 0) n = 0; this.s0 = this.s; this.gone0 = this.gone; const m = ((v + n) / 2) * dt; this.v = n; this.s += m; this.gone += m; this.springs();
  }
  /** Height, slope and tilt of the road under the vehicle with what a road has of waves. */
  private feet(o: number[]): void {
    const { route, q, gone } = this; route.place(this.s, q); const h = q.h; let fl = h[0], fr = h[1], rl = h[2], rr = h[3]; for (const w of ROUGH) { const f = gone * w.k, b = f - BUS.base * w.k; fl += w.h * Math.sin(f + w.a); fr += w.h * Math.sin(f + w.b); rl += w.h * Math.sin(b + w.a); rr += w.h * Math.sin(b + w.b); }
    o[0] = (fl + fr + rl + rr) / 4; o[1] = (fl + fr - rl - rr) / (2 * BUS.base); o[2] = (fl - fr + rl - rr) / (4 * BUS.track);
  }
  private springs(): void {
    const f = this.foot; this.feet(f); const open = this.door, side = this.v * this.v * this.q.bend; this.heave.step(f[0], -0.03 * open, TICK); this.nod.step(f[1], 0.0062 * this.a, TICK); this.sway.step(f[2], -0.0125 * side + 0.018 * open, TICK); // out of the bend; open doors let it kneel to the kerb
  }
  /** The vehicle as it is drawn, k of the way from the last tick to this one. */
  show(k: number, o: Frame): void {
    const s = this.s0 + (this.s - this.s0) * k, { route } = this; route.place(s, o); const h = o.h, hf = (h[0] + h[1]) / 2, hr = (h[2] + h[3]) / 2; o.y = hr; o.pitch = Math.asin(clamp((hf - hr) / BUS.base, -0.4, 0.4)); o.roll = (h[0] - h[1] + h[2] - h[3]) / (4 * BUS.track); o.twist = (h[0] - h[1] - h[2] + h[3]) / 4; o.steer = wrap(o.course - o.yaw); o.gone = this.gone0 + (this.gone - this.gone0) * k;
    const mix = (a: number, b: number): number => a + (b - a) * k; // what the cabin does beside the road without its waves: they are felt, not seen on the wheels
    o.heave = mix(this.heave.was, this.heave.x) - (hf + hr) / 2; o.nod = mix(this.nod.was, this.nod.x) - (hf - hr) / BUS.base; o.sway = mix(this.sway.was, this.sway.x) - o.roll;
  }
}
