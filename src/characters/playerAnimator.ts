import { Face, MIENS } from './face.ts';
import type { PlayerState } from '../core/types.ts';
import type { Spot3 } from '../play/contracts.ts';
import { Brolly } from './brolly.ts';
import { BONE_COUNT, type AnimSet, type Clip, type Gender } from './data.ts';
import { Feet, SHOE, type Ground, type Moved, type Sole, type Stand } from './feet.ts';
import { Gait } from './gait.ts';
import { Hop, type Trunk } from './hop.ts';
import { Limbs, mul, rotate, type V3 } from './limbs.ts';
import { Moves } from './moves.ts';
import { blend, Pose, sample, Skeleton, turn } from './pose.ts';
import { Rider, type Bike, type Riding } from './rider.ts';

const clamp = (x: number, a: number, b: number) => (x < a ? a : x > b ? b : x);
const smooth = (a: number, b: number, x: number) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const damp = (a: number, b: number, k: number, dt: number) => a + (b - a) * (1 - Math.exp(-k * dt));

export interface MoveState {
  speed: number; grounded: boolean; verticalSpeed: number; mode: PlayerState['mode']; turnRate: number;
  /** Rise per metre in the direction of travel, smoothed; stairs are about ±0.5. */ grade?: number; /** The share of the speed he would have on the flat that the hill or the stairs leave him. */ ease?: number;
  /** Metres per second he is asked for (0: he comes to a stand); metres he still goes until he stands, if he stops from now on. */ wish?: number; stop?: number; /** Metres he will go in the next t seconds. */ later?: (t: number) => number; /** m/s² along his way and to the right of it. */ along?: number; across?: number;
  /** A jump: seconds until he leaves the ground, 0 when he does not mean to, and how long that takes in all; in the air the seconds until he stands again, and how far something on his way reaches higher than his stretched feet. */ load?: number; loads?: number; left?: number; under?: number;
  /** Pulling oneself up a low wall: progress 0 … 1, height of the edge over the own feet now, metres from the middle of the body to the edge. */ climb?: { t: number; ledge: number; ahead: number } | null;
}
/** What the animator has to know about the place it stands in. All of it is read again on every call. */
export interface Place {
  stand: Stand; ground: Ground | null; /** A world point in the body's own frame. */ aim: (s: Spot3, o: V3) => void; /** The world's up in the body's own frame. */ up: V3;
  /** The place of the last call seen from the present one: how the object was moved in between. */ movedQ: ArrayLike<number>; movedT: V3;
}
export type Held = 'phone' | null;

/** Seconds that sitting down and getting up take; the height of the seat in the clips. */
const SIT_DOWN = 1.9, STAND_UP = 1.75, FADE = 0.35, SEAT = 0.46;
/** What people do while they wait: with nothing to look at, and while they look at something. The clips in AWAY turn the head far aside. */
const LOOSE = ['look', 'fidget', 'wait', 'look', 'stretch'], QUIET = ['fidget', 'stretch', 'fidget'], AWAY = new Set(['look', 'wait']);
const LEFT_ARM = Float32Array.from({ length: BONE_COUNT }, (_, b) => (b === 10 ? 0.6 : b > 10 && b < 20 ? 1 : 0)), RIGHT_ARM = Float32Array.from({ length: BONE_COUNT }, (_, b) => (b === 20 ? 0.6 : b > 20 && b < 30 ? 1 : 0)), LEFT_FIST = Float32Array.from({ length: BONE_COUNT }, (_, b) => (b > 13 && b < 20 ? 1 : 0)), ARMS = LEFT_ARM.map((w, b) => Math.max(w, RIGHT_ARM[b]));

interface Action { clip: Clip; t: number; rate: number; w: number; fadeIn: number; fadeOut: number; peak: number; end: number; /** The weight on the arms: when he sets off in the middle of a stretch the legs go at once, and the arms come down behind them. */ arms: number }
type Stage = 'foot' | 'sit' | 'lawn' | 'ride';

/**
 * Turns the controller's speed into body motion.  The stride comes from measured walkers and runners (`Gait`), the feet stay where they are put (`Feet`).
 * On top: seats, the lawn, a bicycle, low walls and gestures.
 */
