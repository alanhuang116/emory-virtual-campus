import * as THREE from 'three';
import type { GameContext, QualityTier } from '../../core/types.ts';
import { G } from '../../render/globals.ts';
import { Crossings, type Visitor, type Walker, type Ways } from './crossings.ts';
import type { PropField } from './field.ts';
import type { PropLibrary } from './library.ts';
import { INST, roadBits } from './material.ts';
import type { Places } from './places.ts';

/** One directed lane (kind 0) or a path across a junction (kind 1). Points are x, y, z; `s` the metres along it. */
export interface Lane {
  p: Float32Array; s: Float32Array; /** Speed allowed at each point, bends and what comes after them included. */ v: Float32Array; len: number; kind: number; junction: number; /** Signal group or -1. */ group: number; /** At the end: 0 free, 1 stop sign, 2 traffic light. */ rule: number;
  entry: boolean; exit: boolean; rank: number; lane: number; next: Int16Array; weight: Float32Array; /** Stations of marked crossings. */ cross: Float32Array; /** Paths this one meets. */ hit: Int16Array; /** Stations of shuttle stops. */ stops: Float32Array; /** On a junction: metres along which it runs beside other paths from the same lane. */ fork: number; /** On a junction: the indicator that belongs to this way, a bit of INST or 0. */ sign: number;
}
/** Something on the street that is not part of the traffic: cars wait behind it. */
export interface Obstacle { x: number; z: number; r: number }
/** Everybody on foot, as the traffic needs to know them; the game gives it when the crowd is there. */
export interface OnFoot {
  ways: Ways | null; within(x: number, z: number, r: number, f: (a: Walker) => boolean | void): void; /** x, z and velocity of those near a point, four numbers each; returns how many. */ around(x: number, y: number, z: number, r: number, out: Float32Array): number;
  /** Null while he sits in a vehicle. */ visitor(): Visitor | null;
}

const Rule = { Free: 0, Stop: 1, Signal: 2 };
interface Kind { name: string; body: number; wheel: number; zf: number; zr: number; half: number; r: number; len: number; nose: number; share: number; reach: number }
/** What a vehicle waits for. */
export type Why = '' | 'light' | 'sign' | 'junction' | 'people' | 'queue' | 'halt' | 'car';
export interface Car {
  k: Kind; slot: number; lane: number; next: number; back: number; back2: number; /** Front axle along the lane. */ s: number; v: number; a: number; mood: number; /** The path across the junction ahead is ours. */ go: boolean; stood: number; dwell: number; served: number; clear: number; look: number; /** What `clear` stands for: people on the way, or no room behind a crossing. */ queue: boolean; why: Why;
  spin: number; steer: number; /** Seconds that an unseen car has not been moved yet. */ late: number; x: number; y: number; z: number; fx: number; fz: number; r: number; g: number; b: number; metal: number; pitch: number; on: boolean; wait: number; /** Of a shuttle's doors, 0 … 1. */ open: number; /** So many people sit in it who are really there: it has its exact place in every picture. */ crew: number; /** Goes up whenever it begins a new life somewhere else. */ stay: number; /** Metres to the visitor. */ far: number;
}
/** The shuttles on the streets are the one that can be boarded: leaves of the doors [hinge x, z, front leaf 1 or rear leaf -1, width], the steering wheel and how far it leans (props/rides.ts). */
const LEAVES = [[1.262, -4.85, 1, 1], [1.262, -3.85, -1, 1], [1.268, -0.65, 1, 1.16], [1.268, 0.51, -1, 1.16]], STEP = 0.376, HELM = [-0.66, 1.1, -4.585], LEAN = 0.44;

const PAINT: [number, number, number][] = [[0.60, 0.61, 0.60], [0.60, 0.61, 0.60], [0.012, 0.013, 0.015], [0.012, 0.013, 0.015], [0.10, 0.105, 0.11], [0.10, 0.105, 0.11], [0.33, 0.34, 0.35], [0.33, 0.34, 0.35], [0.018, 0.045, 0.13], [0.22, 0.012, 0.014], [0.03, 0.055, 0.06], [0.17, 0.155, 0.13]];
const COUNT: Record<QualityTier, number> = { mini: 5, low: 13, medium: 26, high: 44, ultra: 66 }, REACH: Record<QualityTier, number> = { mini: 120, low: 240, medium: 320, high: 400, ultra: 460 };
/** Every so many vehicles a shuttle; metres up to which a shuttle has its finest model, thirty thousand faces; slots of a car and of a shuttle. */
const SHUTTLE = 8, FINE: Record<QualityTier, number> = { mini: 6, low: 6, medium: 8, high: 10, ultra: 12 }, PARTS = 5, MORE = 10;
/** How busy the streets are, by hour. */
const BUSY = [0.12, 0.08, 0.06, 0.06, 0.1, 0.25, 0.6, 1, 1, 0.8, 0.75, 0.8, 0.9, 0.85, 0.8, 0.9, 1, 1, 0.85, 0.65, 0.5, 0.4, 0.3, 0.2];
const WEIGHT = [0.15, 0.1, 0.5, 0.8, 2.2, 5]; // by rank of the street
const ACC = 1.5, BRK = 2.3, HARD = 8;

