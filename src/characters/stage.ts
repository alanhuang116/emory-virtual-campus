import * as THREE from 'three';
import type { EnvironmentState } from '../core/types.ts';
import type { Actor, Handling, Move, MoveOptions, Role, Spot3 } from '../play/contracts.ts';
import { SEAT, type Agent, type Seat, type Sim } from './npc.ts';
import type { AnimSet } from './data.ts';
import type { Limbs, V3 } from './limbs.ts';
import { Moves, type Pinch } from './moves.ts';
import { turn, type Pose } from './pose.ts';
import { Mask, type Exact } from './poses.ts';
import { drive, heels } from './rider.ts';

/** People with a part in the game. The crowd owns the bodies; a Part decides where one of them goes, looks and what they do with their hands. */

const TAU = Math.PI * 2, clamp = (x: number, a: number, b: number) => (x < a ? a : x > b ? b : x), wrap = (a: number) => a - TAU * Math.round(a / TAU);
export const yawOf = (heading: number): number => Math.PI - (heading * Math.PI) / 180;
export const headingOf = (yaw: number): number => (((180 - (yaw * 180) / Math.PI) % 360) + 360) % 360;

/** A line of points to walk along, measured in metres from its start. */
export class Way {
  readonly at: Float32Array; readonly total: number; s = 0; x = 0; z = 0; private i = 0; private n: number;
  constructor(private p: Float32Array) { const n = (this.n = p.length >> 1); this.at = new Float32Array(n); for (let k = 1; k < n; k++) this.at[k] = this.at[k - 1] + Math.hypot(p[k * 2] - p[k * 2 - 2], p[k * 2 + 1] - p[k * 2 - 1]); this.total = this.at[n - 1] ?? 0; }
  /** Metres along the way of the point nearest to x, z, searched between two distances. */
  project(x: number, z: number, from = 0, to = this.total): number {
    let best = 1e18, bs = from; const p = this.p;
    for (let k = 0; k + 1 < this.n; k++) { if (this.at[k + 1] < from) continue; if (this.at[k] > to) break; const ax = p[k * 2], az = p[k * 2 + 1], ex = p[k * 2 + 2] - ax, ez = p[k * 2 + 3] - az, l2 = ex * ex + ez * ez, t = l2 > 0 ? clamp(((x - ax) * ex + (z - az) * ez) / l2, 0, 1) : 0, dx = ax + ex * t - x, dz = az + ez * t - z, d = dx * dx + dz * dz; if (d < best) { best = d; bs = this.at[k] + Math.sqrt(l2) * t; } }
    return clamp(bs, from, to);
  }
  /** Move the walker's own mark forward; it never goes back, so a way may cross itself. */
  advance(x: number, z: number): number { return (this.s = this.project(x, z, this.s, Math.min(this.total, this.s + 7))); }
  /** The point `s` metres along, left in x and z. */
  point(s: number): this { const p = this.p; s = clamp(s, 0, this.total); while (this.i > 0 && this.at[this.i] > s) this.i--; while (this.i + 2 < this.n && this.at[this.i + 1] < s) this.i++; const k = this.i, l = this.at[k + 1] - this.at[k], t = l > 0 ? (s - this.at[k]) / l : 0; this.x = p[k * 2] + (p[k * 2 + 2] - p[k * 2]) * t; this.z = p[k * 2 + 1] + (p[k * 2 + 3] - p[k * 2 + 1]) * t; return this; }
}

type Job =
  | { kind: 'go'; way: Way; speed: number; yaw: number | null; stuck: number; /** Metres that were left when they came closer last, and seconds since then. */ best: number; idle: number }
  | { kind: 'seat'; seat: Seat | null; phase: number; way: Way | null };

/** A seat that moves: top of the seat, heading in degrees; x and z of the floor's normal when it leans with the road; the seat of a car, on which one sits so many radians further back; how far below the cushion the floor is, and how far ahead of the hips the heels rest on it when one sits low, with the legs ahead. */
export interface Ride { x: number; y: number; z: number; heading: number; nx?: number; nz?: number; lie?: number; drop?: number; ahead?: number }
/** A steering wheel: its middle in the world, radius, how far its axis leans towards the driver, radians turned to the left. */
export interface Helm { x: number; y: number; z: number; rim: number; lean: number; turn: number }