export class PlayerAnimator {
  readonly skeleton: Skeleton; readonly limbs: Limbs; readonly moves: Moves; readonly rider: Rider; /** In his left hand, or in his pocket. */ readonly brolly: Brolly; onFoot: ((left: boolean) => void) | null = null;
  /** Where to look, radians from straight ahead (left and down positive); eased. */
  lookYaw = 0; lookPitch = 0;
  /** The whole body leans about the ground under it, radians: forward, and to the right. It is part of the pose. */
  leanPitch = 0; leanRoll = 0;
  /** Seconds the present line still takes: keeps a pointing arm up and the lips moving. */
  talking = 0; /** A phone in the right hand. */ held: Held = null;
  /** How much of each shape is in the face, and what they do to this jaw. */ readonly mien = new Float32Array(MIENS); jaws: readonly number[] | undefined; readonly face = new Face(); private said = 0;
  bike: Bike | null = null; riding: Riding = { crank: 0, lean: 0, steer: 0, coasting: true };
  private out = new Pose(); private a = new Pose(); private b = new Pose(); private from = new Pose(); private keep = 0; readonly gait: Gait; private idle: Clip; private feet = new Feet(); private moved: Moved = { yaw: 0, x: 0, z: 0 }; private tilt = new Float32Array([0, 0, 0, 1]); private dir = 0; private twist = 0; private sole = 0; private soleAt = NaN;
  private v = 0; private idleT = 0; private rest = 0; private nextVariation = 7; private act: Action | null = null;
  private readonly hop = new Hop(); private readonly trunk: Trunk; private leapt = { load: 0, loads: 0, left: 0, vy: 0, under: 0 }; private stage: Stage = 'foot'; private stageT = 0; private rise: { clip: Clip; t: number; rate: number; z: number; w: number } | null = null; private climbW = 0; private hill = 0; private heldW = 0; private heldIs: Held = null;
  private keen = 0; private look = [0, 0]; private blinkT = 2; private blinkP = 0; private eye = [0, 0]; private eyeT = 1; private aimed = new Float32Array(3);
  private readonly B: Record<string, number> = {}; private seed = 1234567;

  constructor(private anim: AnimSet, private g: Gender, long = false) {
    this.skeleton = new Skeleton(anim, g); this.limbs = new Limbs(anim, g, this.skeleton); this.moves = new Moves(anim, g); this.rider = new Rider(this.limbs); this.brolly = new Brolly(anim, g, this.limbs); this.idle = anim.clip(g, 'idle'); this.gait = new Gait(anim, g, long);
    for (let i = 0; i < BONE_COUNT; i++) this.B[anim.bones[i]] = i; const B = this.B; this.trunk = { spine: [B.Spine, B.Spine1, B.Spine2], neck: B.Neck, head: B.Head, toes: [B['L Toe'], B['R Toe']] }; this.feet.stepped = (left) => this.onFoot?.(left);
  }
  /** Told where every sole comes down and when it leaves the ground (src/world/prints.ts). */
  set onSole(cb: ((s: Sole, on: boolean) => void) | null) { this.feet.print = cb; }
  /** Where to stand before sitting down, and where one stands after getting up: metres in front of the seat. */
  get sitTravel(): { down: number; up: number } { return { down: this.anim.clip(this.g, 'sitdown').travel[0], up: this.anim.clip(this.g, 'standup').travel[1] }; }
  private rnd(): number { this.seed = (Math.imul(this.seed, 1103515245) + 12345) & 0x7fffffff; return this.seed / 0x7fffffff; }
  play(name: string, o: { rate?: number; fadeIn?: number; fadeOut?: number; peak?: number; from?: number; to?: number } = {}): void {
    const c = this.anim.clip(this.g, name); this.act = { clip: c, t: o.from ?? 0, rate: o.rate ?? 1, w: 0, fadeIn: o.fadeIn ?? 0.35, fadeOut: o.fadeOut ?? 0.45, peak: o.peak ?? 1, end: o.to ?? c.duration, arms: 0 };
  }
  get playing(): string | null { return this.act?.clip.name ?? null; }