/** Cars and shuttles on the real streets: right-hand traffic, traffic lights, stop signs, and brakes for people. */
export class Traffic {
  readonly lanes: Lane[] = []; private cars: Car[] = []; private kinds: Kind[] = []; private bus: Kind | null = null; private total: number[] = []; private sum = 0; private want = 0; private reach = 320; private rnd = mulberry(7919); private hit = { x: 0, y: 0, z: 0, i: 0 };
  /** Set by the game; without it only the player is seen. */ private foot: OnFoot | null = null; /** Where people cross. */ readonly crossings: Crossings; private folk = new Float32Array(4 * 48); private folkN = 0; /** Metres at the beginning of a lane that stay free, because people cross there; and where one waits at its end, before the stripes. */ private keep = new Float32Array(0); private line = new Float32Array(0);
  /** Other moving things on the street, e.g. the shuttle the player rides in. */ obstacles: Obstacle[] = []; enabled = true; private fine = 8; private leaf = [-1, -1]; private helm = -1; /** The seats of a shuttle: x, top of the cushion, z, heading. */ readonly cushions: readonly (readonly [number, number, number, number])[];
  private planes = new THREE.Frustum(); private m = new THREE.Matrix4(); private ball = new THREE.Sphere(); private hourSeen = -1;

  constructor(private ctx: GameContext, private field: PropField, lib: PropLibrary, p: Places, private height: (x: number, z: number) => number) {
    const R = p.road; let o = 0;
    for (let i = 0; i < R.n.length; i++) {
      const n = R.n[i], pts = new Float32Array(n * 3), s = new Float32Array(n), v = new Float32Array(n).fill(R.v[i]);
      for (let k = 0; k < n; k++, o++) { const x = p.lane[o * 2] / 100, z = p.lane[o * 2 + 1] / 100; pts[k * 3] = x; pts[k * 3 + 1] = height(x, z) + p.lanelift[o] / 1000; pts[k * 3 + 2] = z; if (k) s[k] = s[k - 1] + Math.hypot(x - pts[k * 3 - 3], z - pts[k * 3 - 1]); }
      for (let k = 1; k + 1 < n; k++) { // bends: 2 m/s² to the side
        const ax = pts[k * 3] - pts[k * 3 - 3], az = pts[k * 3 + 2] - pts[k * 3 - 1], bx = pts[k * 3 + 3] - pts[k * 3], bz = pts[k * 3 + 5] - pts[k * 3 + 2], t = Math.abs(Math.atan2(ax * bz - az * bx, ax * bx + az * bz)), l = (Math.hypot(ax, az) + Math.hypot(bx, bz)) / 2; if (t > 1e-3) v[k] = Math.min(v[k], Math.max(3, Math.sqrt((2 * l) / t)));
      }
      for (let k = n - 2; k >= 0; k--) v[k] = Math.min(v[k], Math.sqrt(v[k + 1] ** 2 + 2.6 * (s[k + 1] - s[k])));
      this.lanes.push({ p: pts, s, v, len: s[n - 1], kind: R.kind[i], junction: R.j[i], group: R.g[i], rule: R.r[i], entry: (R.io[i] & 1) > 0, exit: (R.io[i] & 2) > 0, rank: R.rank[i], lane: R.lane[i], next: Int16Array.from(R.next[i], (a) => a[0]), weight: Float32Array.from(R.next[i], (a) => a[1]), cross: Float32Array.from(R.cross[i]), hit: Int16Array.from(R.hit[i]), stops: Float32Array.from(R.stops.filter((a) => a[0] === i), (a) => a[1]), fork: 0, sign: 0 });
    }
    for (const l of this.lanes) if (l.kind) { const p = l.p, e = p.length, ax = p[3] - p[0], az = p[5] - p[2], bx = p[e - 3] - p[e - 6], bz = p[e - 1] - p[e - 4], t = Math.atan2(ax * bz - az * bx, ax * bx + az * bz); l.sign = t > 0.45 ? INST.RIGHT : t < -0.45 ? INST.LEFT : 0; }
    for (const l of this.lanes) if (!l.kind) for (const i of l.next) for (const j of l.next) { // where do two ways out of this lane part?
      const a = this.lanes[i], b = this.lanes[j]; if (i === j || !a.kind || !b.kind) continue; let k = 0; for (; k < a.s.length; k++) { let d = 1e9; for (let m = 0; m < b.p.length; m += 3) d = Math.min(d, Math.hypot(a.p[k * 3] - b.p[m], a.p[k * 3 + 2] - b.p[m + 2])); if (d > 2.4) break; } a.fork = Math.max(a.fork, a.s[Math.min(k, a.s.length - 1)]);
    }
    for (const l of this.lanes) { this.sum += l.kind || l.len < 25 ? 0 : l.len * WEIGHT[l.rank]; this.total.push(this.sum); }
    const share: Record<string, number> = { sedan: 0.3, csuv: 0.37, ev: 0.17, pickup: 0.16, bus: 0 };
    for (const [name, q] of Object.entries(share)) { const plain = lib.index.get(`${name}:body`), body = name === 'bus' ? lib.index.get('shuttle') ?? plain : plain, wheel = lib.index.get(`${name}:wheel`); if (plain === undefined || body === undefined || wheel === undefined) continue; const t = lib.types[plain], [zf, zr, half, r] = t.axles!, L = t.box![2], k: Kind = { name, body, wheel, zf, zr, half, r, len: L, nose: L / 2 + zf, share: q, reach: Math.hypot(L / 2, t.box![1]) }; if (name === 'bus') this.bus = k; else this.kinds.push(k); if (body !== plain) { this.leaf = [lib.index.get('shuttle_door') ?? -1, lib.index.get('shuttle_doorb') ?? -1]; this.helm = lib.index.get('shuttle_helm') ?? -1; } }
    this.cushions = (this.bus && lib.types[this.bus.body].eyes) ?? []; this.crossings = new Crossings(this.lanes, (g) => this.cycle(g)); this.meet(null);
  }
  /** The people are there: whom to brake for, and which footways lead over the streets. */
  meet(f: OnFoot | null): void {
    this.foot = f; const X = this.crossings, w = this.ctx.world; X.build(f?.ways ?? null, { height: this.height, surface: (x, z) => w.surfaceAt(x, z) }); X.within = f ? (x, z, r, g) => f.within(x, z, r, g) : null; X.visitor = () => (f ? f.visitor() : this.alone());
    this.keep = Float32Array.from(this.lanes, (l, i) => (l.kind ? 0 : X.on[i].reduce((m, o) => (o.s - o.x.half < 8 ? Math.max(m, o.s + o.x.half) : m), 0)));
    const { lanes } = this; this.line = Float32Array.from(lanes, (l, i) => (l.kind ? l.len : X.on[i].reduce((m, o) => (o.s > l.len - (l.rule === Rule.Signal ? Crossings.LAST : 9) ? Math.min(m, o.s - o.x.half - 0.8) : m), l.len)));
    // where one junction follows on the other, nobody comes faster than he can stop at its line
    const slow = (v: Float32Array, most: number): void => { for (let k = 0; k < v.length; k++) v[k] = Math.min(v[k], most); }; lanes.forEach((l, i) => { if (!l.kind && this.line[i] < 28 && (l.rule || l.next.some((n) => lanes[n].hit.length > 0))) slow(l.v, Math.sqrt(4.8 * Math.max(1.2, this.line[i] - 1.2))); });
    for (const l of lanes) if (l.kind && l.next.length) { const end = lanes[l.next[0]].v[0]; for (let k = 0; k < l.v.length; k++) l.v[k] = Math.min(l.v[k], Math.sqrt(end * end + 3 * (l.len - l.s[k]))); }
  }
  private alone(): Visitor { const p = this.ctx.player, h = Math.PI - (p.heading * Math.PI) / 180; return { x: p.position.x, y: p.position.y, z: p.position.z, vx: p.velocity.x, vz: p.velocity.z, fx: Math.sin(h), fz: Math.cos(h) }; }

