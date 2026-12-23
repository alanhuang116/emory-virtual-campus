import * as THREE from 'three';
import type { GameContext, QualityTier } from '../../core/types.ts';
import { G } from '../../render/globals.ts';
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

const Rule = { Free: 0, Stop: 1, Signal: 2 };
interface Kind { name: string; body: number; wheel: number; zf: number; zr: number; half: number; r: number; len: number; nose: number; share: number; reach: number }
interface Car {
  k: Kind; slot: number; lane: number; next: number; back: number; back2: number; /** Front axle along the lane. */ s: number; v: number; a: number; mood: number; /** The path across the junction ahead is ours. */ go: boolean; stood: number; dwell: number; served: number; clear: number; look: number;
  spin: number; steer: number; /** Seconds that an unseen car has not been moved yet. */ late: number; x: number; y: number; z: number; fx: number; fz: number; r: number; g: number; b: number; metal: number; pitch: number; on: boolean; wait: number;
}

const PAINT: [number, number, number][] = [[0.60, 0.61, 0.60], [0.60, 0.61, 0.60], [0.012, 0.013, 0.015], [0.012, 0.013, 0.015], [0.10, 0.105, 0.11], [0.10, 0.105, 0.11], [0.33, 0.34, 0.35], [0.33, 0.34, 0.35], [0.018, 0.045, 0.13], [0.22, 0.012, 0.014], [0.03, 0.055, 0.06], [0.17, 0.155, 0.13]];
const COUNT: Record<QualityTier, number> = { mini: 3, low: 8, medium: 15, high: 26, ultra: 40 }, REACH: Record<QualityTier, number> = { mini: 120, low: 240, medium: 320, high: 400, ultra: 460 };
/** How busy the streets are, by hour. */
const BUSY = [0.12, 0.08, 0.06, 0.06, 0.1, 0.25, 0.6, 1, 1, 0.8, 0.75, 0.8, 0.9, 0.85, 0.8, 0.9, 1, 1, 0.85, 0.65, 0.5, 0.4, 0.3, 0.2];
const WEIGHT = [0.15, 0.1, 0.5, 0.8, 2.2, 5]; // by rank of the street
const ACC = 1.5, BRK = 2.3, HARD = 8;

/** Cars and shuttles on the real streets: right-hand traffic, traffic lights, stop signs, and brakes for people. */
export class Traffic {
  readonly lanes: Lane[] = []; private cars: Car[] = []; private kinds: Kind[] = []; private bus: Kind | null = null; private total: number[] = []; private sum = 0; private want = 0; private reach = 320; private rnd = mulberry(7919); private hit = { x: 0, y: 0, z: 0, i: 0 };
  /** Is somebody within r metres of this point? Set by the game; without it only the player is seen. */
  people: ((x: number, z: number, r: number) => boolean) | null = null; /** Other moving things on the street, e.g. the shuttle the player rides in. */ obstacles: Obstacle[] = []; enabled = true;
  private planes = new THREE.Frustum(); private m = new THREE.Matrix4(); private ball = new THREE.Sphere(); private hourSeen = -1;

  constructor(private ctx: GameContext, private field: PropField, lib: PropLibrary, p: Places, height: (x: number, z: number) => number) {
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
    for (const [name, q] of Object.entries(share)) { const body = lib.index.get(`${name}:body`), wheel = lib.index.get(`${name}:wheel`); if (body === undefined || wheel === undefined) continue; const t = lib.types[body], [zf, zr, half, r] = t.axles!, L = t.box![2], k: Kind = { name, body, wheel, zf, zr, half, r, len: L, nose: L / 2 + zf, share: q, reach: Math.hypot(L / 2, t.box![1]) }; if (name === 'bus') this.bus = k; else this.kinds.push(k); }
  }

  setQuality(tier: QualityTier): void { this.reach = REACH[tier]; this.want = COUNT[tier]; this.hourSeen = -1; }
  /** Everything that drives now, for sound and for people who look before they cross. */
  get list(): readonly { x: number; z: number; v: number; on: boolean; k: { name: string; len: number } }[] { return this.cars; }

