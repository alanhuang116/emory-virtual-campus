import * as THREE from 'three';
import type { WorldQuery } from '../../core/types.ts';
import type { Crowns } from '../../player/crowns.ts';
import { clamp, damp, smooth, wrap } from '../../player/motor.ts';
import { AIR, type Roofs } from './roofs.ts';

/** Metres per second: ahead, with the quick key, straight up, straight down. Metres over the ground at most, as the rules for pilots have it (400 feet), and at least. */
export const CRUISE = 12, RUSH = 22, RISE = 6, SINK = 5, CEILING = 120, LOW = 1.15;
/** How fast it climbs and dives at most on its way ahead, and with the quick key. */
export const STEEP = 9, STEEPEST = 14;
/** What it does to go faster, to go another way and to stop, m/s²; how long its motors take to answer; how near it comes to anything. */
const PUSH = 9, GRIP = 14, BRAKE = 10, ANSWER = 0.1, NEAR = 1.05, TILT = 0.045;
const DEG = Math.PI / 180, UP = new THREE.Vector3(0, 1, 0), DOWN = new THREE.Vector3(0, -1, 0);
/** It flies where its lens looks, up and down as well: one hand has all the directions. Round the horizon lies a band in which it stays level, so that one can look a little down on the campus and keep one's height. Radians. */
export const slope = (pitch: number): number => { const p = pitch / DEG; return (p < 0 ? p * smooth(9, 20, -p) : p * smooth(1, 8, p)) * DEG; };

/** What the hands ask for: to the right, ahead to where it looks, straight up; −1 … 1. `level`: ahead without climbing or diving, whatever the lens looks at. */
export interface Wish { x: number; y: number; up: number; fast: boolean; level: boolean }
/** Eight looks round it, then up and down: metres to the nearest thing, `FAR` where there is none. */
export const FAR = 9;

/**
 * The drone in the air.  It keeps its place by itself, answers a little late, leans into every change of speed, is pushed by the wind, slides along walls, over roofs and round crowns instead of hitting them,
 * and stops over whatever is below.  Everything about it is worked out here; nothing is drawn.
 */
export class Flight {
  readonly pos = new THREE.Vector3(); readonly vel = new THREE.Vector3(); /** Radians like the view's: 0 north, positive to the right; the camera's own tilt. */ yaw = 0; pitch = 0; /** What the body does against the horizon; the camera shows a small part of it. */ readonly lean = new THREE.Vector2();
  /** Where the visitor's hand has turned it; it follows softly. */ aimYaw = 0; aimPitch = 0; /** 1 … 4: how much closer the lens looks. */ zoom = 1; aimZoom = 1; /** Metres to what stands round it: from straight ahead to the right, then above and below. */ readonly near = new Float32Array(10).fill(FAR);
  /** Metres over the ground. */ height = 0; /** 1 while it is where the campus is modelled, 0 where it would lose touch. */ signal = 1; /** Seconds in the air. */ time = 0; /** The way it has come, until it had nothing but sky above it: so it gets home. */ readonly crumbs: THREE.Vector3[] = []; private open = false; /** And the way it has come from the last place under the open sky: out from under a bridge it goes as it went in. */ private under: THREE.Vector3[] = []; private last = new THREE.Vector3();
  private acc = new THREE.Vector3(); private want = new THREE.Vector3(); private v = new THREE.Vector3(); private n = new THREE.Vector3(); private o = new THREE.Vector3(); private look = 0; private gust = new THREE.Vector3(); private phase = Math.random() * 100;
  /** `roofs`: the houses above the walls that somebody on foot knows; they come from the net at the first flight. */
  constructor(private world: WorldQuery, private bounds: () => readonly [number, number, number, number], private crowns: () => Crowns | null | undefined, private roofs: () => Roofs | null = () => null) {}

  /** It hangs here and looks there. */
  place(p: THREE.Vector3, yaw: number, pitch: number): void { this.pos.copy(p); this.vel.set(0, 0, 0); this.acc.set(0, 0, 0); this.yaw = this.aimYaw = yaw; this.pitch = this.aimPitch = pitch; this.zoom = this.aimZoom = 1; this.lean.set(0, 0); this.near.fill(FAR); this.crumbs.length = this.under.length = 0; this.last.set(1e9, 0, 0); this.open = false; this.time = 0; this.height = p.y - this.world.groundHeight(p.x, p.z); this.signal = 1; }
  turn(x: number, y: number): void { const k = 1 / Math.max(1, this.aimZoom * 0.8); this.aimYaw += x * k; this.aimPitch = clamp(this.aimPitch - y * k, -89 * DEG, 60 * DEG); }
  closer(n: number): void { this.aimZoom = clamp(this.aimZoom * Math.exp(-n * 0.16), 1, 4); }