  /** Whether something drives here, or within `r` metres. */
  drives(x: number, z: number, r: number): boolean { for (const { p } of this.lanes) for (let i = 3; i < p.length; i += 3) { const a = p[i - 3], b = p[i - 1], u = p[i] - a, v = p[i + 2] - b, k = Math.min(1, Math.max(0, ((x - a) * u + (z - b) * v) / (u * u + v * v || 1))); if ((a + u * k - x) ** 2 + (b + v * k - z) ** 2 < r * r) return true; } return false; }
  setQuality(tier: QualityTier): void { this.reach = REACH[tier]; this.want = COUNT[tier]; this.fine = FINE[tier]; this.hourSeen = -1; }
  /** Everything that drives now, for sound and for people who look before they cross. */
  get list(): readonly Car[] { return this.cars; }
  /** How busy the streets are now, 0 … 1. */
  get busy(): number { return BUSY[Math.floor(this.ctx.env.hour) % 24]; }
  /** Where everything was drawn last: three rows of four numbers and one of colours from `slot · 16` on. In a vehicle's own frame −Z is ahead and +X to the right. */
  get drawn(): Float32Array { return this.field.dyn; }
  point(c: Car, x: number, y: number, z: number, out: { x: number; y: number; z: number }): void { const D = this.field.dyn, o = c.slot * 16; out.x = D[o] * x + D[o + 1] * y + D[o + 2] * z + D[o + 3]; out.y = D[o + 4] * x + D[o + 5] * y + D[o + 6] * z + D[o + 7]; out.z = D[o + 8] * x + D[o + 9] * y + D[o + 10] * z + D[o + 11]; }

  /** Seconds since the lights of a group turned green, 0 … 60: the same clock as `propSignal` in material.ts. */
  private cycle(group: number): number { return (G.uEmTime.value + group * 30) % 60; }
  /** 2 green, 1 amber, 0 red. */
  private light(group: number): number { const t = this.cycle(group); return t < 25 ? 2 : t < 29 ? 1 : 0; }

