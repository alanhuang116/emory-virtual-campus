import type { PlayerState } from '../core/types.ts';
import type { Spot3 } from '../play/contracts.ts';
import { BONE_COUNT, type AnimSet, type Clip, type Gender } from './data.ts';
import { Feet, type Ground, type Stand } from './feet.ts';
import { Limbs, mul, rotate, type V3 } from './limbs.ts';
import { Moves } from './moves.ts';
import { blend, Pose, sample, Skeleton, turn } from './pose.ts';
import { Rider, type Bike, type Riding } from './rider.ts';

const clamp = (x: number, a: number, b: number) => (x < a ? a : x > b ? b : x);
const smooth = (a: number, b: number, x: number) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const damp = (a: number, b: number, k: number, dt: number) => a + (b - a) * (1 - Math.exp(-k * dt));

export interface MoveState {
  speed: number; grounded: boolean; verticalSpeed: number; mode: PlayerState['mode']; turnRate: number;
  /** Rise per metre in the direction of travel, smoothed; stairs are about ±0.5. */ grade?: number;
  /** Pulling oneself up a low wall: progress 0 … 1, height of the edge over the own feet now, metres from the middle of the body to the edge. */ climb?: { t: number; ledge: number; ahead: number } | null;
}
/** What the animator has to know about the place it stands in. All of it is read again on every call. */
export interface Place {
  stand: Stand; ground: Ground | null; /** A world point in the body's own frame. */ aim: (s: Spot3, o: V3) => void; /** The world's up in the body's own frame. */ up: V3;
  /** The place of the last call seen from the present one: how the object was moved in between. */ movedQ: ArrayLike<number>; movedT: V3;
}
export type Held = 'umbrella' | 'phone' | null;

/** Speeds between which one gait hands over to the next; inside its own range a gait only changes tempo. */
const GAITS: [string, number, number][] = [['walk', 0, 1.75], ['jog', 2.35, 2.65], ['run', 3.05, 4.1], ['sprint', 5.5, 99]];
/** Seconds that sitting down and getting up take; the height of the seat in the clips. */
const SIT_DOWN = 1.9, STAND_UP = 1.75, FADE = 0.35, SEAT = 0.46;
/** What people do while they wait: with nothing to look at, and while they look at something. The clips in AWAY turn the head far aside. */
const LOOSE = ['look', 'fidget', 'wait', 'look', 'stretch'], QUIET = ['fidget', 'stretch', 'fidget'], AWAY = new Set(['look', 'wait']);
const LEFT_ARM = Float32Array.from({ length: BONE_COUNT }, (_, b) => (b === 10 ? 0.6 : b > 10 && b < 20 ? 1 : 0)), RIGHT_ARM = Float32Array.from({ length: BONE_COUNT }, (_, b) => (b === 20 ? 0.6 : b > 20 && b < 30 ? 1 : 0));

interface Action { clip: Clip; t: number; rate: number; w: number; fadeIn: number; fadeOut: number; peak: number; end: number }
type Stage = 'foot' | 'sit' | 'lawn' | 'ride';

/**
 * Turns the controller's speed into body motion.  Gait cycles are blended by speed and advanced by distance (phase = metres / stride),
 * so a planted foot stays where it is whatever the speed.  On top: seats, the lawn, a bicycle, low walls, gestures, and feet that find the ground.
 */