  /** One picture on. `wind` in metres per second; `calm`: no shaking for whoever does not bear it. */
  step(dt: number, w: Wish, wind: THREE.Vector3, calm: boolean): void {
    this.time += dt; const { vel, acc, want, pos } = this, s = Math.sin(this.yaw), c = Math.cos(this.yaw), top = w.fast ? RUSH : CRUISE, a = w.level ? 0 : slope(this.pitch), steep = w.fast ? STEEPEST : STEEP, rise = Math.abs(w.y * top * Math.sin(a)), way = w.y * top * (rise > steep ? steep / rise : 1), f = way * Math.cos(a), r = w.x * top * 0.9;
    want.set(c * r + s * f, clamp(way * Math.sin(a) + (w.up > 0 ? w.up * RISE : w.up * SINK), -steep, steep), s * r - c * f); this.edge(want);
    // The motors: towards the wish as hard as they can, and never at once.
    const v = this.v.subVectors(want, vel), flat = Math.hypot(v.x, v.z), slows = want.x * vel.x + want.z * vel.z < vel.x * vel.x + vel.z * vel.z, most = slows ? (w.x || w.y ? GRIP : BRAKE) : PUSH * (w.fast ? 1.35 : 1), k = flat > 1e-4 ? Math.min(most, flat * 2.6) / flat : 0; v.set(v.x * k, clamp(v.y * 3.2, -10, 10), v.z * k); acc.lerp(v, 1 - Math.exp(-dt / ANSWER)); vel.addScaledVector(acc, dt);
    this.avoid(dt); pos.addScaledVector(vel, dt); this.blow(dt, wind, calm); this.settle(dt); this.angles(dt, wind, calm); this.trail();
  }
  /** Turns and leans as `step` does, for a flight that somebody else leads. `to`: where it is now. */
  led(dt: number, to: THREE.Vector3): void { const v = this.v.subVectors(to, this.pos).multiplyScalar(1 / Math.max(dt, 1e-3)); this.acc.subVectors(v, this.vel).multiplyScalar(1 / Math.max(dt, 1e-3)).clampLength(0, 12); this.vel.copy(v); this.pos.copy(to); this.height = to.y - this.world.groundHeight(to.x, to.z); this.time += dt; this.angles(dt, this.gust.set(0, 0, 0), true); this.trail(); }

