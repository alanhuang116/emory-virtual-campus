import * as THREE from 'three';
import type { Actor, Handling } from '../../contracts.ts';
import type { PlayerSystem } from '../../../player/player.ts';
import type { Doll } from './thrower.ts';

const TAU = Math.PI * 2, wrap = (a: number): number => a - TAU * Math.round(a / TAU), soft = (t: number): number => (t <= 0 ? 0 : t >= 1 ? 1 : t * t * (3 - 2 * t));
/** Without the size of a body: what a hand holds is as large in everybody's. */
function bare(m: THREE.Matrix4): THREE.Matrix4 { const e = m.elements, k = 1 / (Math.hypot(e[0], e[1], e[2]) || 1); for (let i = 0; i < 11; i++) if (i % 4 !== 3) e[i] *= k; return m; }

/** Where the game stands in the world. The lane has its origin on the ground under the face of the board; +Z leads to the board, +X to the left of whoever throws, +Y up. */
export class Lane {
  /** Lane → world, and back. */ readonly out = new THREE.Matrix4(); readonly into = new THREE.Matrix4(); /** Radians, 0 north, to the right: the way to the board. */ heading = 0; y = 0;
  /** Heading in degrees. */
  place(x: number, y: number, z: number, heading: number): void { this.heading = (heading * Math.PI) / 180; this.y = y; this.out.makeRotationY(Math.PI - this.heading).setPosition(x, y, z); this.into.copy(this.out).invert(); }
}

/** The visitor's own body. He is led by the hand: his keys are the game's meanwhile. */
export class Visitor implements Doll {
  readonly at = new THREE.Matrix4(); readonly steps = true; far = 0; private way: readonly number[] = []; private i = 0; private pace = 1.4; private goes = false; private again = 0; /** Turning on the spot: from, by how much, how long, for how long already. */ private to = { from: 0, by: 0, span: 1, t: 1 }; private v = new THREE.Vector3(); private stuck = 0;
  constructor(private p: PlayerSystem, private lane: Lane) {}
  get build(): 'm' | 'f' { return (this.p.figure as { info?: { gender?: 'm' | 'f' } } | null)?.info?.gender ?? 'm'; }
  read(): void { const o = this.p.figure?.object3D; if (o) this.at.multiplyMatrices(this.lane.into, o.matrixWorld); }
  hand(side: 'left' | 'right', out: THREE.Matrix4): THREE.Matrix4 { const f = this.p.figure; return f?.hand ? bare(f.hand(side, out).premultiply(this.lane.into)) : out.copy(this.at); }
  use(h: Handling | null): void { this.p.use(h); }
  world(p: THREE.Vector3): THREE.Vector3 { return p.applyMatrix4(this.lane.out); }
  get speed(): number { return this.p.motor.speed; }
  get there(): boolean { return !this.goes && this.to.t >= this.to.span && this.speed < 0.08; }
  walk(way: readonly number[], turn: number, pace = 1.45): void { this.way = way; this.i = 0; this.pace = pace; this.turned = turn; this.goes = true; this.again = this.stuck = 0; this.p.aim(false); } private turned = 0;
  turn(turn: number): void { this.turned = turn; if (!this.goes) this.face(); }
  /** Not at once, as one who aims with the lens would, but as somebody who stands and turns round. */
  private face(): void { const t = this.to, now = this.p.facingYaw; t.from = now; t.by = wrap(this.lane.heading - this.turned - now); t.span = Math.abs(t.by) < 0.03 ? 0.01 : 0.34 + 0.3 * Math.abs(t.by); t.t = 0; this.p.yaw = now; this.p.aim(true); }
  /** He stays where he is. */
  halt(): void { if (!this.goes) return; this.goes = false; const q = this.p.motor.pos; this.p.dash(q.x, q.z, 0); }
  step(dt: number): void {
    const t = this.to; if (!this.goes) { if (t.t < t.span) { t.t += dt; this.p.yaw = t.from + t.by * soft(t.t / t.span); } return; }
    const m = this.p.motor, q = this.v.copy(m.pos).applyMatrix4(this.lane.into), l = this.way, n = l.length / 2 - 1; let d = Math.hypot(l[this.i * 2] - q.x, l[this.i * 2 + 1] - q.z); while (this.i < n && d < 0.42) { this.i++; d = Math.hypot(l[this.i * 2] - q.x, l[this.i * 2 + 1] - q.z); }
    let rest = d; for (let k = this.i; k < n; k++) rest += Math.hypot(l[k * 2 + 2] - l[k * 2], l[k * 2 + 3] - l[k * 2 + 1]); this.far = rest; this.stuck = m.speed < 0.12 ? this.stuck + dt : 0; if ((this.i === n && d <= m.stop + 0.02) || this.stuck > 1.5) { this.halt(); this.face(); return; }
    if ((this.again -= dt) > 0) return; this.again = 0.1; const w = this.v.set(l[this.i * 2], 0, l[this.i * 2 + 1]).applyMatrix4(this.lane.out); this.p.dash(w.x, w.z, (1.25 * d) / this.pace);
  }
}