export class PlayerAnimator {
  readonly skeleton: Skeleton; readonly limbs: Limbs; readonly moves: Moves; readonly rider: Rider; onFoot: ((left: boolean) => void) | null = null;
  /** Where to look, radians from straight ahead (left and down positive); eased. */
  lookYaw = 0; lookPitch = 0;
  /** Whole-body lean for the owner to apply: rotation about x (forward) and z (to the right, into the turn). */
  leanPitch = 0; leanRoll = 0;
  /** Metres to raise the whole body (after leaning it) so that the soles meet the ground. */
  lift = 0;
  /** Seconds the present line still takes: keeps a pointing arm up and the lips moving. */
  talking = 0; /** An umbrella in the left hand, a phone in the right one. */ held: Held = null;
  bike: Bike | null = null; riding: Riding = { crank: 0, lean: 0, steer: 0, coasting: true };
  private out = new Pose(); private a = new Pose(); private b = new Pose(); private from = new Pose(); private keep = 0; private gaits: { clip: Clip; lo: number; hi: number }[]; private idle: Clip; private feet = new Feet();
  private v = 0; private phase = 0.25; private startLeft = false; private wasMoving = false; private idleT = 0; private rest = 0; private nextVariation = 7; private act: Action | null = null;
  private air = 0; private airTime = 0; private vy = 0; private leap = 0; private stage: Stage = 'foot'; private stageT = 0; private rise: { clip: Clip; t: number; rate: number; z: number; w: number } | null = null; private climbW = 0; private hill = 0; private heldW = 0; private heldIs: Held = null;
  private step = 0; private keen = 0; private acc = 0; private lean = 0; private look = [0, 0]; private blinkT = 2; private blinkP = 0; private eye = [0, 0]; private eyeT = 1; private aimed = new Float32Array(3);
  /** Bone, distance forward of the joint, height over the ground at rest. */
  private soles: [number, number, number][];
  private readonly B: Record<string, number> = {}; private seed = 1234567;

  constructor(private anim: AnimSet, private g: Gender) {
    this.skeleton = new Skeleton(anim, g); this.limbs = new Limbs(anim, g, this.skeleton); this.moves = new Moves(anim, g); this.rider = new Rider(this.limbs); this.idle = anim.clip(g, 'idle'); this.gaits = GAITS.map(([n, lo, hi]) => ({ clip: anim.clip(g, n), lo, hi }));
    for (let i = 0; i < BONE_COUNT; i++) this.B[anim.bones[i]] = i;
    this.soles = ['L', 'R'].flatMap((f): [number, number, number][] => [[this.B[f + ' Foot'], -0.05, 0], [this.B[f + ' Toe'], 0, 0], [this.B[f + ' Toe'], 0.06, 0.006]]);
  }
  /** Where to stand before sitting down, and where one stands after getting up: metres in front of the seat. */
  get sitTravel(): { down: number; up: number } { return { down: this.anim.clip(this.g, 'sitdown').travel[0], up: this.anim.clip(this.g, 'standup').travel[1] }; }
  /** Blending two gaits, and leaning, can leave the soles a little under or over the ground: how far to lift the whole body so they touch. While running only sinking is corrected. */
  private level(walking: number): number {
    const { D, P, J } = this.skeleton, sp = Math.sin(this.leanPitch), cp = Math.cos(this.leanPitch), sr = Math.sin(this.leanRoll), cr = Math.cos(this.leanRoll); let low = 1;
    for (const [b, z, up] of this.soles) {   // D is a rotation (quaternion), P the joint: only the parts of the product that are needed
      const x = D[b * 4], y = D[b * 4 + 1], q = D[b * 4 + 2], w = D[b * 4 + 3], oy = up - J[b * 3 + 1], X = P[b * 3] + 2 * (x * y - q * w) * oy + 2 * (x * q + y * w) * z, Y = P[b * 3 + 1] + (1 - 2 * (x * x + q * q)) * oy + 2 * (y * q - x * w) * z, Z = P[b * 3 + 2] + 2 * (y * q + x * w) * oy + (1 - 2 * (x * x + y * y)) * z;
      low = Math.min(low, (X * sr + Y * cr) * cp - Z * sp);
    }
    return low < 0 ? -low : -low * walking;
  }
  private rnd(): number { this.seed = (Math.imul(this.seed, 1103515245) + 12345) & 0x7fffffff; return this.seed / 0x7fffffff; }
  play(name: string, o: { rate?: number; fadeIn?: number; fadeOut?: number; peak?: number; from?: number; to?: number } = {}): void {
    const c = this.anim.clip(this.g, name); this.act = { clip: c, t: o.from ?? 0, rate: o.rate ?? 1, w: 0, fadeIn: o.fadeIn ?? 0.35, fadeOut: o.fadeOut ?? 0.45, peak: o.peak ?? 1, end: o.to ?? c.duration };
  }
  get playing(): string | null { return this.act?.clip.name ?? null; }