  /** At the end of the campus, and at the height where drones have to end, it is held back softly. */
  private edge(v: THREE.Vector3): void {
    const b = this.bounds(), p = this.pos, soft = 26, k = (left: number): number => clamp(left / soft, -0.6, 1), x0 = p.x - b[0] + 45, x1 = b[2] - p.x + 45, z0 = p.z - b[1] + 45, z1 = b[3] - p.z + 45; this.signal = clamp(Math.min(x0, x1, z0, z1) / 45, 0, 1);
    if (v.x < 0) v.x *= k(x0); else v.x *= k(x1); if (v.z < 0) v.z *= k(z0); else v.z *= k(z1); if (x0 < 0) v.x += 3; if (x1 < 0) v.x -= 3; if (z0 < 0) v.z += 3; if (z1 < 0) v.z -= 3; const up = CEILING - this.height; if (v.y > 0) v.y = Math.min(v.y, up * 0.8); if (up < 0) v.y = Math.min(v.y, Math.max(-3, up * 0.6));
  }
  /** It never goes faster towards a thing than it can stop before it; what is left of its speed goes along the wall. */
  private avoid(dt: number): void {
    const { vel, v, n, pos, world } = this, speed = vel.length(); if (speed > 0.15) for (let i = 0; i < 2; i++) { const l = vel.length(); if (l < 0.1) break; v.copy(vel).multiplyScalar(1 / l); const reach = (l * l) / (2 * BRAKE) + NEAR + 1.2, hit = world.raycast(pos, v, reach); if (!hit) break; n.copy(hit.normal); if (n.dot(v) > 0) n.negate(); this.hold(n, hit.distance * -v.dot(n) - NEAR); }
    const R = this.roofs(); if (R && speed > 0.15) for (let i = 0; i < 3; i++) { const l = vel.length(); if (l < 0.1) break; v.copy(vel).multiplyScalar(1 / l); const reach = (l * l) / (2 * BRAKE) + 1.8, t = R.meets(pos, v, reach, n); if (t >= reach) break; this.hold(n, t * -v.dot(n) - (n.y > 0 ? LOW - AIR : 0.45)); }
    // One look round it in every picture, the next one a little further on; and whatever comes too near pushes softly.
    const { near, o } = this, i = (this.look = (this.look + 1) % 10); if (i < 8) { const a = this.yaw + (i * Math.PI) / 4; o.set(Math.sin(a), 0, -Math.cos(a)); } else o.copy(i === 8 ? UP : DOWN); const h = world.raycast(pos, o, FAR); near[i] = Math.min(h ? h.distance : FAR, R ? R.meets(pos, o, FAR) + (i < 8 ? 0 : AIR) : FAR); if (h && h.distance < NEAR + 0.25) { n.copy(h.normal); if (n.dot(o) > 0) n.negate(); this.hold(n, h.distance * -o.dot(n) - NEAR); }
    const g = this.height - LOW; if (vel.y < 0) vel.y = Math.max(vel.y, -Math.sqrt(2 * BRAKE * 0.6 * Math.max(0, g)) - (g < 0 ? 0 : 0.02)); void dt;
  }
  /** Not faster along −n than it can stop within `left` metres. */
  private hold(n: THREE.Vector3, left: number): void { const into = -this.vel.dot(n), may = left > 0 ? Math.sqrt(2 * BRAKE * 0.7 * left) : Math.max(-1.6, left * 3); if (into > may) this.vel.addScaledVector(n, into - may); }
  /** Whatever still lies too near after the step moves it: walls, trunks, the floor below, leaves. */
  private settle(dt: number): void {
    const { pos, vel, world, v, n } = this, r = 0.55; v.set(pos.x, pos.y - 0.98 + 0.43, pos.z); /* the walker's capsule, small and as high as the drone */
    if (world.resolveCapsule(v, r, 0.98)) { n.set(v.x - pos.x, 0, v.z - pos.z); const l = n.length(); if (l > 1e-4 && l < 1.5) { n.multiplyScalar(1 / l); pos.x = v.x; pos.z = v.z; const into = -vel.dot(n); if (into > 0) vel.addScaledVector(n, into); } }
    const R = this.roofs(), aside = R?.out(pos, 0.6, n) ?? 0; if (aside > 0) { pos.addScaledVector(n, Math.min(aside, 0.12 + dt * 9)); const into = -vel.dot(n); if (into > 0) vel.addScaledVector(n, into); }
    const ground = world.groundHeight(pos.x, pos.z), floor = Math.max(ground, world.floorHeight(pos.x, pos.z, pos.y + 0.2), R?.floor(pos.x, pos.y, pos.z, 0.4) ?? -Infinity), low = floor + LOW; if (pos.y < low) { pos.y += Math.min(low - pos.y, dt * 7 + (low - pos.y) * 0.25); if (vel.y < 0) vel.y = 0; } this.height = pos.y - ground;
    const d = this.crowns()?.out(pos, 0.5, n) ?? 0; if (d > 0) { const go = Math.min(d, 0.12 + dt * 9); pos.addScaledVector(n, go); const into = -vel.dot(n); if (into > 0) vel.addScaledVector(n, into * Math.min(1, dt * 12 + 0.3)); }
  }
  /** It holds its place against the wind, but not without a trace. */
  private blow(dt: number, wind: THREE.Vector3, calm: boolean): void { const t = this.time + this.phase, k = calm ? 0.25 : 1, w = Math.hypot(wind.x, wind.z), g = 0.5 + 0.5 * Math.sin(t * 0.9 + Math.sin(t * 0.37) * 2.1); this.gust.set(wind.x * 0.012 * g + (0.05 + w * 0.008) * Math.sin(t * 1.7), (0.03 + w * 0.006) * Math.sin(t * 1.23 + 1), wind.z * 0.012 * g + (0.05 + w * 0.008) * Math.cos(t * 1.41)).multiplyScalar(k); this.pos.addScaledVector(this.gust, dt); }
  private angles(dt: number, wind: THREE.Vector3, calm: boolean): void {
    this.yaw += (this.aimYaw - this.yaw) * (1 - Math.exp(-dt / 0.11)); this.pitch += (this.aimPitch - this.pitch) * (1 - Math.exp(-dt / 0.1)); this.zoom += (this.aimZoom - this.zoom) * (1 - Math.exp(-dt / 0.14));
    const s = Math.sin(this.yaw), c = Math.cos(this.yaw), { acc, vel, lean } = this, w = Math.hypot(wind.x, wind.z), t = this.time + this.phase, q = calm ? 0 : 0.004 + w * 0.0022, ahead = (s * acc.x - c * acc.z) * TILT + (s * vel.x - c * vel.z) * 0.011, side = (c * acc.x + s * acc.z) * TILT + (c * vel.x + s * vel.z) * 0.009;
    lean.x = damp(lean.x, clamp(ahead, -0.5, 0.5) + q * Math.sin(t * 7.1) * Math.sin(t * 1.3), 7, dt); lean.y = damp(lean.y, clamp(side, -0.5, 0.5) + q * Math.sin(t * 6.3 + 2) * Math.sin(t * 1.1), 7, dt);
  }
  /** Remembers its way until there is nothing but sky above it; later on, wherever something is above it again. */
  private trail(): void { const { crumbs, under, pos } = this; if (this.last.distanceToSquared(pos) < 2.2) return; this.last.copy(pos); const c = this.covered(pos); if (!c) under.length = 0; under.push(pos.clone()); if (under.length > 300) under.splice(1, 2); if (this.open) return; crumbs.push(pos.clone()); if (crumbs.length > 400) crumbs.splice(1, 2); if (this.height > 9 && !c) this.open = true; }
  /** Is anything above this point? */
  covered(p: THREE.Vector3): boolean { return !!this.roofs()?.covers(p) || !!this.world.raycast(p, UP, 90) || (this.crowns()?.free(p, UP, 40) ?? 40) < 39.9; }
  /** The top of whatever stands here: roof, crown or ground. */
  top(x: number, z: number): number { const g = this.world.groundHeight(x, z), h = this.world.raycast(this.o.set(x, g + 190, z), DOWN, 190); return Math.max(h ? h.point.y : g, this.crowns()?.top(x, z) ?? g, this.roofs()?.top(x, z) ?? g); }
  /** Metres that are free from `a` along `d`, at most `far`. */
  free(a: THREE.Vector3, d: THREE.Vector3, far: number): number { const h = this.world.raycast(a, d, far + 1.6), R = this.roofs(); return Math.min(far, h ? h.distance - 1.6 : far, this.crowns()?.free(a, d, far + 1) ?? far, R ? R.meets(a, d, far + 0.6) - 0.6 : far); }
  /** What is in the way from `a` to `b`: 100 for a house or anything else that is hard, 1 for leaves. */
  private costs(a: THREE.Vector3, b: THREE.Vector3): number { const d = this.v.subVectors(b, a), l = d.length(); if (l < 0.05) return 0; d.multiplyScalar(1 / l); const R = this.roofs(); return (this.world.raycast(a, d, l + 0.5, true) || (R && R.meets(a, d, l) < l) ? 100 : 0) + ((this.crowns()?.free(a, d, l) ?? l) < l - 0.1 ? 1 : 0); }
  /** The first of these places that can be reached from `a` without anything in the way; if there is none, the best. */
  private best(a: THREE.Vector3, to: THREE.Vector3[]): THREE.Vector3 { let r = to[0], c = Infinity; for (const p of to) { const k = this.costs(a, p); if (k < c) { c = k; r = p; if (!k) break; } } return r; }
  /** Out from under a roof or from among trees: to the nearest place with nothing but sky above it, or back as it came. */
  private exit(): THREE.Vector3[] {
    const { pos, under, world } = this; if (!this.covered(pos)) return []; for (const r of [3, 6, 10, 15]) for (let i = 0; i < 12; i++) { const a = this.yaw + (i * Math.PI) / 6, q = new THREE.Vector3(pos.x + Math.sin(a) * r, 0, pos.z - Math.cos(a) * r); q.y = Math.max(pos.y, world.groundHeight(q.x, q.z) + LOW); if (!this.covered(q) && this.costs(pos, q) < 1) return [q]; }
    const l = under.slice(0, -1).reverse(); return l.length < 24 || this.roofs()?.covers(pos) ? l.map((p) => p.clone()) : [];
  }