  /** The pose just shown becomes the old one that fades out, at its place in the world. */
  /** Whoever walks his bicycle leaves prints beside its track: the middle of a shoe lies a little behind the ball he stands on. */
  private astride(speed: number, scale: number): void {
    const { feet } = this.riding, tell = this.feet.print; if (!feet || !tell) return; const [back, front] = SHOE[this.g], { J } = this.skeleton, half = ((back + front) / 2) * scale; for (let i = 0; i < 2; i++) {
      const f = feet[i]; if (!f.news) continue; const g = this.limbs.leg[i ? 'right' : 'left'], u = g.c * 3, v = g.last * 3, t = (Math.hypot(J[v] - J[u], J[v + 2] - J[u + 2]) - (front - back) / 2) * scale; tell({ x: f.wx - Math.sin(f.wyaw) * t, y: f.wy, z: f.wz - Math.cos(f.wyaw) * t, yaw: f.wyaw, slope: 0, half, speed, left: !i, hard: false }, f.news > 0);
    }
  }
  private capture(): void { this.from.copy(this.out); this.keep = 1; }
  private relocate(q: ArrayLike<number>, t: V3): void {
    const f = this.from; if (Math.hypot(t[0], t[1], t[2]) > 3) { this.keep = 0; return; } mul(q, 0, f.q.slice(0, 4), 0, f.q, 0); rotate(q, 0, f.root, f.root); for (let k = 0; k < 3; k++) f.root[k] += t[k];
  }