/** What of the crowd's own numbers about somebody is needed here. */
interface Body { x: number; y: number; z: number; yaw: number; scale: number; gender: 'm' | 'f'; speed: number; umbrella: boolean; /** Metres to the side to which he wants to step for others, and how much slower he goes for them. */ dodge: number; slow: number }
/** One of the students. */
export class Student implements Doll {
  readonly at = new THREE.Matrix4(); readonly steps = false; far = 0; readonly a: Body; private way: readonly number[] = []; private i = 0; private pace = 1.3; private goes = false; private v = new THREE.Vector3(); private s = new THREE.Vector3(); private q = new THREE.Quaternion(); private yaw = 0; private t = 0; private idle = 0; private tries = 0;
  constructor(readonly actor: Actor, private lane: Lane) { this.a = (actor as unknown as { a: Body }).a; this.yaw = this.a.yaw; this.turned = lane.heading - Math.PI + this.yaw; }
  get build(): 'm' | 'f' { return this.a.gender; }
  /** Against somebody of ordinary size. */ get size(): number { return this.a.scale; }
  read(): void { const a = this.a; this.at.compose(this.v.set(a.x, a.y, a.z), this.q.setFromAxisAngle(UP, a.yaw), this.s.setScalar(a.scale)).premultiply(this.lane.into); }
  hand(side: 'left' | 'right', out: THREE.Matrix4): THREE.Matrix4 { return bare(this.actor.hand(side, out).premultiply(this.lane.into)); }
  use(h: Handling | null): void { this.actor.use?.(h); }
  world(p: THREE.Vector3): THREE.Vector3 { return p.applyMatrix4(this.lane.out); }
  get speed(): number { return this.a.speed; }
  get there(): boolean { return !this.goes && this.a.speed < 0.05 && (Math.abs(wrap(this.a.yaw - this.yaw)) < 0.16 || this.t > 2.5); }
  private degrees(turn: number): number { return ((this.lane.heading - turn) * 180) / Math.PI; }
  walk(way: readonly number[], turn: number, pace = 1.3): void { this.stare(null); this.way = way; this.i = 0; this.pace = pace; this.turned = turn; this.goes = true; this.t = this.idle = this.tries = 0; this.send(); } private turned = 0;
  /** What he turns to while he only stands there. null: he keeps to where he was told to face, though whoever says something turns to the visitor by himself (src/play/talk.ts). */
  stare(at: THREE.Vector3 | 'player' | null): void { this.stares = at !== null; this.actor.face(at); } private stares = false; private keep = 0;
  turn(turn: number): void { this.stare(null); this.turned = turn; this.t = 0; this.yaw = Math.PI - this.lane.heading + turn; const a = this.a; if (!this.goes) void this.actor.goTo(a.x, a.z, { heading: this.degrees(turn) }); }
  /** To the next corner. People of the crowd stop a hand's breadth short of where they are sent, so the last one is that much farther. */
  private send(): void {
    const l = this.way, i = this.i * 2, last = i + 2 >= l.length, p = this.v.set(this.a.x, 0, this.a.z).applyMatrix4(this.lane.into), dx = l[i] - p.x, dz = l[i + 1] - p.z, d = Math.hypot(dx, dz) || 1, k = last && d > 0.3 ? 0.13 / d : 0; this.v.set(l[i] + dx * k, 0, l[i + 1] + dz * k).applyMatrix4(this.lane.out); this.yaw = Math.PI - this.lane.heading + this.turned; void this.actor.goTo(this.v.x, this.v.z, last ? { speed: this.pace, heading: this.degrees(this.turned) } : { speed: this.pace });
  }
  /** The players share a few square metres in front of the board, and their ways are laid so that nobody meets anybody: a student who stepped aside for the one at the slate, as people of the crowd do, came to stand beside the board and not before it. */
  step(dt: number): void {
    this.a.dodge = 0; this.a.slow = 1; this.t += dt; if (!this.goes) { if (!this.stares && (this.keep -= dt) < 0) { this.keep = 0.25; this.actor.face(null); void this.actor.goTo(this.a.x, this.a.z, { heading: this.degrees(this.turned) }); } return; } const l = this.way, n = l.length / 2 - 1, p = this.v.set(this.a.x, 0, this.a.z).applyMatrix4(this.lane.into), px = p.x, pz = p.z, d = Math.hypot(l[this.i * 2] - px, l[this.i * 2 + 1] - pz); let rest = d; for (let k = this.i; k < n; k++) rest += Math.hypot(l[k * 2 + 2] - l[k * 2], l[k * 2 + 3] - l[k * 2 + 1]); this.far = rest;
    if (this.i < n) { if (d < 0.8) { this.i++; this.send(); } } else if (this.a.speed < 0.06) { if (d < 0.3 || this.tries > 2) { this.goes = false; this.t = 0; } else if ((this.idle += dt) > 0.6) { this.idle = 0; this.tries++; this.send(); } }
  }
}
const UP = new THREE.Vector3(0, 1, 0);
