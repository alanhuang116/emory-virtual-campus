import type { Grasp, Handling, Move, MoveOptions, Spot3, Trio } from '../play/contracts.ts';
import { BONE_COUNT, type AnimSet, type Clip, type Gender } from './data.ts';
import { mul, rotate, type Limbs, type Side, type V3 } from './limbs.ts';
import { blend, Pose, sample, turn } from './pose.ts';

/**
 * What people do with their hands: recorded gestures laid over whatever the body is doing, and aimed ones (point, throw, catch, a selfie)
 * that are keyed relative to the target and solved with the limbs, so that the finger, the disc and the phone are where they should be.
 */

const clamp = (x: number, a: number, b: number) => (x < a ? a : x > b ? b : x), soft = (a: number, b: number, x: number) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
export type Kind = Move | 'come';
/** Something small between the fingers of the right hand: how far thumb, index finger and the others are closed, and where the tip of the thumb lies on it, in the frame of the hand: to the side of the thumb, along the fingers, out of the palm. */
export interface Pinch { curl: Trio; tip: Trio }
interface Act { m: Kind; t: number; end: number; at: Spot3 | null; meet: number; moment?: () => void; ok: () => void; side: Side; w: number; clip: Clip | null; mask: Float32Array | null; rate: number; from: number; /** Stay drawn back while it says so. */ hold?: () => boolean; /** Seconds spent drawn back. */ still: number }

/** Bones a gesture takes over: everything above the hips when standing still, arms and a little of the chest while walking. */
const mask = (l: number, r: number, spine: number, head: number): Float32Array => Float32Array.from({ length: BONE_COUNT }, (_, b) => (b === 0 ? 0 : b < 4 ? spine : b < 6 ? head : b < 10 ? 0 : b < 20 ? (b === 10 ? l * 0.8 : l) : b < 30 ? (b === 20 ? r * 0.8 : r) : 0));
const ALL = new Float32Array(BONE_COUNT).fill(1), MASKS: Record<string, [still: Float32Array, moving: Float32Array]> = {
  right: [mask(0.35, 1, 0.7, 0.4), mask(0, 1, 0.25, 0)], both: [mask(1, 1, 0.9, 0.6), mask(1, 1, 0.3, 0.2)], body: [ALL, mask(1, 1, 0.45, 0.4)],
};
/** Clip, bones, seconds to play (0 = all of it), where in the clip to begin, speed. */
const RECORDED: Partial<Record<Kind, [string, keyof typeof MASKS, number, number, number]>> = { wave: ['wave', 'right', 2.6, 0.25, 1], nod: ['nod', 'both', 0, 0, 1], shrug: ['shrug', 'both', 0, 0.1, 1], laugh: ['laugh', 'both', 3.2, 0.2, 1], clap: ['clap', 'both', 3.4, 0.1, 1], cheer: ['cheer', 'body', 3.4, 0.2, 1] };
/** Time, then right, up, forward of the hand from the middle of the chest (in arm lengths / 0.64), and where the fingers point (radians left of the target): a backhand throw. */
const THROW: number[][] = [[0.22, -0.2, -0.2, 0.27, 1.3], [0.44, -0.46, -0.08, 0.02, 2.4], [0.6, -0.18, -0.05, 0.4, 1.45], [0.72, 0.1, 0.02, 0.66, 0.4], [0.8, 0.28, 0.05, 0.66, -0.15], [0.96, 0.58, 0.08, 0.4, -0.95], [1.16, 0.5, -0.24, 0.2, -0.8], [1.5, 0.34, -0.48, 0.08, -0.3]];
const TWIST: number[][] = [[0, 0], [0.26, 0.9], [0.45, 1.35], [0.6, 0.78], [0.75, 0.1], [0.95, -0.38], [1.16, -0.28], [1.5, 0]];
export const RELEASE = 0.75;
/** When the arm is drawn back as far as it goes. */
const DRAWN = 0.44;

/** Smooth curve through keys (first column time), column c. */
function curve(k: number[][], t: number, c: number): number {
  const n = k.length; if (t <= k[0][0]) return k[0][c]; if (t >= k[n - 1][0]) return k[n - 1][c]; let i = 0; while (k[i + 1][0] < t) i++; const a = k[Math.max(0, i - 1)], b = k[i], d = k[i + 1], e = k[Math.min(n - 1, i + 2)], h = d[0] - b[0], u = (t - b[0]) / h, m0 = ((d[c] - a[c]) / (d[0] - a[0])) * h, m1 = ((e[c] - b[c]) / (e[0] - b[0])) * h, u2 = u * u, u3 = u2 * u;
  return (2 * u3 - 3 * u2 + 1) * b[c] + (u3 - 2 * u2 + u) * m0 + (3 * u2 - 2 * u3) * d[c] + (u3 - u2) * m1;
}