export interface PartHost {
  sim: Sim; anim: AnimSet; /** A way for somebody on foot: straight when it is near and free, else along the footpaths. */ route(x0: number, z0: number, x1: number, z1: number): Float32Array;
  handOf(a: Agent, side: 'left' | 'right', out: THREE.Matrix4): THREE.Matrix4; headOf(a: Agent, out: THREE.Vector3): THREE.Vector3; letGo(p: Part): void;
}

export class Part implements Actor, Exact {
  alive = true; readonly position = new THREE.Vector3(); private job: Job | null = null; private done: ((ok: boolean) => void) | null = null; private look: 'player' | Spot3 | null = null; private yaw: number; private spoken = 0; private rest = 0; private settle = 0; private away = 0;
  /** Hands and body of the present gesture; made when the first one is asked for. */ private moves: Moves | null = null; private asked = 9; private eye = new THREE.Vector3();
  constructor(readonly id: string, readonly a: Agent, private host: PartHost, readonly role?: Role) { this.yaw = a.yaw; this.position.set(a.x, a.y, a.z); }
  get heading(): number { return headingOf(this.a.yaw); }
  head(out: THREE.Vector3): THREE.Vector3 { return this.host.headOf(this.a, out); }
  /** Carried along on a moving seat, and what was known of it in the last frame. */ private seat: Ride | null = null; private helm: Helm | null = null; private lx = 0; private ly = 0; private lz = 0; private lh = 0; private ldt = 0; private wheel = 0; /** How far they lean towards the wheel, so that the hands reach round it. */ private stoop = 0; private grips = new Float32Array(3); private ahead = new THREE.Vector3(); /** Just got off: whoever is let go now leaves with the vehicle. */ rode = false;
  /** Asking for the right hand means that there is something in it: the fingers close, and stay closed while somebody asks. */
  hand(side: 'left' | 'right', out: THREE.Matrix4): THREE.Matrix4 { if (side === 'right') { this.asked = 0; if (!this.moves) this.gestures(); } return this.host.handOf(this.a, side, out); }

  // ---- the pose, when it has to be exact ----------------------------------------------------------------------------------------------------------
  private gestures(): Moves { return (this.moves ??= new Moves(this.host.anim, this.a.gender)); }
  /** What the present gesture does to the face. */
  get mien(): Moves | null { return this.moves; }
  /** True while a gesture is going on or something is in the hand: the crowd then solves this body on the CPU. */
  get exact(): boolean { return this.helm !== null || this.lie > 0 || !!this.seat?.ahead || (this.moves !== null && !this.moves.idle); }
  /** The arms they talk with: whoever sits at a window has room on the other side only. */ free: Mask = Mask.Arms;
  private get lie(): number { return this.seat?.lie ?? 0; }
  get row(): number { return this.a.row; } get nod(): Float32Array { return this.gestures().head; }
  get keen(): number { return this.keener; } private keener = 0;
  body(p: Pose): void { const s = this.stoop, q = this.lie; if (q) { turn(p, 0, -q, 0); turn(p, 4, q * 0.45, 0); turn(p, 5, q * 0.45, 0); } if (this.helm) { turn(p, 1, s * 0.3, 0); turn(p, 2, s * 0.35, 0); turn(p, 3, s * 0.35, 0); turn(p, 4, -s * 0.5, 0); turn(p, 5, -s * 0.4, 0); } this.gestures().body(p, this.a.mode === 'sit' || this.a.mode === 'lawn' ? 1 : clamp((this.a.speed - 0.1) / 0.7, 0, 1), this.aim); }
  arms(p: Pose, l: Limbs): void { const q = this.seat; if (q?.ahead) heels(p, l, SEAT, (q.drop ?? SEAT) / this.a.scale, q.ahead, this.helm !== null); if (this.helm) this.stoop = clamp(this.stoop + drive(p, l, this.grips, this.helm.rim / this.a.scale, this.helm.lean, this.wheel) * 1.1, 0, 0.45); this.gestures().arms(p, l, this.aim); }
  /** A point of the world as this body sees it: left, up, forward from between the feet. */
  private aim = (w: Spot3, o: V3): void => { const a = this.a, c = Math.cos(a.yaw) / a.scale, n = Math.sin(a.yaw) / a.scale, x = w.x - a.x, z = w.z - a.z; o[0] = x * c - z * n; o[1] = (w.y - a.y) / a.scale; o[2] = x * n + z * c; };