  /** Point at station s of a lane, or on what comes before (negative) or after it on this car's way. */
  private at(c: Car, s: number, out: { x: number; y: number; z: number; i: number }): void {
    let i = c.lane; if (s < 0) { if (c.back >= 0) { i = c.back; s += this.lanes[i].len; if (s < 0 && c.back2 >= 0) { i = c.back2; s += this.lanes[i].len; } } } else if (s > this.lanes[i].len && c.next >= 0) { s -= this.lanes[i].len; i = c.next; const l = this.lanes[i]; if (s > l.len && l.next.length) { s -= l.len; i = l.next[0]; } }
    const l = this.lanes[i], S = l.s, n = S.length; let a = 0, b = n - 1; while (b - a > 1) { const m = (a + b) >> 1; if (S[m] <= s) a = m; else b = m; }
    const t = (s - S[a]) / Math.max(1e-6, S[b] - S[a]), p = l.p, q = a * 3, r = b * 3; out.x = p[q] + (p[r] - p[q]) * t; out.y = p[q + 1] + (p[r + 1] - p[q + 1]) * t; out.z = p[q + 2] + (p[r + 2] - p[q + 2]) * t; out.i = a;
  }
  private limit(l: Lane, s: number): number { const S = l.s; let a = 0, b = S.length - 1; while (b - a > 1) { const m = (a + b) >> 1; if (S[m] <= s) a = m; else b = m; } const t = Math.min(1, Math.max(0, (s - S[a]) / Math.max(1e-6, S[b] - S[a]))); return l.v[a] + (l.v[b] - l.v[a]) * t; }
  private choose(c: Car): void {
    const l = this.lanes[c.lane]; c.go = l.kind === 1; if (!l.next.length) { c.next = -1; return; } let w = 0; const big = c.k === this.bus;
    const W = (k: number) => { const n = this.lanes[l.next[k]], e = n.kind ? this.lanes[n.next[0]] : n; return l.weight[k] * (big && e.rank < 3 ? 0.02 : 1) * (e.exit && e.len < 60 ? 0.6 : 1); };
    for (let k = 0; k < l.next.length; k++) w += W(k); let r = this.rnd() * w; for (let k = 0; k < l.next.length; k++) { r -= W(k); if (r <= 0) { c.next = l.next[k]; break; } c.next = l.next[k]; } if (this.lanes[c.next].kind === 0) c.go = true;
  }

  /** Put a car on the street somewhere the player does not see it appear. */
  private place(c: Car, first: boolean): boolean {
    const cam = this.ctx.camera.position, px = this.ctx.player.position.x || cam.x, pz = this.ctx.player.position.z || cam.z, h = this.hit;
    for (let t = 0; t < 14; t++) {
      const r = this.rnd() * this.sum; let a = 0, b = this.total.length - 1; while (a < b) { const m = (a + b) >> 1; if (this.total[m] < r) a = m + 1; else b = m; }
      const l = this.lanes[a]; if (l.kind || l.len < 25 || (c.k === this.bus && l.rank < 3)) continue; const s = 6 + this.rnd() * (l.len - 12); c.lane = a; c.next = c.back = c.back2 = -1; this.at(c, s, h); const d = Math.hypot(h.x - px, h.z - pz); if (d > this.reach || d < (first ? 25 : 70)) continue;
      if (!first && d < 260) { this.ball.center.set(h.x, h.y + 1, h.z); this.ball.radius = 6; if (this.planes.intersectsSphere(this.ball)) continue; }
      if (this.cars.some((o) => o !== c && o.on && Math.hypot(o.x - h.x, o.z - h.z) < 14 + o.k.len / 2)) continue;
      c.s = s; c.x = h.x; c.z = h.z; c.v = Math.min(this.limit(l, s) * 0.8, Math.sqrt(3 * Math.max(0, this.line[a] - s - c.k.nose))); c.a = 0; c.on = true; c.stood = c.dwell = 0; c.served = -1; c.clear = 1e9; c.look = this.rnd() * 0.2; c.mood = 0.88 + this.rnd() * 0.24; c.steer = 0; c.pitch = 0; c.open = 0; c.why = ''; c.queue = false; c.stay++; const q = PAINT[Math.floor(this.rnd() * PAINT.length)]; [c.r, c.g, c.b] = c.k === this.bus ? [0.88, 0.88, 0.84] : q; c.metal = c.k !== this.bus && this.rnd() < 0.6 ? INST.METALLIC : 0; this.choose(c); return true;
    }
    c.on = false; c.wait = 0.4 + this.rnd(); return false;
  }
  /** Change how many cars there are; the last ones leave when nobody looks. */
  private crew(first: boolean): void {
    const n = this.enabled ? Math.max(1, Math.round(this.want * BUSY[Math.floor(this.ctx.env.hour) % 24])) : 0;
    while (this.cars.length < n) { const i = this.cars.length, big = this.bus && i % SHUTTLE === 1; let r = this.rnd(), k = this.kinds[0]; for (const q of this.kinds) { k = q; r -= q.share; if (r <= 0) break; } if (!k && !this.bus) return; const c: Car = { k: big ? this.bus! : k, slot: this.slots, lane: 0, next: -1, back: -1, back2: -1, s: 0, v: 0, a: 0, mood: 1, go: false, stood: 0, dwell: 0, served: -1, clear: 1e9, look: 0, spin: 0, steer: 0, late: 0, x: 0, y: -999, z: 0, fx: 0, fz: 1, r: 0, g: 0, b: 0, metal: 0, pitch: 0, on: false, wait: 0, queue: false, why: '', open: 0, crew: 0, stay: 0, far: 1e9 }; this.slots += big ? MORE : PARTS; this.cars.push(c); this.place(c, first); }
    this.n = n;
  }
  private n = 0; private odd = false; private slots = 0;