  update(dt: number, s: MoveState, at: Place): void {
    const C = this.anim, G = this.g, want: Stage = s.mode === 'sit' ? 'sit' : s.mode === 'lawn' ? 'lawn' : s.mode === 'ride' && this.bike ? 'ride' : 'foot', onFoot = want === 'foot';
    if (want !== this.stage) {
      const was = this.stage, sat = this.stageT; if (dt > 0) this.capture(); if (!onFoot) { this.feet.leave(); this.hop.stop(); } this.stage = want; this.stageT = 0; this.act = null; this.rise = null; if (want === 'ride') this.rider.begin(s.speed);
      if (onFoot && was === 'sit' && sat > SIT_DOWN * 0.7) { const c = C.clip(G, 'standup'); this.rise = { clip: c, t: 0, rate: c.duration / STAND_UP, z: -c.travel[1], w: 1 }; } else if (onFoot && was === 'lawn' && sat > 0.8) this.rise = { clip: C.clip(G, 'rise'), t: 0, rate: 0.8, z: 0, w: 1 };
    }
    if (this.rise && Math.hypot(at.movedT[0], at.movedT[1], at.movedT[2]) > 3) this.rise = null; /* he has been set down somewhere else, and there he stands already */ if (this.keep > 0) this.relocate(at.movedQ, at.movedT); this.stageT += dt;
    const moving = s.speed > 0.12 && s.grounded && onFoot, scale = at.stand.scale, speed = onFoot ? s.speed : 0; this.v = damp(this.v, speed, 24, dt); if (this.v < 0.01 && speed === 0) this.v = 0; const v = this.v; this.travel(s, at, dt);

    // --- off the ground and back ---
    const H = this.hop, air = onFoot && !s.grounded && !s.climb, h0 = this.leapt; h0.load = onFoot ? s.load ?? 0 : 0; h0.loads = s.loads ?? 0; h0.left = (s.left ?? 0) / Math.sqrt(scale); h0.vy = s.verticalSpeed / scale; h0.under = (s.under ?? 0) / scale; const news = H.advance(dt, air, h0, speed / scale, this.limbs);
    if (news === 'leap' && (this.gait.w > 0.05 || v > 0.9)) this.gait.leap(); else if (news === 'land') { this.gait.touch(v / scale, H.run); this.feet.touch(); } if (air) this.gait.fly(dt, v / scale, h0.left);

    // --- the stride ---
    this.hill = damp(this.hill, onFoot && moving ? clamp(s.grade ?? 0, -0.7, 0.7) : 0, 5, dt); const L = this.gait, go = onFoot && s.grounded && !s.climb, back = Math.abs(this.dir) > 1.9;
    if (go || !onFoot) { const landed = L.advance(dt, go ? v / scale : 0, go ? s.wish ?? s.speed : 0, (s.stop ?? 0.08 * v * v) / scale, (1 - 0.3 * Math.abs(this.hill)) * (1 - clamp((this.feet.lag - 0.05) * 1.7, 0, 0.3)), back, this.feet.behind, Math.abs(s.turnRate), this.feet.span, s.ease ?? 1); if (landed && this.onFoot && L.w > 0.3) this.onFoot(landed === 1); } const w = L.w;
    this.idleT = (this.idleT + dt) % this.idle.duration; sample(C, this.idle, this.idleT, this.out, true); if (w > 0.002) { L.pose(this.a, dt); blend(this.out, this.a, w); }
    const off = back ? Math.atan2(-Math.sin(this.dir), -Math.cos(this.dir)) : this.dir, side0 = clamp(off, -1.1, 1.1); this.twist = w < 0.02 ? side0 : this.twist + clamp(side0 - this.twist, -5 * dt, 5 * dt); const aside = this.twist * w; if (Math.abs(aside) > 0.01) { const o = this.out; turn(o, 0, 0, aside * 0.8); const c = Math.cos(aside * 0.8), n = Math.sin(aside * 0.8), x = o.root[0], z = o.root[2]; o.root[0] = x * c + z * n; o.root[2] = z * c - x * n; for (const b of ['Spine', 'Spine1', 'Spine2']) turn(o, this.B[b], 0, -aside * 0.25); }   // he goes to the side of where he faces: the hips and legs turn there

    // --- small things people do when they stand around ---
    const seen = Math.abs(this.lookYaw) + Math.abs(this.lookPitch) > 0.004 || !!this.moves.target; this.keen = damp(this.keen, seen ? 1 : 0, seen ? 5 : 2, dt); if (seen && this.act && AWAY.has(this.act.clip.name) && this.act.end > this.act.t) { this.act.end = this.act.t; this.act.fadeOut = 0.5; }
    if (moving || !s.grounded || !onFoot || this.rise || this.moves.act || this.moves.works || Math.abs(s.turnRate) > 0.4) { this.rest = 0; const soon = this.moves.works && !moving && s.grounded ? 0.4 : 0.18; if (this.act && this.act.fadeOut > soon + 0.02) { this.act.end = Math.min(this.act.end, this.act.t); this.act.fadeOut = soon; } }
    else if ((this.rest += dt) > this.nextVariation && !this.act && !this.held && !this.brolly.out) { const o = seen ? QUIET : LOOSE; this.play(o[Math.floor(this.rnd() * o.length)]); this.rest = 0; this.nextVariation = 9 + this.rnd() * 12; }

    const act = this.act;
    if (act) {   // one-shots over the whole body
      act.t += dt * act.rate; const left = (act.end - act.t) / act.rate; act.w = left <= 0 ? act.w - dt / act.fadeOut : left < act.fadeOut ? Math.min(act.w, Math.max(0, left / act.fadeOut)) : Math.min(1, act.w + dt / act.fadeIn);
      act.arms = act.fadeOut < 0.2 ? Math.max(act.w, act.arms - dt / 0.4) : act.w;
      if (act.arms <= 0 && act.t > 0.05) this.act = null; else { const k = smooth(0, 1, act.w) * act.peak, u = smooth(0, 1, act.arms) * act.peak; blend(this.out, sample(C, act.clip, act.t, this.a, true), k); if (u > k + 0.002) blend(this.out, this.a, 1 - (1 - u) / (1 - k), ARMS); }
    }
    H.pose(this.out, this.limbs, this.trunk, L.front);

    // --- getting up, sitting, the lawn, the bicycle ---
    const r = this.rise; if (r) { r.t += dt * r.rate; if (moving) r.w -= dt / 0.35; else if (r.t > r.clip.duration - 0.3 * r.rate) r.w = Math.min(r.w, Math.max(0, (r.clip.duration - r.t) / (0.3 * r.rate))); if (r.w <= 0) this.rise = null; else { sample(C, r.clip, r.t, this.a, true); this.a.root[2] += r.z; blend(this.out, this.a, smooth(0, 1, r.w)); } }
    if (this.stage === 'sit') { const d = C.clip(G, 'sitdown'), t = (this.stageT * d.duration) / SIT_DOWN, k = smooth(d.duration * 0.78, d.duration, t); sample(C, d, t, this.out, true); if (k > 0) blend(this.out, sample(C, C.clip(G, 'sit'), Math.abs(((((this.stageT - SIT_DOWN) / 36 + 1) % 2) + 2) % 2 - 1), this.b), k); this.out.root[1] -= SEAT; }
    else if (this.stage === 'lawn') { const d = C.clip(G, 'rise'), t = this.stageT * 0.85, k = smooth(d.duration - 0.4, d.duration + 0.25, t); if (k < 1) sample(C, d, d.duration - t, this.out, true); if (k > 0) { sample(C, C.clip(G, 'lawn'), this.stageT, this.a, true); if (k >= 1) this.out.copy(this.a); else blend(this.out, this.a, k); } }
    else if (this.stage === 'ride' && this.bike) { this.rider.advance(dt, s.speed, this.riding, 1 - this.keen); this.rider.pose(this.out, this.bike, this.riding, at.up); this.astride(s.speed, at.stand.scale); }
    if (s.climb || this.climbW > 0) { this.climbW = s.climb ? Math.min(1, this.climbW + dt / 0.12) : Math.max(0, this.climbW - dt / 0.25); if (s.climb) this.hoist(s.climb); }

    // --- what the hands hold and do ---
    if (this.held !== this.heldIs) { this.heldW -= dt / 0.3; if (this.heldW <= 0) { this.heldW = 0; this.heldIs = this.held; } } else if (this.held && this.heldW < 1) this.heldW = Math.min(1, this.heldW + dt / 0.35);
    if (this.heldIs && this.heldW > 0 && this.stage !== 'ride') { const c = C.clip(G, 'text'); blend(this.out, sample(C, c, Math.abs((((this.idleT / c.duration + 1) % 2) + 2) % 2 - 1), this.a), smooth(0, 1, this.heldW), RIGHT_ARM); }
    const U = this.brolly; U.advance(dt); if (U.out > 0 && this.stage !== 'ride') { const c = C.clip(G, 'umbrella'); sample(C, c, Math.abs((((this.idleT / c.duration + 1) % 2) + 2) % 2 - 1), this.a); blend(this.out, this.a, U.lift, LEFT_ARM); blend(this.out, this.a, U.fist, LEFT_FIST); }
    const M = this.moves; M.busy.left = U.out > 0 || this.stage === 'ride'; M.busy.right = this.held === 'phone' || (this.stage === 'ride' && s.speed > 0.4); this.talking = Math.max(0, this.talking - dt); M.advance(dt, this.talking > 0); const hands = !M.idle && this.climbW <= 0; if (hands) M.body(this.out, this.stage === 'foot' ? Math.min(1, w * 1.4) : 1, at.aim);

    // --- lean, gaze, blinking ---
    const free = s.grounded ? 1 : 0.3, side = s.across ?? s.turnRate * v, quickly = smooth(2.4, 4.4, v), fore = 0.05 + 0.04 * quickly; this.leanPitch = damp(this.leanPitch, onFoot && !s.climb ? clamp((s.along ?? 0) * (back ? -0.012 : 0.012), -fore, fore) * free + clamp(this.hill * 0.12, -0.05, 0.08) : 0, 7, dt); this.leanRoll = damp(this.leanRoll, onFoot && !s.climb ? clamp(Math.atan(side / 9.81) * 0.35, -0.055, 0.055) * quickly * free : 0, 4, dt); /* somebody who walks stays upright in a curve, a runner leans into it, and that is hardly seen */ const own = 1 - smooth(0, 1, this.keep), lean = this.leanPitch * own, roll = this.leanRoll * own;   /* the pose that fades out has its lean and its gaze in it already */
    let ly = this.lookYaw, lp = this.lookPitch, quick = 6; const eyes = M.target; if (eyes) { const o = this.aimed, P = this.skeleton.P, h = this.B.Head * 3; at.aim(eyes, o); const x = o[0] - P[h], z = o[2] - P[h + 2]; ly = Math.atan2(x, Math.max(0.05, z)); lp = Math.atan2(P[h + 1] + 0.08 - o[1], Math.max(0.2, Math.hypot(x, z))); quick = 9; } /* from where his head was in the last picture, whether he stands or sits */ const ty = clamp(ly - clamp(s.turnRate * (moving ? 0.1 : 0.08), -0.45, 0.45), -1.25, 1.25);
    this.look[0] = damp(this.look[0], ty, quick, dt); this.look[1] = damp(this.look[1], clamp(lp, -0.6, 0.65), quick, dt);
    if ((this.eyeT -= dt) < 0) { this.eyeT = 0.6 + this.rnd() * 2.4; this.eye[0] = (this.rnd() - 0.5) * 0.24; this.eye[1] = (this.rnd() - 0.5) * 0.1; }
    if ((this.blinkT -= dt) < 0) { this.blinkT = 1.8 + this.rnd() * 4.5; this.blinkP = 1; } if (this.blinkP > 0) this.blinkP = Math.max(0, this.blinkP - dt / 0.17);
    const yaw = this.look[0] * own, pitch = this.look[1] * own, B = this.B, o = this.out, lid = this.blinkP > 0 ? Math.sin(Math.PI * this.blinkP) : 0, bend = lean * 0.3 + (this.hill > 0 ? this.hill * 0.2 : this.hill * 0.08) * own; if (this.keep > 0) { blend(o, this.from, smooth(0, 1, this.keep)); this.keep = Math.max(0, this.keep - dt / FADE); }
    let by = 0, bp = 0; if (this.keen > 0.01) { this.skeleton.solve(o); const D = this.skeleton.D, h = B.Head * 4, x = D[h], y = D[h + 1], z = D[h + 2], w = D[h + 3], fx = 2 * (x * z + y * w), fy = 2 * (y * z - x * w), fz = 1 - 2 * (x * x + y * y); by = clamp(Math.atan2(fx, fz), -1.6, 1.6) * this.keen * own; bp = clamp(Math.atan2(-fy, Math.hypot(fx, fz)), -0.6, 0.6) * this.keen * own; }
    turn(o, B.Spine1, bend, 0); turn(o, B.Spine2, pitch * 0.1, yaw * 0.12); turn(o, B.Spine2, 0, 0, -roll * 0.2); turn(o, B.Neck, pitch * 0.35 - bp * 0.4 - bend * 0.5 - lean * 0.35 + M.head[1] * 0.4, yaw * 0.36 - by * 0.45 + M.head[0] * 0.4, M.head[2] * 0.4 - roll * 0.3); turn(o, B.Head, pitch * 0.5 - bp * 0.6 - lean * 0.35 + M.head[1] * 0.6, yaw * 0.44 - by * 0.55 + M.head[0] * 0.6, M.head[2] * 0.6 - roll * 0.3);
    const ex = this.eye[0] + clamp((ty - yaw) * 0.5, -0.45, 0.45), ep = this.eye[1]; if (this.talking > 0) this.said += dt; this.face.show(dt, this.talking > 0, this.said, Math.max(M.smile, this.talking > 0 ? 0.2 : 0), Math.max(0, M.brow), Math.max(0, -M.brow), M.open * 0.6, this.jaws, this.mien, 0); turn(o, B.Jaw, this.face.jaw, 0); turn(o, B.LEye, ep, ex); turn(o, B.REye, ep, ex); turn(o, B.Lid, lid * this.anim.blink + ep * 0.5 + 0.03, 0);
    const T = this.tilt, hp = lean / 2, hr = roll / 2; T[0] = Math.sin(hp) * Math.cos(hr); T[1] = -Math.sin(hp) * Math.sin(hr); T[2] = Math.cos(hp) * Math.sin(hr); T[3] = Math.cos(hp) * Math.cos(hr); if (Math.abs(lean) + Math.abs(roll) > 0.001) { mul(T, 0, o.q, 0, o.q, 0); rotate(T, 0, o.root, o.root); } this.skeleton.solve(o);
    if (this.stage === 'sit' && at.ground) { const q = at.stand, k = q.x + q.y * 7 + q.z * 3; if (this.soleAt !== k) { this.soleAt = k; const y = at.ground(q.x + Math.sin(q.yaw) * 0.45, q.z + Math.cos(q.yaw) * 0.45, q.y + 0.2) - (q.y - SEAT * q.scale); this.sole = y < -0.11 || y > 0.2 ? 0 : clamp(y, -0.08, 0.15) / q.scale; } const sole = this.sole * (1 - smooth(0, 1, this.keep)); if (Math.abs(sole) > 0.004) this.limbs.plant(o, sole); }   // benches are not all equally high
    if (this.stage !== 'ride') U.pose(o, dt, v / scale, at.stand.yaw); if (hands) { M.sunk = this.feet.sunk; M.arms(o, this.limbs, at.aim); } this.feet.apply(o, this.limbs, at.stand, at.ground, go, L, this.moved, -s.turnRate, v, s.stop ?? 0.08 * v * v, T, dt, s.later, off * smooth(0.15, 0.45, Math.abs(off)));
  }