  // ---- orders ---------------------------------------------------------------------------------------------------------------------------------
  private give(j: Job | null): Promise<boolean> {
    const was = this.done; this.done = null; this.job = j; was?.(false); if (!this.alive) return Promise.resolve(false); if (j && j.kind !== 'seat' && (this.a.mode === 'sit' || this.a.mode === 'lawn')) this.rise(); return new Promise((ok) => { this.done = ok; });
  }
  private finish(ok: boolean): void { const f = this.done; this.done = null; this.job = null; f?.(ok); }
  get voice(): 'f' | 'm' { return this.a.gender; }
  /** `level`: how loud the voice is that is really heard (src/audio/voices.ts); the lips go with it. */
  speak(seconds: number, level?: () => number): void { this.a.face.follow = level ?? null; this.spoken = this.a.talking = Math.max(0, seconds); this.away = 2; if (seconds > 0 && this.a.group) for (const m of this.a.group.members) if (m !== this.a) m.part ? m.part.hush() : (m.talking = 0); }   // one at a time
  private hush(): void { this.a.face.follow = null; this.spoken = Math.min(this.spoken, 0.15); this.a.talking = Math.min(this.a.talking, 0.15); }
  goTo(x: number, z: number, o: { speed?: number; heading?: number } = {}): Promise<boolean> {
    const a = this.a; this.rode = false; if (Math.hypot(x - a.x, z - a.z) < 0.3 && this.alive) { void this.give(null); if (o.heading !== undefined) this.yaw = yawOf(o.heading); return Promise.resolve(true); }
    return this.give({ kind: 'go', way: new Way(this.host.route(a.x, a.z, x, z)), speed: o.speed ?? a.pace, yaw: o.heading === undefined ? null : yawOf(o.heading), stuck: 0, best: 1e9, idle: 0 });
  }
  face(to: 'player' | Spot3 | null): void { this.look = to; if (to === null) this.yaw = this.a.yaw; }
  sit(seat: { x: number; y: number; z: number; heading: number } | 'lawn' | null): void {
    const a = this.a; if (seat === null) { this.job = null; if (a.mode === 'sit' || a.mode === 'lawn') this.rise(); return; } if (seat === 'lawn') { if (a.mode !== 'lawn') void this.give({ kind: 'seat', seat: null, phase: 0, way: null }); return; }
    const f = yawOf(seat.heading), d = this.host.sim.clips[a.gender].sitdown.travel[0] * a.scale, x = seat.x + Math.sin(f) * d, z = seat.z + Math.cos(f) * d; void this.give({ kind: 'seat', seat, phase: 0, way: Math.hypot(x - a.x, z - a.z) > 0.2 ? new Way(this.host.route(a.x, a.z, x, z)) : null });
  }
  /**
   * Sit on something that moves: `seat` is one live object, read in every frame; nobody walks, sits down or gets up. With `helm` both hands hold the wheel.
   * The vehicle moves after the crowd has been updated, so the place is carried on by one frame. null: standing where they are; `release()` then takes them away with the vehicle.
   */
  ride(seat: Ride | null, helm: Helm | null = null): void {
    const a = this.a, s = this.host.sim, c = s.clips[a.gender]; if (!this.alive || (seat === this.seat && helm === this.helm)) return; if (!seat) { this.seat = this.helm = null; a.carried = false; this.rode = true; a.mode = 'stand'; a.rising = false; s.snap(a, c.idle); a.ahead = 0; a.floor = s.world.floorHeight(a.x, a.z, a.y + 1); this.yaw = a.yaw; return; }
    void this.give(null); s.freeSeat(a); s.leave(a); if (!this.seat) { this.lx = seat.x; this.ly = seat.y; this.lz = seat.z; this.lh = seat.heading; this.ldt = 0; if (a.b.kind !== 'seat') s.snap(a, helm || s.rnd() < 0.5 ? c.sit : c.sit2); a.za = a.zb = 0; a.overOn = false; } a.sole = seat.drop && !seat.ahead ? SEAT * a.scale - seat.drop : 0; this.seat = seat; this.helm = helm; a.carried = true; a.mode = 'sit'; a.rising = false; a.speed = 0; this.carry(seat, 0);
  }
  private carry(q: Ride, dt: number): void {
    const a = this.a, k = this.ldt > 0 && dt > 0 ? Math.min(2, dt / this.ldt) : 0; let x = q.x - this.lx, y = q.y - this.ly, z = q.z - this.lz, h = q.heading - this.lh; h -= 360 * Math.round(h / 360); if (x * x + z * z > 9) x = y = z = h = 0;   // put down somewhere else
    const nx = (a.tiltX = q.nx ?? 0), nz = (a.tiltZ = q.nz ?? 0), ny = Math.sqrt(1 - nx * nx - nz * nz), low = SEAT * a.scale; a.x = q.x + x * k - nx * low; a.z = q.z + z * k - nz * low; a.y = a.floor = q.y + y * k - ny * low; a.yaw = wrap(yawOf(q.heading + h * k)); a.speed = 0; a.moved = true; this.lx = q.x; this.ly = q.y; this.lz = q.z; this.lh = q.heading; if (dt > 0) this.ldt = dt;
    const w = this.helm; if (w) { const f = yawOf(q.heading), c = Math.cos(f) / a.scale, n = Math.sin(f) / a.scale, dx = w.x - q.x, dy = w.y - q.y, dz = w.z - q.z, h = (nz * dx - nx * dz) / (1 + ny), ex = dx * ny - nx * dy + nz * h, ez = dz * ny - nz * dy - nx * h /* on a level road */, t = w.turn - 1.6 * Math.round(w.turn / 1.6); this.grips[0] = ex * c - ez * n; this.grips[1] = (dy * ny + nx * dx + nz * dz) / a.scale + SEAT; this.grips[2] = ex * n + ez * c; this.wheel += (t - this.wheel) * (1 - Math.exp(-9 * dt)); this.ahead.set(a.x + Math.sin(a.yaw) * 30, a.y + 0.6, a.z + Math.cos(a.yaw) * 30); }
  }
  /** `at` is read again in every frame. */
  move(m: Move, at?: Spot3, o: MoveOptions = {}): Promise<void> {
    if (!this.alive) return Promise.resolve(); const a = this.a, M = this.gestures(), p = this.host.sim.prop(a); M.busy.left = p === 'umbrella'; M.busy.right = p.startsWith('phone'); if (M.busy.right && m !== 'nod' && m !== 'shake' && m !== 'laugh') { a.overOn = false; M.busy.right = false; }
    let left = false; if (at) { this.aim(at, SPOT); left = SPOT[0] > 0.05; } return M.start(m, at ?? null, o, left);
  }
  use(h: Handling | null): void { if (h || this.moves) this.gestures().use(h); }
  release(): void { if (!this.alive) return; this.moves?.use(null); this.finish(false); this.moves?.drop(); this.alive = false; this.host.letGo(this); }
  private rise(): void { const a = this.a, s = this.host.sim; if (a.mode === 'lawn') { a.mode = 'stand'; s.play(a, s.clips[a.gender].idle, 0.9); return; } if (a.mode === 'sit' && !a.rising) { a.rising = true; a.goal = 1e6; a.b = a.b.kind === 'seat' ? a.b : s.clips[a.gender].sit; s.play(a, s.clips[a.gender].standup, 0.4, 0); a.queue = null; } }