  /** The pose just shown becomes the old one that fades out, lean included, at its place in the world. */
  private capture(): void {
    const f = this.from, o = this.out; f.copy(o); const p = this.leanPitch / 2, r = this.leanRoll / 2, q = [Math.sin(p) * Math.cos(r), -Math.sin(p) * Math.sin(r), Math.cos(p) * Math.sin(r), Math.cos(p) * Math.cos(r)]; mul(q, 0, o.q, 0, f.q, 0); rotate(q, 0, o.root, f.root); f.root[1] += this.lift; this.keep = 1;
  }
  private relocate(q: ArrayLike<number>, t: V3): void {
    const f = this.from; if (Math.hypot(t[0], t[1], t[2]) > 3) { this.keep = 0; return; } mul(q, 0, f.q.slice(0, 4), 0, f.q, 0); rotate(q, 0, f.root, f.root); for (let k = 0; k < 3; k++) f.root[k] += t[k];
  }

  update(dt: number, s: MoveState, at: Place): void {
    const g = this.gaits, C = this.anim, G = this.g, want: Stage = s.mode === 'sit' ? 'sit' : s.mode === 'lawn' ? 'lawn' : s.mode === 'ride' && this.bike ? 'ride' : 'foot', onFoot = want === 'foot';
    if (want !== this.stage) {
      const was = this.stage, sat = this.stageT; if (dt > 0) this.capture(); this.stage = want; this.stageT = 0; this.act = null; this.rise = null; if (want === 'ride') this.rider.begin(s.speed);
      if (onFoot && was === 'sit' && sat > SIT_DOWN * 0.7) { const c = C.clip(G, 'standup'); this.rise = { clip: c, t: 0, rate: c.duration / STAND_UP, z: -c.travel[1], w: 1 }; } else if (onFoot && was === 'lawn' && sat > 0.8) this.rise = { clip: C.clip(G, 'rise'), t: 0, rate: 0.8, z: 0, w: 1 };
    }
    if (this.keep > 0) this.relocate(at.movedQ, at.movedT); this.stageT += dt;
    const moving = s.speed > 0.12 && s.grounded && onFoot, dv = dt > 0 ? (s.speed - this.v) / dt : 0, speed = onFoot ? s.speed : 0; this.v = damp(this.v, speed, 12, dt); if (this.v < 0.01 && speed === 0) this.v = 0;

    // --- ground locomotion: which gaits, how long a stride ---
    const v = this.v; let i = 0; while (i < g.length - 1 && v > g[i].hi) { if (v < g[i + 1].lo) break; i++; }
    this.hill = damp(this.hill, onFoot && moving ? clamp(s.grade ?? 0, -0.7, 0.7) : 0, 5, dt); const short = 1 - 0.18 * Math.abs(this.hill) / 0.6;   // shorter steps on hills and stairs
    const mix = i < g.length - 1 && v > g[i].hi ? (v - g[i].hi) / (g[i + 1].lo - g[i].hi) : 0, len = (k: number) => g[k].clip.speed * g[k].clip.duration;
    if (moving && !this.wasMoving && this.step < 0.2) { this.phase = this.startLeft ? 0.2 : 0.7; this.startLeft = !this.startLeft; } this.wasMoving = moving;
    const amp = smooth(0, 0.95, v), stride = (len(i) * (1 - mix) + (mix > 0 ? len(i + 1) * mix : 0)) * Math.max(amp, 0.25) * short;
    // Turning on the spot: small steps, driven by the angle turned.
    const pivot = moving || !onFoot ? 0 : clamp(Math.abs(s.turnRate) / 3.5, 0, 1); this.step = damp(this.step, pivot > 0.12 ? 0.42 * pivot : 0, 9, dt); const w = Math.max(amp * short, this.step), before = this.phase;
    this.phase += (speed * dt) / stride + (moving || !onFoot ? 0 : (Math.abs(s.turnRate) * dt) / 2.6); if (this.onFoot && s.grounded && w > 0.35) { if (Math.floor(this.phase) > Math.floor(before)) this.onFoot(true); else if (before % 1 < 0.5 && this.phase % 1 >= 0.5) this.onFoot(false); } this.phase %= 1;
    this.idleT = (this.idleT + dt) % this.idle.duration; sample(C, this.idle, this.idleT, this.out, true);
    if (w > 0.002) { sample(C, g[i].clip, this.phase, this.a); if (mix > 0) blend(this.a, sample(C, g[i + 1].clip, this.phase, this.b), mix); blend(this.out, this.a, w); }

    // --- small things people do when they stand around ---
    const seen = Math.abs(this.lookYaw) + Math.abs(this.lookPitch) > 0.004 || !!this.moves.target; this.keen = damp(this.keen, seen ? 1 : 0, seen ? 5 : 2, dt); if (seen && this.act && AWAY.has(this.act.clip.name) && this.act.end > this.act.t) { this.act.end = this.act.t; this.act.fadeOut = 0.5; }
    if (moving || !s.grounded || !onFoot || this.rise || this.moves.act || Math.abs(s.turnRate) > 0.4) { this.rest = 0; if (this.act && (this.act.clip.name !== 'land' || moving) && this.act.fadeOut > 0.2) { this.act.end = Math.min(this.act.end, this.act.t); this.act.fadeOut = 0.18; } }
    else if ((this.rest += dt) > this.nextVariation && !this.act && !this.held) { const o = seen ? QUIET : LOOSE; this.play(o[Math.floor(this.rnd() * o.length)]); this.rest = 0; this.nextVariation = 9 + this.rnd() * 12; }

    // --- in the air ---
    if (!s.grounded && onFoot && !s.climb) { this.airTime += dt; this.vy = s.verticalSpeed; this.air = damp(this.air, 1, 20, dt); if (this.airTime < 0.1) this.leap = smooth(1.6, 3.2, s.speed); }
    else if (this.air > 0) {
      if (this.airTime > 0.14 && onFoot && !s.climb) { const hard = clamp((-this.vy - 4) / 6, 0, 1); if (hard > 0.75 && v < 1.5) this.play('landhard', { fadeIn: 0.04, fadeOut: 0.3, rate: 1.25, from: 0.08 }); else this.play('land', { fadeIn: 0.05, fadeOut: v > 1 ? 0.22 : 0.28, rate: v > 1 ? 1.7 : 1.2, peak: v > 1 ? 0.35 + 0.3 * hard : 0.85 }); }
      this.airTime = 0; this.air = damp(this.air, 0, 16, dt); if (this.air < 0.01) this.air = 0;
    }
    const act = this.act;
    if (act) {   // one-shots over the whole body
      act.t += dt * act.rate; const left = (act.end - act.t) / act.rate; act.w = left <= 0 ? act.w - dt / act.fadeOut : left < act.fadeOut ? Math.min(act.w, Math.max(0, left / act.fadeOut)) : Math.min(1, act.w + dt / act.fadeIn);
      if (act.w <= 0 && act.t > 0.05) this.act = null; else blend(this.out, sample(C, act.clip, act.t, this.a, true), smooth(0, 1, act.w) * act.peak);
    }
    if (this.air > 0) {
      const p = clamp((4.85 - this.vy) / 9.7, 0, 1); sample(C, C.clip(G, 'jump'), 0.05 + p * 0.93, this.a);
      if (this.leap > 0.01) blend(this.a, sample(C, C.clip(G, 'leap'), p, this.b), this.leap * 0.85); const f = smooth(5.5, 9, -this.vy); if (f > 0) blend(this.a, sample(C, C.clip(G, 'fall'), this.airTime * 0.35, this.b), f); blend(this.out, this.a, this.air);
    }

    // --- getting up, sitting, the lawn, the bicycle ---
    const r = this.rise; if (r) { r.t += dt * r.rate; if (moving) r.w -= dt / 0.35; else if (r.t > r.clip.duration - 0.3 * r.rate) r.w = Math.min(r.w, Math.max(0, (r.clip.duration - r.t) / (0.3 * r.rate))); if (r.w <= 0) this.rise = null; else { sample(C, r.clip, r.t, this.a, true); this.a.root[2] += r.z; blend(this.out, this.a, smooth(0, 1, r.w)); } }
    if (this.stage === 'sit') { const d = C.clip(G, 'sitdown'), t = (this.stageT * d.duration) / SIT_DOWN, k = smooth(d.duration * 0.78, d.duration, t); sample(C, d, t, this.out, true); if (k > 0) blend(this.out, sample(C, C.clip(G, 'sit'), Math.abs(((((this.stageT - SIT_DOWN) / 36 + 1) % 2) + 2) % 2 - 1), this.b), k); this.out.root[1] -= SEAT; }
    else if (this.stage === 'lawn') { const d = C.clip(G, 'rise'), t = this.stageT * 0.85, k = smooth(d.duration - 0.4, d.duration + 0.25, t); if (k < 1) sample(C, d, d.duration - t, this.out, true); if (k > 0) { sample(C, C.clip(G, 'lawn'), this.stageT, this.a, true); if (k >= 1) this.out.copy(this.a); else blend(this.out, this.a, k); } }
    else if (this.stage === 'ride' && this.bike) { this.rider.advance(dt, s.speed, this.riding); this.rider.pose(this.out, this.bike, this.riding, at.up); }
    if (s.climb || this.climbW > 0) { this.climbW = s.climb ? Math.min(1, this.climbW + dt / 0.12) : Math.max(0, this.climbW - dt / 0.25); if (s.climb) this.hoist(s.climb); }

    // --- what the hands hold and do ---
    if (this.held !== this.heldIs) { this.heldW -= dt / 0.3; if (this.heldW <= 0) { this.heldW = 0; this.heldIs = this.held; } } else if (this.held && this.heldW < 1) this.heldW = Math.min(1, this.heldW + dt / 0.35);
    if (this.heldIs && this.heldW > 0 && this.stage !== 'ride') { const c = C.clip(G, this.heldIs === 'umbrella' ? 'umbrella' : 'text'); blend(this.out, sample(C, c, Math.abs((((this.idleT / c.duration + 1) % 2) + 2) % 2 - 1), this.a), smooth(0, 1, this.heldW), this.heldIs === 'umbrella' ? LEFT_ARM : RIGHT_ARM); }
    const M = this.moves; M.busy.left = this.held === 'umbrella' || this.stage === 'ride'; M.busy.right = this.held === 'phone' || (this.stage === 'ride' && s.speed > 0.4); this.talking = Math.max(0, this.talking - dt); M.advance(dt, this.talking > 0); const hands = !M.idle && this.climbW <= 0; if (hands) M.body(this.out, this.stage === 'foot' ? Math.min(1, w * 1.4) : 1, at.aim);

    // --- lean, gaze, blinking ---
    this.acc = damp(this.acc, onFoot ? clamp(dv, -25, 25) : 0, 7, dt); this.lean = damp(this.lean, onFoot ? clamp(this.acc * 0.012, -0.1, 0.13) * (s.grounded ? 1 : 0.3) : 0, 9, dt); this.leanPitch = this.lean * 0.4; this.leanRoll = damp(this.leanRoll, onFoot ? clamp(s.turnRate * v * 0.028, -0.17, 0.17) : 0, 7, dt);
    let ly = this.lookYaw, lp = this.lookPitch, quick = 6; const eyes = M.target; if (eyes) { const o = this.aimed; at.aim(eyes, o); ly = Math.atan2(o[0], o[2]); lp = Math.atan2(1.55 - o[1], Math.max(0.5, Math.hypot(o[0], o[2]))); quick = 9; } const ty = clamp(ly - (moving ? s.turnRate * 0.12 : s.turnRate * 0.08), -1.25, 1.25);
    this.look[0] = damp(this.look[0], ty, quick, dt); this.look[1] = damp(this.look[1], clamp(lp, -0.6, 0.65), quick, dt);
    if ((this.eyeT -= dt) < 0) { this.eyeT = 0.6 + this.rnd() * 2.4; this.eye[0] = (this.rnd() - 0.5) * 0.24; this.eye[1] = (this.rnd() - 0.5) * 0.1; }
    if ((this.blinkT -= dt) < 0) { this.blinkT = 1.8 + this.rnd() * 4.5; this.blinkP = 1; } if (this.blinkP > 0) this.blinkP = Math.max(0, this.blinkP - dt / 0.17);
    const [yaw, pitch] = this.look, B = this.B, o = this.out, lid = this.blinkP > 0 ? Math.sin(Math.PI * this.blinkP) : 0, bend = this.lean * 0.6 + (this.hill > 0 ? this.hill * 0.26 : this.hill * 0.1); if (this.keep > 0) { blend(o, this.from, smooth(0, 1, this.keep)); this.keep = Math.max(0, this.keep - dt / FADE); }
    let by = 0, bp = 0; if (this.keen > 0.01) { this.skeleton.solve(o); const D = this.skeleton.D, h = B.Head * 4, x = D[h], y = D[h + 1], z = D[h + 2], w = D[h + 3], fx = 2 * (x * z + y * w), fy = 2 * (y * z - x * w), fz = 1 - 2 * (x * x + y * y); by = clamp(Math.atan2(fx, fz), -1.6, 1.6) * this.keen; bp = clamp(Math.atan2(-fy, Math.hypot(fx, fz)), -0.6, 0.6) * this.keen; }
    turn(o, B.Spine1, bend, 0); turn(o, B.Spine2, pitch * 0.1, yaw * 0.12); turn(o, B.Neck, pitch * 0.35 - bp * 0.4 - bend * 0.5 + M.head[1] * 0.4, yaw * 0.36 - by * 0.45 + M.head[0] * 0.4, M.head[2] * 0.4); turn(o, B.Head, pitch * 0.5 - bp * 0.6 + M.head[1] * 0.6, yaw * 0.44 - by * 0.55 + M.head[0] * 0.6, M.head[2] * 0.6);
    const ex = this.eye[0] + clamp((ty - yaw) * 0.5, -0.45, 0.45), ep = this.eye[1]; turn(o, B.Jaw, M.open * 0.2, 0); turn(o, B.LEye, ep, ex); turn(o, B.REye, ep, ex); turn(o, B.Lid, lid * this.anim.blink + ep * 0.5 + 0.03, 0); this.skeleton.solve(o);
    if (hands) M.arms(o, this.limbs, at.aim); const on = onFoot && s.grounded && !s.climb ? 1 : 0; if (at.ground) this.feet.apply(o, this.limbs, at.stand, at.ground, on, s.speed, dt); this.lift = on ? this.level(i === 0 ? 1 - mix : 0) * (1 - this.air) * (this.rise ? 1 - this.rise.w : 1) : 0;
  }