  /** How the body went on since the last call, in its own frame, and which way it goes against where it faces. On something that moves itself (the aisle of a bus) only what his feet do counts. */
  private travel(s: MoveState, at: Place, dt: number): void {
    const m = this.moved, q = at.movedQ, t = at.movedT, k = at.stand.scale; m.yaw = 2 * Math.atan2(q[1], q[3]); m.yaw = Math.atan2(Math.sin(m.yaw), Math.cos(m.yaw)); m.x = t[0]; m.z = t[2]; const d = Math.hypot(t[0], t[2]) * k, own = s.speed * dt;
    if (d > 3) this.feet.reset(); if (dt <= 0) return; if (Math.abs(d - own) > 0.04 + own * 0.6) { m.yaw = s.turnRate * dt; m.x = 0; m.z = -own / k; }
    const to = d > 0.004 && s.speed > 0.25 ? Math.atan2(-m.x, -m.z) : this.gait.rest >= 0 && Math.abs(this.dir) > 1.2 ? this.dir /* whoever comes to a stand walking backwards ends his last step backwards */ : 0, e = Math.atan2(Math.sin(to - this.dir), Math.cos(to - this.dir)), calm = Math.abs(s.turnRate) < 2.5 || s.speed > 1.4; if (this.gait.w < 0.02) this.dir = calm ? to : 0; else if (calm || Math.abs(to) < 1) { this.dir += e * (1 - Math.exp(-(Math.abs(e) > 1.9 ? 30 : 9) * dt)); this.dir = Math.atan2(Math.sin(this.dir), Math.cos(this.dir)); } if (Math.abs(this.dir) < 0.004) this.dir = 0;
  }