  /** Is the way across the junction free for this car? */
  private free(c: Car, path: number, giveWay: boolean): boolean {
    const me = this.lanes[path];
    for (const o of this.cars) {
      if (o === c || !o.on) continue; const L = this.lanes[o.lane];
      for (let j = 0; j < me.hit.length; j++) {
        const h = me.hit[j]; if (o.lane === h || (o.back === h && o.s < o.k.len) || (o.go && o.next === h && L.kind === 0)) return false;
        if (giveWay && o.next === h && L.kind === 0 && (L.rule === Rule.Free || (L.rule === Rule.Signal && this.light(L.group) === 2)) && o.v > 1 && (L.len - o.s) / Math.max(o.v, 3) < 4.2) return false;
      }
    }
    return true;
  }
  /** Is there room for the whole of it beyond the junction, and beyond the crossing there? */
  private room(c: Car, path: number): boolean { const P = this.lanes[path], out = P.kind ? (P.next.length ? P.next[0] : -1) : path; if (out < 0) return true; const need = Math.max(6, this.keep[out] + c.k.len + 0.8); for (const o of this.cars) if (o !== c && o.on && o.lane === out && o.v < 2 && o.s - o.k.len < need) return false; return true; }
  /** Somebody or something in the way at this place, which will be reached in `t` seconds. People walk on meanwhile, those of the crowd not blindly: they stop at a kerb. */
  private someone(x: number, z: number, half: number, t: number): boolean {
    const p = this.foot ? this.crossings.him : this.ctx.player.position, v = this.ctx.player.velocity, walk = half + 0.7, near = half + 0.42; if (p) { const u = Math.min(1.2, t), dx = p.x + v.x * u - x, dz = p.z + v.z * u - z; if (dx * dx + dz * dz < walk * walk) return true; }
    for (const o of this.obstacles) if ((o.x - x) ** 2 + (o.z - z) ** 2 < (walk + o.r) ** 2) return true; const f = this.folk, u = Math.min(0.45, t); for (let i = 0; i < this.folkN; i++) { const j = i * 4, vx = f[j + 2], vz = f[j + 3], dx = f[j] + vx * u - x, dz = f[j + 1] + vz * u - z; if (dx * dx + dz * dz < near * near) return true; } return false; // whoever keeps to the pavement is no reason to brake
  }
  /** The crossings on its way, from those it still stands on to those far ahead: does it have to wait before one of them? Metres it may still go, 1e9: all of them are free. */
  private yield(c: Car, gap: number, lead: number): number {
    const X = this.crossings, L = this.lanes, F = c.k.nose, half = c.k.half + 0.16, cab = c.k.len / 2 - 1.7, x = c.x + c.fx * cab, z = c.z + c.fz * cab, y = c.y + (c.k === this.bus ? 1.9 : 1.15); let best = 1e9; c.queue = false; const n = c.next, after = n >= 0 && L[n].next.length === 1 ? L[n].next[0] : -1;
    for (let k = -2; k < 3; k++) {
      const i = k === -2 ? c.back2 : k === -1 ? c.back : k === 0 ? c.lane : k === 1 ? n : after; if (i < 0 || (k === -2 && c.back < 0)) continue; const off = (k === -2 ? -L[c.back].len - L[i].len : k === -1 ? -L[i].len : k === 0 ? 0 : k === 1 ? L[c.lane].len : L[c.lane].len + L[n].len) - c.s - F; if (off > 45) break;
      for (const o of X.on[i]) {
        const d = off + o.s - o.x.half; if (d < -2 * o.x.half - c.k.len - 1 || d > 60) continue; const stop = X.ask(o, c.slot, d, c.v, half, c.k.len, x, y, z, c.fx, c.fz), left = d - Crossings.STAND;
        if (stop && left < best) { best = Math.max(0, left); c.queue = false; } else if (d > 0.3 && left < best && gap + (lead * lead) / 5 < d + 2 * o.x.half + c.k.len + 1.2 && c.v * c.v < 4.6 * Math.max(0.1, left)) { best = Math.max(0, left); c.queue = true; } // nobody stops on the stripes
      }
    } return best;
  }