  /** The way home to `goal`, a place where it has hung before: out from under whatever is above it, up over everything between, across, down to where it first saw the sky, and from there as it came. As long as it has not seen the sky at all, only as it came. */
  home(goal: THREE.Vector3): Way {
    const out = this.open ? this.exit() : [], a = out[out.length - 1] ?? this.pos.clone(), back = this.crumbs.map((c) => c.clone()).reverse(), gate = back[0] ?? goal.clone(), dx = gate.x - a.x, dz = gate.z - a.z, flat = Math.hypot(dx, dz), at = (k: number, y: number): THREE.Vector3 => new THREE.Vector3(a.x + dx * k, y, a.z + dz * k), over: THREE.Vector3[] = []; let high = Math.max(a.y, gate.y);
    if (flat > 6) { const n = Math.ceil(flat / 4), u = Math.min(0.24, 14 / flat); for (let i = 0; i <= n; i++) high = Math.max(high, this.top(a.x + (dx * i) / n, a.z + (dz * i) / n) + 6); if (high > a.y + 1) over.push(this.best(a, [u * 0.4, 0, -u * 0.3].map((k) => at(k, high - 0.5)))); over.push(this.best(gate, [1 - u, 1 - u * 0.4, 1, 1 + u * 0.4].map((k) => at(k, high)))); }
    else if (this.costs(a, gate) >= 100) over.push(at(1, Math.max(high, this.top(gate.x, gate.z) + 3)));
    const end = [...(this.open || flat <= 6 ? back : [gate]), goal.clone()], line = (mid: THREE.Vector3[]): Way => { const pts = [this.pos.clone()]; let last = pts[0]; for (const p of [...out, ...mid, ...end]) if (p.distanceTo(last) > 2.4 || p.equals(goal)) { if (p.equals(goal) && p.distanceTo(last) < 1.6 && pts.length > 1) pts.pop(); pts.push(p); last = p; } return new Way(pts); };
    // A line bends most smoothly through few places. Where that would take it into something, it goes up and down as straight as it was looked for.
    const way = line(over), cuts = this.cuts(way); if (!cuts || !over.length) return way; const stiff = (p: THREE.Vector3, q: THREE.Vector3): THREE.Vector3[] => { const l = p.distanceTo(q); return [0.25, 0.5, 0.75].map((k) => (l > 16 ? k * (1 - 4 / l) * 1.3334 : k)).map((k) => p.clone().lerp(q, k)); }, first = over[0], final = over[over.length - 1];
    const firm = line([...(over.length > 1 ? stiff(a, first) : []), ...over, ...stiff(gate, final).reverse()]); return this.cuts(firm) < cuts ? firm : way;
  }
  /** How many pieces of a way go through something hard. */
  private cuts(w: Way): number { const n = Math.min(150, Math.ceil(w.length / 3.5)), a = w.on(0, new THREE.Vector3()), b = new THREE.Vector3(); let c = 0; for (let i = 1; i <= n; i++) { w.on(i / n, b); if (this.costs(a, b) >= 100) c++; a.copy(b); } return c; }
}