  /** Seconds of green, amber, red: the same clock as `propSignal` in material.ts. */
  private light(group: number): number { const t = (G.uEmTime.value + group * 30) % 60; return t < 25 ? 2 : t < 29 ? 1 : 0; }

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
      c.s = s; c.x = h.x; c.z = h.z; c.v = this.limit(l, s) * 0.8; c.a = 0; c.on = true; c.stood = c.dwell = 0; c.served = -1; c.clear = 1e9; c.look = this.rnd() * 0.2; c.mood = 0.88 + this.rnd() * 0.24; c.steer = 0; c.pitch = 0; const q = PAINT[Math.floor(this.rnd() * PAINT.length)]; [c.r, c.g, c.b] = c.k === this.bus ? [0.62, 0.63, 0.63] : q; c.metal = c.k !== this.bus && this.rnd() < 0.6 ? INST.METALLIC : 0; this.choose(c); return true;
    }
    c.on = false; c.wait = 0.4 + this.rnd(); return false;
  }
  /** Change how many cars there are; the last ones leave when nobody looks. */
  private crew(first: boolean): void {
    const n = this.enabled ? Math.max(1, Math.round(this.want * BUSY[Math.floor(this.ctx.env.hour) % 24])) : 0;
    while (this.cars.length < n) { const i = this.cars.length, big = this.bus && (i === 1 || i === 14); let r = this.rnd(), k = this.kinds[0]; for (const q of this.kinds) { k = q; r -= q.share; if (r <= 0) break; } if (!k && !this.bus) return; const c: Car = { k: big ? this.bus! : k, slot: i * 5, lane: 0, next: -1, back: -1, back2: -1, s: 0, v: 0, a: 0, mood: 1, go: false, stood: 0, dwell: 0, served: -1, clear: 1e9, look: 0, spin: 0, steer: 0, late: 0, x: 0, y: -999, z: 0, fx: 0, fz: 1, r: 0, g: 0, b: 0, metal: 0, pitch: 0, on: false, wait: 0 }; this.cars.push(c); this.place(c, first); }
    this.n = n;
  }
  private n = 0; private odd = false;

  /** Is the way across the junction free for this car? */
  private free(c: Car, path: number, giveWay: boolean): boolean {
    const me = this.lanes[path], out = me.next.length ? me.next[0] : -1;
    for (const o of this.cars) {
      if (o === c || !o.on) continue; const L = this.lanes[o.lane]; if (o.lane === out && o.s - o.k.len < 6 && o.v < 2) return false; // no room beyond the junction
      for (let j = 0; j < me.hit.length; j++) {
        const h = me.hit[j]; if (o.lane === h || (o.back === h && o.s < o.k.len) || (o.go && o.next === h && L.kind === 0)) return false;
        if (giveWay && o.next === h && L.kind === 0 && (L.rule === Rule.Free || (L.rule === Rule.Signal && this.light(L.group) === 2)) && o.v > 1 && (L.len - o.s) / Math.max(o.v, 3) < 4.2) return false;
      }
    }
    return true;
  }
  private someone(x: number, z: number, r: number): boolean {
    const p = this.ctx.player.position; if ((p.x - x) ** 2 + (p.z - z) ** 2 < r * r) return true; for (const o of this.obstacles) if ((o.x - x) ** 2 + (o.z - z) ** 2 < (r + o.r) ** 2) return true; return this.people ? this.people(x, z, r) : false;
  }

  /** A car that left lane x by another way: metres to its front (x ends `off` metres ahead) as long as its tail is still in the common part. */
  private tail(o: Car, x: number, off: number, least: number): number {
    if (x < 0) return -1; const near = o.back === x; if (!near && o.back2 !== x) return -1; const p = near ? o.s : this.lanes[o.back].len + o.s, y = near ? o.lane : o.back; return p - o.k.len < Math.max(least, this.lanes[y].fork) ? off + p : -1;
  }
  private drive(c: Car, dt: number): void {
    const L = this.lanes[c.lane], N = c.next >= 0 ? this.lanes[c.next] : null, left = L.len - c.s, h = this.hit; let gap = 1e9, lead = 0, behind = false;
    // the car in front, on this lane or the next two
    const F = c.k.nose;
    for (const o of this.cars) {
      if (o === c || !o.on) continue; let d = -1; if (o.lane === c.lane) { d = o.s - c.s; if (d > 0 && !o.go) behind = true; } else if (o.lane === c.next) d = left + o.s; else if (N?.kind && N.next[0] === o.lane) d = left + N.len + o.s; else { d = this.tail(o, c.lane, left, 0); if (d <= 0 && L.kind) d = this.tail(o, c.back, -c.s, 0); if (d <= 0 && N && N.len < 14) d = this.tail(o, c.next, left + N.len, 4); }
      if (d <= 0 || d > 90) continue; const g = d - F - (o.k.len - o.k.nose); if (g < gap) { gap = g; lead = o.v; }
    }
    let v0 = this.limit(L, c.s) * c.mood; if (N) v0 = Math.min(v0, Math.sqrt((N.v[0] * c.mood) ** 2 + 3.2 * left));
    let line = 1e9; const brake = (c.v * c.v) / (2 * BRK) + 5, front = left - F; // metres from the bumper to the line
    if (L.kind === 0 && N && !c.go && front < brake + 6) {
      const light = L.rule === Rule.Signal ? this.light(L.group) : 2, turn = N.hit.length > 0; let ok = false;
      if (L.rule === Rule.Stop) ok = c.stood > 0.9 && front < 3 && this.free(c, c.next, true); else if (light === 2 || (light === 1 && front < (c.v * c.v) / 6)) ok = !turn || this.free(c, c.next, L.rule === Rule.Signal);
      if (ok && !behind) c.go = true; else line = Math.max(0, front - 0.6);
    }
    if (L.kind === 0 && c.go && L.rule === Rule.Signal && this.light(L.group) === 0 && front > 1.5) { c.go = false; line = front - 0.6; }
    if (c.k === this.bus) for (let k = 0; k < L.stops.length; k++) { const d = L.stops[k] - c.s; if (k + c.lane * 8 === c.served || d < -1 || d > brake + 20 || L.lane) continue; if (d < 1.2 && c.v < 0.4) { c.dwell += dt; if (c.dwell > 9) { c.served = k + c.lane * 8; c.dwell = 0; } } line = Math.min(line, Math.max(0, d - 0.3)); }
    // people: looked for five times a second along the way ahead
    c.look -= dt;
    if (c.look <= 0) {
      c.look = 0.2; c.clear = 1e9; const far = Math.min(34, brake + 7), cam = this.ctx.camera.position; if ((c.x - cam.x) ** 2 + (c.z - cam.z) ** 2 < 220 ** 2) {
        for (let d = F + 0.4; d < far + F; d += 1.7) { this.at(c, c.s + d, h); if (this.someone(h.x, h.z, 1.55)) { c.clear = Math.max(0, d - F - 2.6); break; } }
        for (let k = 0; k < L.cross.length; k++) { const d = L.cross[k] - c.s - F; if (d < 0.5 || d > far) continue; this.at(c, L.cross[k], h); if (this.someone(h.x, h.z, 3.6)) c.clear = Math.min(c.clear, Math.max(0, d - 3)); }
      }
    } else c.clear = Math.max(0, c.clear - c.v * dt);
    const stop = Math.min(line, c.clear); let a = ACC * (c.k === this.bus ? 0.65 : 1) * (1 - (c.v / Math.max(0.5, v0)) ** 4);
    const push = (g: number, v: number, room: number) => { const w = room + Math.max(0, c.v * (v > 0 || room > 1 ? 1.25 : 0.35) + (c.v * (c.v - v)) / (2 * Math.sqrt(ACC * BRK))); a = Math.min(a, ACC * (1 - (c.v / Math.max(0.5, v0)) ** 4 - (w / Math.max(0.15, g)) ** 2)); };
    if (gap < 80) push(gap, lead, 2.2); if (stop < 80) push(stop + 0.4, 0, 0.45); // a little more than what is left at the line: no creeping over it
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
  }

  update(dt: number): void {
    const cam = this.ctx.camera; if (this.hourSeen !== Math.floor(this.ctx.env.hour)) { const first = this.hourSeen < 0 && !this.cars.length; this.hourSeen = Math.floor(this.ctx.env.hour); this.crew(first); }
    this.planes.setFromProjectionMatrix(this.m.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse)); dt = Math.min(dt, 0.1); const p = this.ctx.player.position, M = this.field.movers, glow = this.ctx.env.night > 0.04 ? 14 : 0; /* the light on the road may be in view when the car is not */ let n = 0; this.odd = !this.odd;
    for (let i = 0; i < this.cars.length; i++) {
      const c = this.cars[i]; if (!c.on) { if (i < this.n && (c.wait -= dt) <= 0) this.place(c, false); if (!c.on) continue; }
      // nobody sees it: it keeps to the rules every other time and has no wheels
      const b = this.ball; b.center.set(c.x, c.y + 0.8, c.z); b.radius = c.k.reach + glow + 3; const d = Math.hypot(c.x - p.x, c.z - p.z), seen = d < 80 || c.y < -900 || this.planes.intersectsSphere(b); c.late += dt; if (!seen && dt < 0.05 && (i & 1) === (this.odd ? 1 : 0)) continue;
      const step = Math.min(0.1, c.late); c.late = 0; if (step > 0) this.drive(c, step); if (!c.on) continue;
      if (c.y > -900 && (d > this.reach + 70 || (i >= this.n && d > 150))) { c.on = false; c.y = -999; c.wait = 0.2 + this.rnd(); continue; } if (!seen) { this.at(c, c.s, this.hit); c.x = this.hit.x; c.y = this.hit.y; c.z = this.hit.z; continue; } this.pose(c, step);
      for (let w = 0; w < 5; w++, n++) { let m = M[n]; if (!m) M[n] = m = { type: 0, slot: 0, x: 0, y: 0, z: 0, r: 1 }; const o = (c.slot + w) * 16; m.type = w ? c.k.wheel : c.k.body; m.slot = c.slot + w; m.x = this.field.dyn[o + 3]; m.y = this.field.dyn[o + 7] + (w ? 0 : 0.8); m.z = this.field.dyn[o + 11]; m.r = w ? c.k.r * 1.2 : c.k.reach + glow; }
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
function mulberry(a: number): () => number { return () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