  /** A car that left lane x by another way: metres to its front (x ends `off` metres ahead) as long as its tail is still in the common part. */
  private tail(o: Car, x: number, off: number, least: number): number {
    if (x < 0) return -1; const near = o.back === x; if (!near && o.back2 !== x) return -1; const p = near ? o.s : this.lanes[o.back].len + o.s, y = near ? o.lane : o.back; return p - o.k.len < Math.max(least, this.lanes[y].fork) ? off + p : -1;
  }
  private drive(c: Car, dt: number): void {
    const L = this.lanes[c.lane], N = c.next >= 0 ? this.lanes[c.next] : null, left = L.len - c.s, h = this.hit; let gap = 1e9, lead = 0, soon = 1e9, behind = false;
    // the car in front, on this lane or the next two
    const F = c.k.nose;
    for (const o of this.cars) {
      if (o === c || !o.on) continue; let d = -1; if (o.lane === c.lane) { d = o.s - c.s; if (d > 0 && !o.go) behind = true; } else if (o.lane === c.next) d = left + o.s; else if (N?.kind && N.next[0] === o.lane) d = left + N.len + o.s; else { d = this.tail(o, c.lane, left, 0); if (d <= 0 && L.kind) d = this.tail(o, c.back, -c.s, 0); if (d <= 0 && N && N.len < 14) d = this.tail(o, c.next, left + N.len, 4); }
      if (d <= 0 || d > 90) continue; const g = d - F - (o.k.len - o.k.nose); if (g < gap) { gap = g; lead = o.v; }
    }
    let v0 = this.limit(L, c.s) * c.mood; if (N) v0 = Math.min(v0, Math.sqrt((N.v[0] * c.mood) ** 2 + 3.2 * left));
    let line = 1e9, why: Why = 'car'; const brake = (c.v * c.v) / (2 * BRK) + 5, front = this.line[c.lane] - c.s - F; // metres from the bumper to the line
    if (L.kind === 0 && N && !c.go && front < brake + 6) {
      const light = L.rule === Rule.Signal ? this.light(L.group) : 2, turn = N.hit.length > 0; let ok = false;
      why = L.rule === Rule.Stop ? 'sign' : light === 2 ? 'junction' : 'light'; if (L.rule === Rule.Stop) ok = c.stood > 0.9 && front < 3 && this.free(c, c.next, true); else if (light === 2 || (light === 1 && front < (c.v * c.v) / 6)) ok = !turn || this.free(c, c.next, L.rule === Rule.Signal);
      if (ok && !this.room(c, c.next)) { ok = false; why = 'queue'; } if (ok && !behind && !(c.clear < front + 4 && !c.queue && c.v < 1)) c.go = true; else line = Math.max(0, front - 0.6); // whoever still waits for people does not take the junction from the others
    }
    if (L.kind === 0 && c.go && L.rule === Rule.Signal && front > 0.8) { const t = this.cycle(L.group); if (t >= 25 && (t >= 29 || front / Math.max(3, c.v) > 28.7 - t) && c.v * c.v < 5.6 * Math.max(0.2, front - 0.6)) { c.go = false; line = front - 0.6; why = 'light'; } }
    for (let i = c.next, d = left - F, k = 0; k < 2 && i >= 0 && d < brake + 12; k++) { const X = this.lanes[i]; if (X.rule && (k || L.kind)) { const e = d + this.line[i]; const u = X.rule === Rule.Signal ? this.light(X.group) : 0; if (e < brake + 12 && (!u || (u === 1 && e > (c.v * c.v) / 6))) soon = Math.min(soon, Math.max(0, e - 0.6)); } d += X.len; i = X.next.length ? X.next[0] : -1; } // a short lane ahead: its line comes soon
    let door = 0; if (c.k === this.bus && N) for (const s of N.stops) { const d = left + s - 0.3; if (d < brake + 20 && !N.lane) v0 = Math.min(v0, Math.sqrt(3 * Math.max(0.5, d))); }
    if (c.k === this.bus) for (let k = 0; k < L.stops.length; k++) { const d = L.stops[k] - c.s; if (k + c.lane * 8 === c.served || d < -1 || d > brake + 20 || L.lane) continue; if (d < 1.2 && c.v < 0.4) { c.dwell += dt; if (c.dwell > 0.8 && c.dwell < 10) door = 1; if (c.dwell > 12) { c.served = k + c.lane * 8; c.dwell = 0; } } if (d - 0.3 < line) { line = Math.max(0, d - 0.3); why = 'halt'; } }
    if (c.open !== door) c.open = door > c.open ? Math.min(1, c.open + dt / 1.6) : Math.max(0, c.open - dt / 1.8);
    // people: looked for eight times a second, on the crossings and along the way ahead
    c.look -= dt;
    if (c.look <= 0) {
      c.look = 0.125; c.clear = 1e9; const far = Math.min(34, brake + 7), cam = this.ctx.camera.position; if ((c.x - cam.x) ** 2 + (c.z - cam.z) ** 2 < 220 ** 2) {
        c.clear = this.yield(c, gap, lead); this.at(c, c.s + F + far * 0.45, h); this.folkN = this.foot ? this.foot.around(h.x, h.y, h.z, far * 0.55 + 4, this.folk) : 0;
        const him = this.crossings.him, near = this.folkN > 0 || this.obstacles.length > 0 || !him || (him.x - h.x) ** 2 + (him.z - h.z) ** 2 < (far * 0.55 + 9) ** 2; if (near) for (let d = F + 0.4; d < Math.min(far, c.clear + 4) + F; d += 1.7) { this.at(c, c.s + d, h); if (this.someone(h.x, h.z, c.k.half, (d - F) / Math.max(2, c.v))) { if (d - F - 2.6 < c.clear) { c.clear = Math.max(0, d - F - 2.6); c.queue = false; } break; } }
      }
    } else c.clear = Math.max(0, c.clear - c.v * dt);
    if (c.clear < line) why = c.queue ? 'queue' : 'people'; c.why = Math.min(line, c.clear) < gap - 2 ? why : 'car';
    const stop = Math.min(line, c.clear); let a = ACC * (c.k === this.bus ? 0.65 : 1) * (1 - (c.v / Math.max(0.5, v0)) ** 4);
    const push = (g: number, v: number, room: number) => { const w = room + Math.max(0, c.v * (v > 0 || room > 1 ? 1.25 : 0.35) + (c.v * (c.v - v)) / (2 * Math.sqrt(ACC * BRK))); const need = c.v > v ? (c.v - v) ** 2 / (2 * Math.max(0.5, g - room)) : 0; a = Math.min(a, Math.max(-1.25 * need - 1.2, ACC * (1 - (c.v / Math.max(0.5, v0)) ** 4 - (w / Math.max(0.15, g)) ** 2))); }; // not harder than it has to be
    if (gap < 80) push(gap, lead, 2.2); if (soon < stop) push(soon + 0.4, 0, 0.45); if (stop < 80) push(stop + 0.4, 0, 0.45); // a little more than what is left at the line: no creeping over it
    a = Math.max(-HARD, a); const jerk = (a < -5 ? 40 : a < c.a ? 14 : 4) * dt; c.a += Math.max(-jerk, Math.min(jerk, a - c.a)); c.v = Math.max(0, c.v + c.a * dt); if (c.v < 0.05 && c.a <= 0) { c.v = 0; c.stood += dt; } else if (c.v > 1.5) c.stood = 0;
    if (L.kind === 0 && N?.kind && !c.go && c.s > L.len - 0.4) { c.v = 0; c.a = 0; } // never onto a junction uninvited
    const go = c.v * dt; c.s += go; c.spin = (c.spin + go / c.k.r) % (Math.PI * 2);
    if (c.s >= L.len) { if (c.next < 0) { if (L.exit || !L.next.length) { c.on = false; c.wait = 0.5; } return; } c.s -= L.len; c.back2 = c.back; c.back = c.lane; c.lane = c.next; c.served = -1; this.choose(c); }
  }