const A = new Float32Array(3), P0 = new Float32Array(3), F = new Float32Array(3), O = new Float32Array(3), E = new Float32Array(3), H = new Float32Array(3);

export class Moves {
  act: Act | null = null; private old: Act | null = null; private tmp = new Pose();
  /** The left hand holds an umbrella, the right one a phone: they are left alone. */
  busy: Record<Side, boolean> = { left: false, right: false };
  /** Holding a disc: the fingers of the right hand stay round its rim until it is thrown. */
  disc = false; private grip = 0; /** Or something smaller: then they lie on that, whatever the arm does meanwhile. */ small: Pinch | null = null;
  /** Added to the head: yaw, pitch, roll. */
  readonly head = new Float32Array(3); /** 0 … 1 for the face. */ smile = 0; brow = 0; open = 0;
  /** How the hips were turned and the body moved, for `arms` to keep the feet where they stood; steps of the feet (left, right: x, y, z) and how far their heels come off the ground. */
  private hips = new Pose(); private shift = new Float32Array(3); private feet = new Float32Array(6); private heel = new Float32Array(2); private bent = 0; /** How much the body helps the hand to get to a disc out of reach. */ private help = 0;
  /** What the hands do with a thing, as somebody else has planned it; it goes on while it fades out. */ private plan: Handling | null = null; private wanted = false; private much = 0; /** On uneven ground the body comes down for its feet after the hands have been laid (feet.ts): so much higher they have to be laid on something in the world. */ sunk = 0;
  constructor(private anim: AnimSet, private g: Gender) {}

  get name(): Kind | null { return this.act?.m ?? null; }
  /** Where the eyes belong during an aimed move, or while the hands are at work. */
  get target(): Spot3 | null { const a = this.act; return a?.at && (a.m === 'point' ? a.t < 0.9 : a.m !== 'catch' || a.t < a.meet + 0.12) ? a.at : this.wanted ? this.plan?.gaze ?? null : null; }
  /** The hands follow a plan until this is called with null. */
  use(h: Handling | null): void { if (h) this.plan = h; this.wanted = !!h; }
  /** His hands are at something: he stands still for it and does not look about. */ get works(): boolean { return this.wanted; }
  get phone(): boolean { const a = this.act; return !!a && a.m === 'selfie' && a.t > 0.12 && a.t < a.end - 0.12; }
  /** `left`: the target lies to the left of straight ahead. */
  start(m: Kind, at?: Spot3 | null, o: MoveOptions = {}, left = false): Promise<void> {
    this.drop(); const r = RECORDED[m], clip = r ? this.anim.clip(this.g, r[0]) : null, meet = m === 'throw' ? RELEASE : m === 'catch' ? Math.max(0.05, o.in ?? 0.6) : 0;
    const end = clip ? Math.min(clip.duration - r![3], r![2] || 1e9) / r![4] : m === 'point' ? 1.9 : m === 'throw' ? 1.5 : m === 'catch' ? meet + 1.2 : m === 'selfie' ? 3.4 : m === 'shake' ? 1.5 : m === 'come' ? 1.9 : 1;
    const side: Side = m === 'point' ? (this.busy.right ? 'left' : this.busy.left ? 'right' : left ? 'left' : 'right') : 'right';
    return new Promise((ok) => { this.act = { m, t: 0, end, at: at ?? null, meet, moment: o.moment, ok, side, w: 1, clip, mask: null, rate: r?.[4] ?? 1, from: r?.[3] ?? 0, hold: m === 'throw' ? o.hold : undefined, still: 0 }; });
  }
  /** Let go of the present move; it fades out. */
  drop(): void { const a = this.act; if (!a) return; this.act = null; a.moment = undefined; this.old = a; a.ok(); }
  /** One frame further. `speaking` keeps a pointing arm up. */
  advance(dt: number, speaking = false): void {
    const a = this.act; if (this.old && (this.old.w -= dt / 0.25) <= 0) this.old = null; if (this.old) this.old.t += dt * 0.5; const to = a ? FACE[a.m] : NONE, k = 1 - Math.exp(-7 * dt); let s = to[0], b = to[1], o = to[2]; if (a && (a.t > a.end - 0.4 || a.t < 0.05)) { s = b = o = 0; }
    if (this.plan) { this.much = clamp(this.much + (this.wanted ? dt : -dt) / 0.25, 0, 1); const f = this.wanted && this.plan.face; if (f) { s = Math.max(s, f[0]); b = f[1] < 0 ? Math.min(b, f[1]) : Math.max(b, f[1]); /* below 0: narrowed eyes */ o = Math.max(o, f[2]); } if (!this.much && !this.wanted) this.plan = null; }
    this.smile += (s - this.smile) * k; this.brow += (b - this.brow) * k; this.open += (o - this.open) * k; this.grip += ((this.disc ? 1 : 0) - this.grip) * (1 - Math.exp(-(this.disc ? 12 : 22) * dt));
    this.head.fill(0); if (!a) return; a.t += dt; if (a.hold && a.t >= DRAWN) { if (a.hold()) { a.t = DRAWN; a.still += dt; } else a.hold = undefined; } if (a.m === 'point' && speaking && a.t > a.end - 0.45) a.t = a.end - 0.45;
    if (a.m === 'shake') { const e = soft(0, 0.2, a.t) * (1 - soft(1, 1.5, a.t)); this.head[0] = Math.sin(a.t * 10.5) * 0.3 * e; this.head[1] = 0.06 * e; } else if (a.m === 'selfie') this.head[2] = 0.13 * env(a, 0.6, 0.5); else if (a.m === 'laugh') this.head[1] = -0.05;
    if (a.moment && a.t >= a.meet) { const f = a.moment; a.moment = undefined; if (a.m === 'throw') this.disc = false; if (a.m === 'catch') this.disc = true; f(); } else if (a.m === 'throw' && a.t >= a.meet) this.disc = false; else if (a.m === 'throw' && a.t < a.meet) this.disc = true; else if (a.m === 'catch' && a.t >= a.meet) this.disc = true;
    if (a.t >= a.end) { this.act = null; a.ok(); }
  }
  get idle(): boolean { return this.free && this.grip < 0.02; }
  /** No gesture, and nothing that somebody else has planned: at most there is something between the fingers. */ get free(): boolean { return !this.act && !this.old && !this.plan; }