/** A smooth line through a few places, flown as fast as its length asks for: there in 2.2 to 6.5 seconds, however far it is. */
export class Way {
  readonly seconds: number; readonly length: number; /** Nothing of this size flies half a kilometre in six seconds: so many times faster than it really would. */ readonly haste: number; private curve: THREE.CatmullRomCurve3;
  constructor(pts: THREE.Vector3[]) { if (pts.length < 2) pts.push(pts[0].clone().addScalar(1e-3)); this.curve = new THREE.CatmullRomCurve3(pts, false, 'centripetal'); this.curve.arcLengthDivisions = Math.min(600, pts.length * 24); this.length = this.curve.getLength(); this.seconds = clamp(1.6 + this.length / 38, 2.2, 6.5); this.haste = Math.max(1, Math.ceil((1.44 * this.length) / this.seconds / RUSH - 0.2)); }
  /** 0 … 1 of its length. */
  on(s: number, out: THREE.Vector3): THREE.Vector3 { return this.curve.getPointAt(clamp(s, 0, 1), out); }
  /** 0 … 1 of the time. */
  at(u: number, out: THREE.Vector3): THREE.Vector3 { const k = smooth(0, 1, u); return this.curve.getPointAt(clamp(k * 0.75 + u * 0.25 * (1 - (1 - u) * (1 - u)), 0, 1), out); }
}
export { DEG, wrap };