  /** The indicator: on from 40 m before the junction until the car has left it. */
  private wink(c: Car): number { const l = this.lanes[c.lane]; return l.kind ? l.sign : c.next >= 0 && l.len - c.s < 40 ? this.lanes[c.next].sign : 0; }
  private rises(c: Car, y: number, fy: number): number { const h = this.hit, o = c.s + c.k.nose, l = c.k.len / 2; this.at(c, o + 12.5, h); const near = h.y - y - fy * (l + 12.5); this.at(c, o + 25, h); return roadBits(near, h.y - y - fy * (l + 25)); }
  private pose(c: Car, dt: number): void {
    const h = this.hit, wb = c.k.zr - c.k.zf; this.at(c, c.s, h); const ax = h.x, ay = h.y, az = h.z; this.at(c, c.s - wb, h); let fx = ax - h.x, fy = ay - h.y, fz = az - h.z; const l = Math.hypot(fx, fy, fz) || 1; fx /= l; fy /= l; fz /= l;
    this.at(c, c.s + 0.9, h); const tx = h.x - ax, tz = h.z - az, tl = Math.hypot(tx, tz) || 1, d = Math.asin(Math.max(-0.6, Math.min(0.6, (fx * tz - fz * tx) / tl))); c.steer += (d - c.steer) * Math.min(1, dt * 8); c.pitch += (Math.max(-0.018, Math.min(0.018, c.a * 0.006)) - c.pitch) * Math.min(1, dt * 5);
    const D = this.field.dyn, rl = Math.hypot(fx, fz) || 1, rx = -fz / rl, rz = fx / rl; /* right = forward × up */ const ux = -rz * fy, uy = rz * fx - rx * fz, uz = rx * fy; c.fx = fx; c.fz = fz; const mx = ax - fx * (c.k.zf * -1), my = ay - fy * (c.k.zf * -1), mz = az - fz * (c.k.zf * -1); c.x = mx; c.y = my; c.z = mz;
    // the body nods a little when it brakes; wheels stay on the street
    const bx = fx + ux * c.pitch, by = fy + uy * c.pitch, bz = fz + uz * c.pitch, vx = ux - fx * c.pitch, vy = uy - fy * c.pitch, vz = uz - fz * c.pitch, night = this.ctx.env.night, bits = c.metal | (night > 0.25 || this.ctx.env.rain > 0.3 || c.k === this.bus ? INST.LIGHTS : 0) | (c.a < -0.5 || c.v < 0.1 ? INST.BRAKE : 0) | this.wink(c) | (night > 0.04 ? this.rises(c, my, by) : 0);
    let o = c.slot * 16; row(D, o, rx, vx, -bx, mx); row(D, o + 4, 0, vy, -by, my); row(D, o + 8, rz, vz, -bz, mz); D[o + 12] = c.r; D[o + 13] = c.g; D[o + 14] = c.b; D[o + 15] = bits;
    for (let w = 0; w < 4; w++) {
      const right = w & 1, fr = w < 2, st = fr ? -c.steer : 0, zz = fr ? c.k.zf : c.k.zr, side = right ? 1 : -1, ca = Math.cos(st) * side, sa = Math.sin(st) * side, sp = c.spin * -side, cs = Math.cos(sp), ss = Math.sin(sp), wx = mx + rx * c.k.half * side + ux * c.k.r - fx * zz, wy = my + uy * c.k.r - fy * zz, wz = mz + rz * c.k.half * side + uz * c.k.r - fz * zz;
      // columns of (steer, half turn for the left side, spin) in the car's frame: X = (ca, 0, -sa), Y = (sa ss, cs, ca ss), Z = (sa cs, -ss, ca cs)
      const Xx = ca, Xz = -sa, Yx = sa * ss, Yy = cs, Yz = ca * ss, Zx = sa * cs, Zy = -ss, Zz = ca * cs; o += 16; row(D, o, rx * Xx - fx * Xz, rx * Yx + ux * Yy - fx * Yz, rx * Zx + ux * Zy - fx * Zz, wx); row(D, o + 4, -fy * Xz, uy * Yy - fy * Yz, uy * Zy - fy * Zz, wy); row(D, o + 8, rz * Xx - fz * Xz, rz * Yx + uz * Yy - fz * Yz, rz * Zx + uz * Zy - fz * Zz, wz); D[o + 12] = c.r; D[o + 13] = c.g; D[o + 14] = c.b; D[o + 15] = bits;
    }
    if (c.k !== this.bus || this.helm < 0) return; // leaves of the doors, and the wheel in the driver's hands
    const B = c.slot * 16, e = c.open * c.open * (3 - 2 * c.open); for (const [hx, hz, k, w] of LEAVES) { const t = -Math.PI / 2 - k * e * 1.52, ct = Math.cos(t), sn = Math.sin(t); fix(D, B, (o += 16), ct * w, 0, -sn * w, 0, 1, 0, sn, 0, ct, hx, STEP, hz); }
    const g = -c.steer * 15, cg = Math.cos(g), sg = Math.sin(g), cl = Math.cos(LEAN), sl = Math.sin(LEAN); fix(D, B, o + 16, cg, sl * sg, -cl * sg, 0, cl, sl, sg, -sl * cg, cl * cg, HELM[0], HELM[1], HELM[2]);
  }