  /** Up a low wall: hands on the edge, the body follows, one foot up, stand. The clip gives the shapes, the edge the places. */
  private hoist(c: { t: number; ledge: number; ahead: number }): void {
    const C = this.anim, k = C.clip(this.g, 'climb'), t = clamp(c.t, 0, 1), p = this.a, w = this.climbW * (1 - smooth(0.82, 1, t)); sample(C, k, 0.12 + 0.72 * smooth(0.05, 0.95, t), p); const hip = this.skeleton.J[1], lowT = smooth(0, 0.18, t) * (1 - smooth(0.2, 0.42, t)), over = smooth(0.35, 0.75, t);
    p.root[0] = 0; p.root[1] = hip * (0.96 - 0.14 * lowT) - 0.34 * smooth(0.35, 0.6, t) * (1 - smooth(0.68, 0.98, t)); p.root[2] = 0.02 + 0.1 * over * (1 - smooth(0.8, 1, t)); blend(this.out, p, w); this.skeleton.solve(this.out); const l = this.limbs, o = this.out, hold = smooth(0.02, 0.16, t) * (1 - smooth(0.6, 0.78, t)) * this.climbW;
    for (const side of ['left', 'right'] as const) { if (side === 'left' && this.brolly.out > 0) continue; const q = side === 'left' ? 1 : -1; l.place(o, side, [q * 0.21, c.ledge + 0.03, c.ahead + 0.07], [q * -0.15, 0, 1], [0, -1, 0], hold, [q * 0.8, 0.4, -1], 0.6); l.grip(o, side, 0.2, 0.15, 0.2, hold); }
    const up = smooth(0.38, 0.6, t) * (1 - smooth(0.86, 1, t)) * this.climbW, f = l.leg.right.c * 3, J = this.skeleton.J; l.step(o, 'right', -0.12, c.ledge + J[f + 1], c.ahead + 0.12, up, [-0.35, 0.3, 1], 0.7); const d = smooth(0.6, 0.85, t) * (1 - smooth(0.9, 1, t)) * this.climbW; l.step(o, 'left', 0.1, c.ledge + J[f + 1], c.ahead + 0.05, d, [0.35, 0.3, 1], 0.7);
  }
}