  /** First half, on the pose itself: recorded gestures and the turn of hips and spine. `aim` gives a world point in model space. */
  body(p: Pose, moving: number, aim: (s: Spot3, o: V3) => void): void { const h = this.hips.q; h[0] = h[1] = h[2] = 0; h[3] = 1; this.shift.fill(0); this.feet.fill(0); this.heel.fill(0); this.bent = this.help = 0; if (this.old) this.torso(this.old, p, moving, aim); if (this.act) this.torso(this.act, p, moving, aim); if (this.plan) this.bow(this.plan, p, moving); }
  /** Back, head, hips and feet of somebody who has a thing in hand. Whoever stands bends a little in the hips as well, whoever sits or walks only in the back. */
  private bow(h: Handling, p: Pose, moving: number): void {
    const w = soft(0, 1, this.much) * (h.w ?? 1), still = 1 - moving, x = (h.lean ?? 0) * w, y = (h.twist ?? 0) * w, z = -(h.side ?? 0) * w, a = 1 - 0.35 * still; for (let i = 1; i < 4; i++) turn(p, i, (x * a) / 3, (y * a) / 3, z / 3); if (still > 0 && (x || y)) this.hip(p, x * 0.35 * still, y * 0.35 * still);
    const n = h.head, s = h.shift, f = h.feet; if (n) { this.head[0] += n[1] * w; this.head[1] += n[0] * w; this.head[2] += n[2] * w; } if (s) { for (let k = 0; k < 3; k++) this.shift[k] += s[k] * w * (k === 1 ? 1 : still); this.bent = Math.max(this.bent, clamp(-s[1] / 0.3, 0, 1) * w); } if (f) { this.feet[0] += f[0] * w * still; this.feet[2] += f[1] * w * still; this.feet[3] += f[2] * w * still; this.feet[5] += f[3] * w * still; } const u = h.step, v = h.heel; if (u) { this.feet[1] += u[0] * w * still; this.feet[4] += u[1] * w * still; } if (v) { this.heel[0] += v[0] * w * still; this.heel[1] += v[1] * w * still; }
  }
  /** Turn the hips; the feet will be put back. */
  private hip(p: Pose, pitch: number, yaw: number): void { turn(p, 0, pitch, yaw, 0); turn(this.hips, 0, pitch, yaw, 0); }
  private torso(a: Act, p: Pose, moving: number, aim: (s: Spot3, o: V3) => void): void {
    if (a.clip) {
      const w = env(a, 0.32, 0.45) * a.w, set = MASKS[RECORDED[a.m]![1]]; sample(this.anim, a.clip, a.from + a.t * a.rate, this.tmp, true); const free = (m: Float32Array): Float32Array => { if (!this.busy.left && !this.busy.right) return m; const f = Float32Array.from(m); for (let b = 10; b < 30; b++) if (b < 20 ? this.busy.left : this.busy.right) f[b] = 0; return f; }; a.mask ??= free(set[0]);
      if (moving < 0.99) blend(p, this.tmp, w * (1 - moving), a.mask); if (moving > 0.01) blend(p, this.tmp, w * moving, free(set[1])); return;
    }
    const to = this.facing(a, aim), still = 1 - moving;
    if (a.m === 'throw') {
      const t = curve(TWIST, a.t, 1) * a.w, yaw = t * 0.9 + clamp(to, -1.1, 1.1) * 0.75 * soft(0, 0.35, a.t) * (1 - soft(1.05, 1.5, a.t)) * a.w, hip = yaw * 0.38 * still, s = (yaw - hip) / 3, lean = 0.1 * soft(0.1, 0.4, a.t) * (1 - soft(1.1, 1.5, a.t)) * a.w; turn(p, 1, lean / 3, s, 0); turn(p, 2, lean / 3, s, 0); turn(p, 3, lean / 3 + Math.sin(a.still * 1.9) * 0.012, s, 0); this.hip(p, 0, hip);
      const d = (soft(0.05, 0.45, a.t) * -0.05 + soft(0.45, 0.8, a.t) * 0.13 - soft(0.95, 1.5, a.t) * 0.08) * still * a.w; this.shift[0] += Math.sin(to) * d; this.shift[2] += Math.cos(to) * d; this.shift[1] -= 0.035 * soft(0.05, 0.4, a.t) * (1 - soft(0.9, 1.4, a.t)) * still * a.w;
      const out = soft(0.46, 0.68, a.t), back = soft(1.05, 1.5, a.t), q = 0.24 * out * (1 - back) * still * a.w; this.feet[3] += Math.sin(to) * q; this.feet[5] += Math.cos(to) * q; this.feet[4] += (Math.sin(Math.PI * out) + Math.sin(Math.PI * back)) * 0.055 * still * a.w; this.shift[0] += Math.sin(to) * q * 0.35; this.shift[2] += Math.cos(to) * q * 0.35;   // the right foot steps into the throw
    } else if (a.m === 'point') { const w = env(a, 0.4, 0.45) * a.w, y = clamp(to * 0.35, -0.5, 0.5) * w; turn(p, 1, 0, y / 3, 0); turn(p, 2, 0, y / 3, 0); turn(p, 3, 0, y / 3, 0); }
    else if (a.m === 'catch' && a.at) {
      aim(a.at, A); const low = clamp((1.0 - A[1]) / 0.6, 0, 1), deep = clamp((0.5 - A[1]) / 0.38, 0, 1), high = clamp((A[1] - 1.5) / 0.5, 0, 1), go = soft(Math.max(0, a.meet - 0.4 - 0.15 * deep), a.meet, a.t), back = soft(a.meet + 0.12, a.meet + 0.7 + 0.2 * deep, a.t), w = go * (1 - back) * a.w, k = w * still;
      const y = clamp(to * 0.55, -0.6, 0.6) * w, b = (low * 0.65 + deep * 0.3 - high * 0.12 + 0.05) * w, r = clamp(-A[0] * 0.35, -0.25, 0.25) * w * (1 - 0.6 * deep); for (let i = 1; i < 4; i++) turn(p, i, b / 3, y / 3, r / 3); if (k > 0) this.hip(p, (0.1 * low + 0.24 * deep) * k, clamp(to * 0.3, -0.4, 0.4) * k); this.bent = Math.max(this.bent, low * k); this.help = k * (1 - high);
      // too far for the arm: a long step with the foot on that side; down on the grass the right heel comes up and that foot goes back a little
      const flat = Math.hypot(A[0], A[2]) || 1, far = clamp(flat - 0.68 - 0.1 * deep, 0, 0.55), dx = A[0] / flat, dz = A[2] / flat, i = deep > 0.3 || A[0] > 0.12 ? 0 : 3, arc = (Math.sin(Math.PI * go) + Math.sin(Math.PI * back)) * a.w * still; this.feet[i] += dx * far * 0.95 * k; this.feet[i + 2] += dz * far * 0.95 * k; this.feet[i + 1] += Math.min(0.07, far * 0.3) * arc;
      this.shift[0] += (clamp(A[0] * 0.25, -0.12, 0.12) * (1 - deep) + dx * far * 0.55) * k; this.shift[2] += (0.05 - 0.12 * deep + dz * far * 0.55) * k; this.shift[1] -= (low * 0.28 + deep * 0.17 + far * 0.12) * k; this.feet[5] -= 0.18 * deep * k; this.feet[4] += 0.03 * deep * arc; this.heel[1] += 0.85 * deep * k; const l = clamp(A[2] - (Math.abs(A[0] - 0.1) < 0.24 ? 0.36 : 0.16), 0, 0.26) * deep; this.feet[2] += l * k; this.feet[1] += 0.25 * l * arc;
    } else if (a.m === 'selfie') { const w = env(a, 0.6, 0.5) * a.w; turn(p, 1, -0.04 * w, 0.06 * w, 0.03 * w); turn(p, 2, -0.04 * w, 0.06 * w, 0.03 * w); }
  }
  private facing(a: Act, aim: (s: Spot3, o: V3) => void): number { if (!a.at) return 0; aim(a.at, A); return Math.atan2(A[0], A[2]); }