  /** Up a low wall: hands on the edge, the body follows, one foot up, stand. The clip gives the shapes, the edge the places. */
  private hoist(c: { t: number; ledge: number; ahead: number }): void {
    const C = this.anim, k = C.clip(this.g, 'climb'), t = clamp(c.t, 0, 1), p = this.a, w = this.climbW * (1 - smooth(0.82, 1, t)); sample(C, k, 0.12 + 0.72 * smooth(0.05, 0.95, t), p); const hip = this.skeleton.J[1], lowT = smooth(0, 0.18, t) * (1 - smooth(0.2, 0.42, t)), over = smooth(0.35, 0.75, t);
    p.root[0] = 0; p.root[1] = hip * (0.96 - 0.14 * lowT) - 0.34 * smooth(0.35, 0.6, t) * (1 - smooth(0.68, 0.98, t)); p.root[2] = 0.02 + 0.1 * over * (1 - smooth(0.8, 1, t)); blend(this.out, p, w); this.skeleton.solve(this.out); const l = this.limbs, o = this.out, hold = smooth(0.02, 0.16, t) * (1 - smooth(0.6, 0.78, t)) * this.climbW;
    for (const side of ['left', 'right'] as const) { const q = side === 'left' ? 1 : -1; l.place(o, side, [q * 0.21, c.ledge + 0.03, c.ahead + 0.07], [q * -0.15, 0, 1], [0, -1, 0], hold, [q * 0.8, 0.4, -1], 0.6); l.grip(o, side, 0.2, 0.15, 0.2, hold); }
    const up = smooth(0.38, 0.6, t) * (1 - smooth(0.86, 1, t)) * this.climbW, f = l.leg.right.c * 3, J = this.skeleton.J; l.step(o, 'right', -0.12, c.ledge + J[f + 1], c.ahead + 0.12, up, [-0.35, 0.3, 1], 0.7); const d = smooth(0.6, 0.85, t) * (1 - smooth(0.9, 1, t)) * this.climbW; l.step(o, 'left', 0.1, c.ledge + J[f + 1], c.ahead + 0.05, d, [0.35, 0.3, 1], 0.7);
  }
}