  update(dt: number): void {
    const cam = this.ctx.camera; if (this.hourSeen !== Math.floor(this.ctx.env.hour)) { const first = this.hourSeen < 0 && !this.cars.length; this.hourSeen = Math.floor(this.ctx.env.hour); this.crew(first); }
    this.planes.setFromProjectionMatrix(this.m.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse)); dt = Math.min(dt, 0.1); this.crossings.tick(dt); const p = this.ctx.player.position, M = this.field.movers, glow = this.ctx.env.night > 0.04 ? 14 : 0; /* the light on the road may be in view when the car is not */ let n = 0; this.odd = !this.odd;
    for (let i = 0; i < this.cars.length; i++) {
      const c = this.cars[i]; if (!c.on) { if (i < this.n && (c.wait -= dt) <= 0) this.place(c, false); if (!c.on) continue; }
      // nobody sees it: it keeps to the rules every other time and has no wheels
      const b = this.ball; b.center.set(c.x, c.y + 0.8, c.z); b.radius = c.k.reach + glow + 3; const d = (c.far = Math.hypot(c.x - p.x, c.z - p.z)), seen = d < 80 || c.crew > 0 || c.y < -900 || this.planes.intersectsSphere(b); c.late += dt; if (!seen && dt < 0.05 && (i & 1) === (this.odd ? 1 : 0)) continue;
      const step = Math.min(0.1, c.late); c.late = 0; if (step > 0) this.drive(c, step); if (!c.on) continue;
      if (c.y > -900 && (d > this.reach + 70 || (i >= this.n && d > 150))) { c.on = false; c.y = -999; c.wait = 0.2 + this.rnd(); continue; } if (!seen) { const h = this.hit; this.at(c, c.s, h); const x = h.x, z = h.z; c.y = h.y; this.at(c, c.s + c.k.zf - c.k.zr, h); const l = Math.hypot(x - h.x, z - h.z) || 1; c.fx = (x - h.x) / l; c.fz = (z - h.z) / l; c.x = x + c.fx * c.k.zf; c.z = z + c.fz * c.k.zf; continue; } this.pose(c, step);
      const big = c.k === this.bus, parts = big && this.helm >= 0 && d < 95 ? MORE : PARTS;
      for (let w = 0; w < parts; w++, n++) { let m = M[n]; if (!m) M[n] = m = { type: 0, slot: 0, x: 0, y: 0, z: 0, r: 1 }; const o = (c.slot + w) * 16; m.type = !w ? c.k.body : w < 5 ? c.k.wheel : w < 9 ? this.leaf[LEAVES[w - 5][2] > 0 ? 0 : 1] : this.helm; m.slot = c.slot + w; m.x = this.field.dyn[o + 3]; m.y = this.field.dyn[o + 7] + (w ? 0 : 0.8); m.z = this.field.dyn[o + 11]; m.r = !w ? c.k.reach + glow : w < 5 ? c.k.r * 1.2 : w < 9 ? 2.2 : 0.3; m.fine = big && !w ? this.fine : 0; }
    }
    this.field.moverCount = n;
  }
  /** Start again around a new place (after a teleport). */
  reset(): void { for (const c of this.cars) { c.on = false; c.y = -999; } for (let i = 0; i < this.n; i++) this.place(this.cars[i], true); }

  /** Push a standing or walking person out of the cars; true when one was touched. Mutates `pos`. */
  push(pos: { x: number; y: number; z: number }, radius: number): boolean {
    let hit = false; for (const c of this.cars) {
      if (!c.on || Math.abs(c.y - pos.y) > 2) continue; const dx = pos.x - c.x, dz = pos.z - c.z, f = dx * c.fx + dz * c.fz, r = -dx * c.fz + dz * c.fx, hl = c.k.len / 2 + radius, hw = c.k.half + 0.18 + radius; if (Math.abs(f) >= hl || Math.abs(r) >= hw) continue; hit = true;
      if (hw - Math.abs(r) < hl - Math.abs(f)) { const k = Math.sign(r || 1) * hw - r; pos.x += -c.fz * k; pos.z += c.fx * k; } else { const k = Math.sign(f || 1) * hl - f; pos.x += c.fx * k; pos.z += c.fz * k; }
    }
    return hit;
  }
}
function row(d: Float32Array, o: number, a: number, b: number, c: number, e: number): void { d[o] = a; d[o + 1] = b; d[o + 2] = c; d[o + 3] = e; }
/** A part that is fixed to a body: its three axes and its place in the body's frame. It has the colour and the lights of the body. */
function fix(d: Float32Array, from: number, to: number, ax: number, ay: number, az: number, bx: number, by: number, bz: number, cx: number, cy: number, cz: number, x: number, y: number, z: number): void {
  for (let r = 0; r < 12; r += 4) { const p = d[from + r], q = d[from + r + 1], s = d[from + r + 2]; row(d, to + r, p * ax + q * ay + s * az, p * bx + q * by + s * bz, p * cx + q * cy + s * cz, p * x + q * y + s * z + d[from + r + 3]); } for (let i = 12; i < 16; i++) d[to + i] = d[from + i];
}
function mulberry(a: number): () => number { return () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