  /** Second half, on the solved skeleton: hands to their places, feet kept where they were. */
  arms(p: Pose, l: Limbs, aim: (s: Spot3, o: V3) => void): void {
    const h = this.hips.q, s = this.shift, f = this.feet; if (Math.abs(h[0]) + Math.abs(h[1]) + Math.abs(h[2]) + Math.abs(s[0]) + Math.abs(s[1]) + Math.abs(s[2]) + Math.abs(f[0]) + Math.abs(f[1]) + Math.abs(f[2]) + Math.abs(f[3]) + Math.abs(f[4]) + Math.abs(f[5]) > 1e-3) this.stand(p, l, aim);
    for (const a of [this.old, this.act]) if (a && !a.clip) this.hands(a, p, l, aim); if (this.grip > 0.02) this.keep(p, l);
    const u = this.plan, w = u ? soft(0, 1, this.much) * (u.w ?? 1) : 0; for (const side of SIDES) { const g = u?.[side]; if (g && w > 0 && !this.busy[side]) this.hold(g, side, p, l, aim, w * (g.w ?? 1)); l.sk.solve(p, l.arm[side].c, l.arm[side].last); /* the fingers */ }
  }
  /** The fingers of the right hand stay on what they hold. */
  private keep(p: Pose, l: Limbs): void {
    const s = this.small, c = s?.curl; l.grip(p, 'right', c ? c[0] : 0.55, c ? c[1] : 0.55, c ? c[2] : 0.72, this.grip); if (s) { this.within(l, 'right', s.tip[0], s.tip[1], s.tip[2]); l.press(p, 'right', A, this.grip); }
  }
  /** A point in the frame of a hand, wherever that hand is now → `A`. */
  private within(l: Limbs, side: Side, x: number, y: number, z: number): void { l.palmAt(side, H, F, O); A[0] = H[0] + (F[1] * O[2] - F[2] * O[1]) * x + F[0] * y + O[0] * z; A[1] = H[1] + (F[2] * O[0] - F[0] * O[2]) * x + F[1] * y + O[1] * z; A[2] = H[2] + (F[0] * O[1] - F[1] * O[0]) * x + F[2] * y + O[2] * z; }
  /** A hand where the plan has it. */
  private hold(g: Grasp, side: Side, p: Pose, l: Limbs, aim: (s: Spot3, o: V3) => void, w: number): void {
    if (w <= 0) return; const { P } = l.sk, o = g.from === 'chest' ? 9 : 15, on = g.from === 'chest' || g.from === 'head', e = g.elbow, t = g.thumb;
    if (g.from === 'world') { SPOT.x = SPOT.y = SPOT.z = 0; aim(SPOT, P0); const way = (v: ArrayLike<number>, to: Float32Array, at: boolean): void => { SPOT.x = v[0]; SPOT.y = v[1]; SPOT.z = v[2]; aim(SPOT, to); if (!at) for (let k = 0; k < 3; k++) to[k] -= P0[k]; }; way(g.at, H, true); way(g.fingers, F, false); way(g.palm, O, false); if (e) way(e, E, false); if (t) way(t, A, true); H[1] += this.sunk; if (t) A[1] += this.sunk; }
    else for (let k = 0; k < 3; k++) { const b = on ? P[o + k] : 0; H[k] = b + g.at[k]; F[k] = g.fingers[k]; O[k] = g.palm[k]; if (e) E[k] = e[k]; if (t) A[k] = b + t[k]; }
    const way = t && w < 1; let x = 0, y = 0, z = 0; if (way) { /* the hand is not there yet: its thumb lies as it will, against the hand and not against the thing */ const f = 1 / (Math.hypot(F[0], F[1], F[2]) || 1); for (let k = 0; k < 3; k++) { F[k] *= f; A[k] -= H[k]; } const q = O[0] * F[0] + O[1] * F[1] + O[2] * F[2]; for (let k = 0; k < 3; k++) O[k] -= F[k] * q; const n = 1 / (Math.hypot(O[0], O[1], O[2]) || 1); for (let k = 0; k < 3; k++) { O[k] *= n; y += A[k] * F[k]; z += A[k] * O[k]; } x = A[0] * (F[1] * O[2] - F[2] * O[1]) + A[1] * (F[2] * O[0] - F[0] * O[2]) + A[2] * (F[0] * O[1] - F[1] * O[0]); }
    const c = g.curl; if (g.girdle) l.shrug(p, side, g.girdle * w); l.place(p, side, H, F, O, w, e ? E : null, 0.85 * w /* the elbow follows as far as the arm is taken: otherwise it jumps when that begins */); if (g.spread) l.unwind(p, side, g.spread * w); if (c) l.grip(p, side, c[0], c[1], c[2], w); if (t) { if (way) this.within(l, side, x, y, z); l.press(p, side, A, w); }
  }
  /** Hips turned and moved, feet not: both legs reach back to where they stood, or to where a step takes them. */
  private stand(p: Pose, l: Limbs, aim: (s: Spot3, o: V3) => void): void {
    const s = l.sk, { P, D, J } = s, h = this.hips.q; UN[0] = -h[0]; UN[1] = -h[1]; UN[2] = -h[2]; UN[3] = h[3];
    for (let i = 0; i < 2; i++) { const g = l.leg[SIDES[i]], o = g.c * 3; V[0] = P[o] - P[0]; V[1] = P[o + 1] - P[1]; V[2] = P[o + 2] - P[2]; rotate(UN, 0, V, V); for (let k = 0; k < 3; k++) ANK[i * 3 + k] = P[k] + V[k]; mul(UN, 0, D, g.c * 4, FOOT, i * 4); mul(UN, 0, D, g.last * 4, TOE, i * 4); }
    for (let k = 0; k < 3; k++) p.root[k] += this.shift[k]; s.solve(p);
    if (this.help > 0.01 && this.act?.at) { aim(this.act.at, A); const o = l.arm.right.a * 3; V[0] = A[0] - 0.09 - P[o]; V[1] = A[1] - P[o + 1]; V[2] = A[2] - P[o + 2]; const R = (l.armLength + 0.09) * 0.94, d = Math.hypot(V[0], V[2]) || 1, fw = clamp(d - 0.72 * R, 0, 0.24), dn = clamp(-V[1] - Math.sqrt(R * R - Math.min(0.98 * R, d - fw) ** 2), 0, 0.36); if (Math.hypot(d, V[1]) > R) { p.root[0] += (V[0] / d) * fw * this.help; p.root[2] += (V[2] / d) * fw * this.help; p.root[1] -= dn * this.help; s.solve(p); } }
    for (let i = 0; i < 2; i++) {
      const g = l.leg[SIDES[i]], c = g.c * 3, t = g.last * 3, up = this.heel[i], q = i * 4; let y = 0, z = 0; Q4.set(FOOT.subarray(q, q + 4));
      if (up > 0.01) { V[0] = J[c] - J[t]; V[1] = J[c + 1] - J[t + 1]; V[2] = J[c + 2] - J[t + 2]; const n = Math.sin(up), m = Math.cos(up); y = V[1] * m - V[2] * n - V[1]; z = V[1] * n + V[2] * m - V[2]; TIP[0] = Math.sin(up / 2); TIP[3] = Math.cos(up / 2); mul(TIP, 0, FOOT, q, Q4, 0); }   // the foot rolls over its ball
      const e = i === 0 ? 1 : -1; KNEE[0] = e * 0.45; KNEE[1] = 0; KNEE[2] = 1; l.step(p, SIDES[i], ANK[i * 3] + this.feet[i * 3], ANK[i * 3 + 1] + this.feet[i * 3 + 1] + y, ANK[i * 3 + 2] + this.feet[i * 3 + 2] + z, 1, KNEE, 0.7 * this.bent); l.orient(p, g.c, Q4); s.solve(p, g.c, g.last); if (up > 0.01) { l.orient(p, g.last, TOE.subarray(q, q + 4)); s.solve(p, g.last, g.last); }
    }
  }
  private hands(a: Act, p: Pose, l: Limbs, aim: (s: Spot3, o: V3) => void): void {
    const { P } = l.sk, L = l.armLength + 0.09, sh = l.arm[a.side].a * 3, sg = a.side === 'left' ? 1 : -1, t = a.t;
    if (a.m === 'point' && a.at) {
      const w = env(a, 0.42, 0.45) * a.w; aim(a.at, A); for (let k = 0; k < 3; k++) F[k] = A[k] - P[sh + k]; let yaw = Math.atan2(F[0], F[2]), pitch = Math.atan2(F[1], Math.hypot(F[0], F[2])); yaw = clamp(yaw * sg, -0.6, 1.75) * sg + Math.sin(t * 2.1) * 0.012; pitch = clamp(pitch, -0.9, 1.15) + Math.sin(t * 2.9) * 0.01;
      const cp = Math.cos(pitch), r = L * (0.8 + 0.17 * soft(0.15, 0.42, t) - 0.03 * soft(0.45, 0.8, t)) * Math.min(1, Math.max(0.5, Math.hypot(F[0], F[1], F[2]) / L)); F[0] = Math.sin(yaw) * cp; F[1] = Math.sin(pitch); F[2] = Math.cos(yaw) * cp; for (let k = 0; k < 3; k++) H[k] = P[sh + k] + F[k] * r;
      O[0] = -sg * 0.55 * Math.cos(yaw); O[1] = -0.85; O[2] = sg * 0.55 * Math.sin(yaw); E[0] = sg * 0.5; E[1] = -1; E[2] = -0.2; l.place(p, a.side, H, F, O, w, E, 0.7); l.grip(p, a.side, 0.6, 0.04, 0.95, w);
    } else if (a.m === 'throw') {
      const w = soft(0, 0.3, t) * (1 - soft(1.05, 1.5, t)) * a.w, to = clamp(this.facing(a, aim), -1.1, 1.1), s = Math.sin(to), c = Math.cos(to), k = L / 0.64, r = curve(THROW, t, 1) * k, u = curve(THROW, t, 2) * k, f = curve(THROW, t, 3) * k, th = to + curve(THROW, t, 4), ch = 3 * 3; aim(a.at ?? AHEAD, A); const up = clamp((a.at ? A[1] - 1.3 : 0) / 12, -0.05, 0.25);
      H[0] = P[ch] + s * f - c * r; H[1] = P[ch + 1] + 0.12 + u + up * f; H[2] = P[ch + 2] + c * f + s * r; F[0] = Math.sin(th); F[1] = -0.12; F[2] = Math.cos(th); O[0] = Math.cos(th); O[1] = 0.12; O[2] = -Math.sin(th);
      const b = soft(0.7, 1, t); E[0] = s * (1 - b) - b * 0.3; E[1] = -0.25 - b * 0.7; E[2] = c * (1 - b) - b * 0.3; l.place(p, 'right', H, F, O, w, E, 0.75); if (!this.busy.left) { const g = 0.5 * w * (1 - soft(0.9, 1.4, t)), q = l.arm.left.c * 3; l.reach(p, 'left', P[q] + 0.1 * (1 - b), P[q + 1] + 0.14, P[q + 2] - 0.05 + b * 0.05, g, null); }
    } else if (a.m === 'catch') {
      const ready = soft(0, Math.min(0.35, a.meet * 0.6), t), give = soft(a.meet, a.meet + 0.18, t), hold = soft(a.meet + 0.1, a.meet + 0.6, t), rel = soft(a.meet + 0.65, a.end, t), top = P[3 * 3 + 1]; if (a.at) aim(a.at, A); else { A[0] = 0; A[1] = top; A[2] = 0.5; }
      const go = soft(Math.max(0, a.meet - 0.38), a.meet, t), one = Math.max(soft(0.36, 0.56, Math.abs(A[0] - P[9])), soft(0.32, 0.56, A[1] - top), 1 - soft(0.55, 0.8, A[1]));   // in the middle with both hands, at arm's length and from the ground with one
      let x = A[0] - P[9], y = A[1] - top - 0.08, z = A[2] - P[11]; const d = Math.hypot(x, y, z), far = L * 1.02; if (d > far) { x *= far / d; y *= far / d; z *= far / d; } if (z < 0.12) z = 0.12;
      const cx = P[9] + x * go * (1 - 0.25 * give), cy = top + 0.08 + (-0.12 * (1 - go) + y * go) * (1 - 0.15 * give), cz = P[11] + 0.36 * (1 - go) + z * go * (1 - 0.3 * give), fy = clamp((cy - 1.2) * 0.9, -0.7, 0.9), gap = 0.2 - 0.065 * soft(a.meet - 0.12, a.meet, t);
      const th = clamp(Math.atan2(A[0] - P[l.arm.right.a * 3], Math.max(0.1, A[2] - P[l.arm.right.a * 3 + 2])) * 0.8, -1, 1.2), sn = Math.sin(th), cs = Math.cos(th), fo = clamp((A[1] - 1.15) * 0.8, -0.62, 0.55);
      for (const side of SIDES) {
        if (this.busy[side]) continue; const right = side === 'right', q = right ? -1 : 1, off = right ? 0 : soft(a.meet + 0.18, a.meet + 0.6, t), w = ready * (1 - (right ? rel : off)) * a.w * (right ? 1 : 1 - 0.65 * one), h = right ? hold : 0, u = one * go; H[0] = cx + q * gap; H[1] = cy; H[2] = cz; F[0] = -q * 0.25; F[1] = fy; F[2] = 0.8; O[0] = -q; O[1] = 0; O[2] = 0;
        if (right) { // alone: the palm beside the rim, thumb up, so that the disc lies level in the hand
          H[0] += (A[0] - cs * 0.115 - sn * 0.03 - H[0]) * u; H[1] += (A[1] - H[1]) * u; H[2] += (A[2] + sn * 0.115 - cs * 0.03 - H[2]) * u; F[0] += (sn - F[0]) * u; F[1] += (fo - F[1]) * u; F[2] += (cs - F[2]) * u; O[0] += (cs - O[0]) * u; O[2] += (-sn - O[2]) * u;
          H[0] += (P[0] - 0.3 - H[0]) * h; H[1] += (P[1] + 0.1 - H[1]) * h; H[2] += (P[2] + 0.2 - H[2]) * h; F[0] += (0.25 - F[0]) * h; F[1] += (-0.55 - F[1]) * h; F[2] += (0.8 - F[2]) * h; O[0] += (1 - O[0]) * h; O[2] -= O[2] * h;
        } else if (u > 0) { H[0] += (P[9] + 0.42 - H[0]) * u; H[1] += (P[1] + 0.12 - H[1]) * u; H[2] += (P[2] + 0.14 - H[2]) * u; F[0] += (0.35 - F[0]) * u; F[1] += (-0.6 - F[1]) * u; }   // the other arm keeps the balance
        E[0] = q * 0.7; E[1] = -1; E[2] = -0.1; l.place(p, side, H, F, O, w, E, 0.6); l.grip(p, side, 0.35, 0.25, 0.3, w * (1 - go)); if (right || one < 0.5) l.grip(p, side, 0.55, 0.55, 0.7, w * give);
      }
    } else if (a.m === 'selfie') {
      const w = env(a, 0.55, 0.5) * a.w, hd = 5 * 3, br = Math.sin(t * 1.7) * 0.006; H[0] = P[hd] - 0.17; H[1] = P[hd + 1] + 0.16 + br; H[2] = P[hd + 2] + L * 0.86; P0[0] = P[hd]; P0[1] = P[hd + 1] + 0.08; P0[2] = P[hd + 2] + 0.08; for (let k = 0; k < 3; k++) O[k] = P0[k] - H[k]; F[0] = 0.35; F[1] = 0.94; F[2] = 0.12; E[0] = -0.55; E[1] = -1; E[2] = 0; l.place(p, 'right', H, F, O, w, E, 0.8); l.grip(p, 'right', 0.55, 0.45, 0.5, w);
    } else if (a.m === 'come') {
      const w = env(a, 0.4, 0.45) * a.w, c = 0.5 - 0.5 * Math.cos(clamp((t - 0.3) / 0.62, 0, 2) * Math.PI * 2); H[0] = P[sh] + sg * (0.16 - 0.1 * c); H[1] = P[sh + 1] - 0.26 + 0.17 * c; H[2] = P[sh + 2] + L * (0.72 - 0.34 * c); F[0] = -sg * 0.25; F[1] = 0.1 + 1.1 * c; F[2] = 1 - 0.75 * c; O[0] = -sg * 0.25; O[1] = 1 - 0.55 * c; O[2] = -0.2 - 0.9 * c; E[0] = sg * 0.35; E[1] = -1; E[2] = -0.15; l.place(p, a.side, H, F, O, w, E, 0.7); l.grip(p, a.side, 0.15, 0.15 + 0.3 * c, 0.2 + 0.35 * c, w);
    }
  }
}
const SIDES: Side[] = ['left', 'right'], UN = new Float32Array(4), V = new Float32Array(3), ANK = new Float32Array(6), FOOT = new Float32Array(8), TOE = new Float32Array(8), Q4 = new Float32Array(4), TIP = new Float32Array(4), KNEE = new Float32Array(3);
const env = (a: Act, i: number, o: number): number => soft(0, i, a.t) * (1 - soft(a.end - o, a.end, a.t)), AHEAD: Spot3 = { x: 0, y: 0, z: 0 }, SPOT: Spot3 = { x: 0, y: 0, z: 0 }, NONE = [0, 0, 0];
/** Smile, eyebrows, open mouth. */
const FACE: Record<Kind, number[]> = { wave: [0.8, 0.4, 0.15], point: [0.15, 0.2, 0], nod: [0.35, 0.15, 0], shake: [0, -0.25, 0], shrug: [0.1, 0.8, 0], laugh: [1, 0.2, 0.55], clap: [0.8, 0.2, 0.1], cheer: [1, 0.5, 0.75], throw: [0.25, 0.1, 0], catch: [0.35, 0.4, 0.1], selfie: [0.95, 0.35, 0.08], come: [0.6, 0.4, 0] };