  // ---- every frame ------------------------------------------------------------------------------------------------------------------------------
  /** Where the eyes want to be, or null for looking about. */
  watching(): Spot3 | null {
    const j = this.job, t = this.moves?.target; if (t) return t; if (this.helm && this.look === null && this.spoken <= 0) return this.ahead; if (j && j.kind !== 'seat' && this.spoken <= 0 && !(this.look !== null && this.look !== 'player')) return null;
    if (this.look === null) return this.spoken > 0 ? (this.away > -1.1 ? this.playerHead() : null) : null; if (this.look !== 'player') return this.look; return this.away > -0.9 || this.spoken <= 0 ? this.playerHead() : null;
  }
  /** In the middle of a gesture, or with something in the hand that is in the way. */
  private get busy(): boolean { return this.exact && !(this.trifle && this.moves?.free); }
  /** What is in the hand is no longer than a finger, and thumb and fingers lie on it like this: with a piece of chalk one shifts one's weight and looks about like anybody else. */ trifle: Pinch | null = null;
  private playerHead(): Spot3 { const s = this.host.sim; return this.eye.set(s.px, s.py + 1.6, s.pz); }

  think(dt: number, env: EnvironmentState): void {
    const a = this.a, s = this.host.sim, j = this.job; if (this.spoken > 0) { this.spoken -= dt; if ((this.away -= dt) < -1.1) this.away = 1.8 + s.rnd() * 3; }
    const M = this.moves; this.asked += dt; if (M) { M.small = this.trifle; if (!M.act) M.disc = this.asked < 0.25; M.advance(dt, this.spoken > 0); this.keener += ((M.target ? 1 : 0) - this.keener) * (1 - Math.exp(-6 * dt)); }
    if (this.seat) { this.carry(this.seat, dt); this.wait(dt); } else if (a.mode === 'sit' && a.rising) { const c = s.clips[a.gender]; if (a.b === c.standup && a.bt > 0.985) { const d = c.standup.travel[1] * a.scale; a.x += Math.sin(a.yaw) * d; a.z += Math.cos(a.yaw) * d; a.zb -= c.standup.travel[1]; a.rising = false; s.freeSeat(a); a.mode = 'stand'; a.ahead = 0; a.floor = s.world.floorHeight(a.x, a.z, a.y + 0.8); this.yaw = a.yaw; } }
    else if (!j) this.wait(dt); else if (j.kind === 'go') this.go(j, dt); else this.takeSeat(j, dt);
    this.position.set(a.x, a.y, a.z); void env;
  }
  private wait(dt: number): void {
    const a = this.a, s = this.host.sim, c = s.clips[a.gender]; if (a.mode === 'walk') a.mode = 'stand'; if (a.speed > 0) { s.steer(a, a.x + Math.sin(a.yaw), a.z + Math.cos(a.yaw), 0, dt); return; }
    if (a.mode === 'stand') {
      if (a.dist < 90 && (this.settle -= dt) < 0) { this.settle = 3; a.floor = s.world.floorHeight(a.x, a.z, Math.max(a.y, s.world.groundHeight(a.x, a.z)) + 1.2); } if (Math.abs(a.floor - a.y) > 0.002) a.y += (a.floor - a.y) * Math.min(1, dt * 8);
      const t = this.look === 'player' ? this.playerHead() : this.look, yaw = t && Math.hypot(t.x - a.x, t.z - a.z) > 0.3 ? Math.atan2(t.x - a.x, t.z - a.z) : this.yaw; if (s.turnTo(a, yaw, dt, this.helm || this.moves?.act ? 1.15 : t ? 0.5 : 0.12)) return; // only a gesture under way keeps the feet still: whoever holds a disc turns to whom he will throw it to
      const talk = a.b === c.talk || a.b === c.talk2; this.rest += dt; if (this.spoken > 0.5) { if (!talk && !this.busy) s.play(a, s.rnd() < 0.5 ? c.talk : c.talk2, 0.45, s.rnd() * 0.5); } else if (talk || a.b.kind === 'move') { s.play(a, this.look === 'player' ? (s.rnd() < 0.5 ? c.listen : c.listen2) : c.idle, 0.6); this.rest = 0; }
      else if (a.b.kind === 'once' && a.bt >= 0.999 && a.b !== c.listen && a.b !== c.listen2) s.play(a, c.idle, 0.6); else if (this.rest > 11 && !this.busy) { this.rest = s.rnd() * 4; const r = s.rnd(); s.play(a, this.look === 'player' ? (r < 0.5 ? c.listen : c.idle) : r < 0.3 ? c.look : r < 0.5 ? c.fidget : r < 0.7 ? c.wait : c.idle, 0.6); }
    } else if (this.spoken > 0.5 && !this.busy && !s.handsFull(a)) s.overlay(a, a.over === c.talk || a.over === c.talk2 ? a.over : s.rnd() < 0.5 ? c.talk : c.talk2, this.free); else if (!this.busy && (a.over === c.talk || a.over === c.talk2)) a.overOn = false;
  }
  /** Hands while walking and talking. */
  private chat(): void { const a = this.a, s = this.host.sim, c = s.clips[a.gender]; if (this.busy || a.over === c.umbrella) return; if (this.spoken > 0.5) { if (!a.overOn) s.overlay(a, s.rnd() < 0.5 ? c.talk : c.talk2, Mask.Arms); } else if (a.over === c.talk || a.over === c.talk2) a.overOn = false; }
  private along(w: Way, want: number, dt: number): number { const a = this.a, s = this.host.sim; a.mode = 'walk'; w.advance(a.x, a.z); w.point(w.s + 0.7 + a.speed * 0.55); const l = Math.hypot(w.x - a.x, w.z - a.z) || 1, nx = -(w.z - a.z) / l, nz = (w.x - a.x) / l; s.steer(a, w.x + nx * a.dodge, w.z + nz * a.dodge, want, dt); this.chat(); return w.total - w.s; }
  private go(j: Extract<Job, { kind: 'go' }>, dt: number): void {
    const a = this.a, w = j.way, end = w.point(w.total), left = Math.max(w.total - w.s, Math.hypot(end.x - a.x, end.z - a.z)), arrive = Math.sqrt(2 * (j.speed > 2.2 ? 3.2 : 1.6) * Math.max(0, left - 0.1)); this.along(w, Math.min(j.speed, arrive + 0.12), dt); j.stuck = a.speed < 0.1 ? j.stuck + dt : 0; if (left < j.best - 0.25) { j.best = left; j.idle = 0; } else j.idle += dt;
    if (left < 0.22 || (left < 0.7 && j.stuck > 0.5) || j.stuck > 9 || j.idle > (left < 1.5 ? 3 : 20)) { /* the last: somebody stands on the very spot, or something new is in the way */ if (j.yaw !== null) this.yaw = j.yaw; else this.yaw = a.yaw; this.finish(left < 1.5); }
  }
  private takeSeat(j: Extract<Job, { kind: 'seat' }>, dt: number): void {
    const a = this.a, s = this.host.sim, c = s.clips[a.gender]; if (a.mode === 'sit' && !a.rising && j.phase < 3 && a.seat !== j.seat) { this.rise(); return; }
    if (j.phase === 0) { if (j.way) { const left = this.along(j.way, Math.min(a.pace, Math.sqrt(2.4 * Math.max(0, j.way.total - j.way.s)) + 0.12), dt); if (left > 0.12) return; j.way = null; } if (a.speed > 0) { s.steer(a, a.x + Math.sin(a.yaw), a.z + Math.cos(a.yaw), 0, dt); return; } a.mode = 'stand'; j.phase = 1; }
    if (j.phase === 1) { if (j.seat && s.turnTo(a, yawOf(j.seat.heading), dt, 0.1)) return; if (a.b.kind === 'move' && !a.queue) s.play(a, c.idle, 0.3); if (a.mix < 1 || a.queue) return; j.phase = 2; if (!j.seat) { s.settle(a); a.mode = 'lawn'; s.play(a, c.lawn, 1.1); j.phase = 4; } }
    if (j.phase === 2 && j.seat) { const q = j.seat, d = c.sitdown.travel[0]; a.zb = d; a.x = q.x; a.z = q.z; a.y = a.floor = q.y - SEAT * a.scale; a.yaw = yawOf(q.heading); a.mode = 'sit'; s.takeSeat(a, q); a.mix = 1; a.queue = null; s.play(a, c.sitdown, 0.3, 0); j.phase = 3; }
    else if (j.phase === 3) { if (a.bt > 0.98 && a.b === c.sitdown) { s.play(a, s.rnd() < 0.5 ? c.sit : c.sit2, 0.6); j.phase = 4; } } else if (j.phase === 4) this.finish(true);
  }
}
const SPOT = new Float32Array(3);
