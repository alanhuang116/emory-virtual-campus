import * as THREE from 'three';
import type { PlayerSystem } from '../../../player/player.ts';
import type { Grasp, Handling, Spot3, Trio } from '../../contracts.ts';
import { bends, PUT, puts, TAKE, takes } from '../bag.ts';
import { frameOf, grasp, held, holding } from '../../hands.ts';
import { EYE, FACE, GRIPS, MIDDLE, type Device, type Grip } from './device.ts';
import { Ease } from './ease.ts';

const clamp = (x: number, a: number, b: number): number => (x < a ? a : x > b ? b : x), soft = (a: number, b: number, x: number): number => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };

/** Where the right hand is, all of it in numbers that can be mixed; from the chest. */
interface Pose { at: Trio; fingers: Trio; palm: Trio; elbow: Trio; w: number }
/** With the hand behind him his elbow goes out to the side. Straight back, as bag.ts has it, no shoulder lets it go so far. */ const OUTWARD: Trio = [-0.9, -0.6, -0.45];
/** On his way from one tree to the next: beside the hip, the arm a little bent (how low, that is a matter of its length); and when he runs. */
const CARRIES: Pose = { at: [-0.28, -0.42, 0.12], fingers: [0.07, -0.8, 0.58], palm: [0.84, 0.26, 0.42], elbow: [-0.4, -0.2, -0.9], w: 1 }, RUNS: Pose = { at: [-0.265, -0.235, 0.2], fingers: [0.16, -0.08, 0.98], palm: [0.95, 0.2, -0.1], elbow: [-0.35, -0.3, -0.9], w: 1 };
/** Before him, so that he can read what stands on it: the middle of the thing from the chest. */
const READ_AT: Trio = [-0.105, 0.015, 0.315];
const mix = (a: ArrayLike<number>, b: ArrayLike<number>, k: number, out: Trio): void => { for (let i = 0; i < 3; i++) out[i] = a[i] + (b[i] - a[i]) * k; };
const blend = (a: Pose, b: Pose, k: number, out: Pose): void => { mix(a.at, b.at, k, out.at); mix(a.fingers, b.fingers, k, out.fingers); mix(a.palm, b.palm, k, out.palm); mix(a.elbow, b.elbow, k, out.elbow); out.w = a.w + (b.w - a.w) * k; }, empty = (): Pose => ({ at: [0, 0, 0], fingers: [0, 0, 1], palm: [0, 1, 0], elbow: [0, -1, 0], w: 1 });
const M = new THREE.Matrix4(), N = new THREE.Matrix4(), X = new THREE.Vector3(), Y = new THREE.Vector3(), Z = new THREE.Vector3(), E = new THREE.Vector3();
interface Bones { animator: { skeleton: { P: Float32Array; J: Float32Array }; limbs: { armLength: number }; anim: { bones: readonly string[] } }; info?: { gender: 'm' | 'f' } }
/** The numbers of the joints that are looked at, once for all: every body has the same ones. */
let REYE = 0, LFOOT = 0, RFOOT = 0;
/** A hand as thirteen numbers: place, fingers, palm, elbow, and how much it is held there. */ const NUM = 13, HERE = new Float64Array(NUM), NEXT = new Float64Array(NUM), flat = (g: Grasp, out: Float64Array): void => { out[12] = g.w ?? 1; for (let i = 0; i < 3; i++) { out[i] = g.at[i]; out[3 + i] = g.fingers[i]; out[6 + i] = g.palm[i]; out[9 + i] = g.elbow![i]; } };
/** The way into the bag, or out of it, with the elbow where a shoulder allows it. */ const into = (t: number, g: Grasp): void => { puts(Math.max(0, t), g); mix(OUTWARD, OUTWARD, 0, g.elbow!); };
/** What his back and his head do while the hand is in the bag, as four numbers. */ const BENT: Handling = { left: null, right: null, head: [0, 0, 0] }, bent = (h: Handling, out: number[]): void => { out[0] = h.twist ?? 0; out[1] = h.side ?? 0; out[2] = h.head![0]; out[3] = h.head![1]; };
/** The tip of the thumb goes to its place on the thing: `k` of the way from where it lies by itself. */
function thumb(g: Grasp, h: Grip, k: number): void { if (k <= 0) { g.thumb = undefined; return; } frameOf(g, M); const { tip: a, loose: b } = h; X.set(b[0] + (a[0] - b[0]) * k, b[1] + (a[1] - b[1]) * k, b[2] + (a[2] - b[2]) * k).applyMatrix4(M).toArray((g.thumb ??= [0, 0, 0])); }

/** Out of his own eyes he would not see it down there. So it comes higher and farther out then: so far before his eyes, below them and to the right; and at the eye it stops short of it, because the lens sees nothing that is nearer than a hand is wide, and his wrist would be cut off. Metres. */
const OWN = { far: 0.31, down: 0.115, /** on a wide screen, and on a telephone held upright */ side: [0.055, 0.006], gap: 0.215 } as const;

/**
 * What his body does with the hypsometer: out of the side pocket, a look at the display, down beside the hip while he walks; up to the right eye with the left hand under it, the head a little to the side and the eyes narrowed; and at last back into the bag.
 * Everything here is written into one `Handling`, which the figure follows; the thing itself lies in the right hand as in life, and nowhere else.
 */
export class Arms {
  readonly plan: Handling = { left: null, right: grasp('chest'), lean: 0, twist: 0, side: 0, head: [0, 0, 0], face: [0, 0, 0], gaze: null, shift: [0, 0, 0] };
  /** 0 beside the hip … 1 at the eye; 0 before his chest … 1 beside the hip; how much of the left hand is under it. */ readonly up = new Ease(); readonly low = new Ease(); private cradle = new Ease();
  doing: 'nothing' | 'takes' | 'has' | 'puts' = 'nothing'; private t = 0; /** The index finger: seconds since it went down on the key. */ private keyT = 9; private left = grasp('head'); private raised = grasp('head'); private gaze: Spot3 = { x: 0, y: 0, z: 0 }; /** The right hand in the last picture, from the chest, and how fast each of its numbers went; and when he began to put the thing away, how far and how fast it was from the way into the bag, when that was and how long it takes to join it. */ private was = new Float64Array(NUM); private rate = new Float64Array(NUM); private gap = new Float64Array(NUM); private pace = new Float64Array(NUM); private begun = 0; private long = 1; /** He had not reached it yet: the hand comes back with nothing in it. */ private empty = false; /** How far the fingers are closed. */ private shut = 0; /** How his back was bent, and how far that was from what the way into the bag asks for. */ private bow = [0, 0, 0, 0]; private bowed = [0, 0, 0, 0]; /** The same of the left one: where it was, from the head, and how fast it goes. */ private lwas: Trio = [0, 0, 0]; private lrate: Trio = [0, 0, 0]; private reading: Pose = empty(); private carrying: Pose = empty(); private pose: Pose = empty(); private hand = grasp('chest');
  /** Seconds he goes on looking at the display. */ private looks = 0; private far: Spot3 = { x: 0, y: 0, z: 0 }; /** What else his eyes may rest on: the tree he has measured. */ admires: Spot3 | null = null; private grip = GRIPS.m; /** 0 … 1: how much of it is done for his own eyes. */ private own = 0;
  constructor(private player: PlayerSystem, private scene: THREE.Scene) {}

  private get bones(): Bones | null { const f = this.player.figure as unknown as Bones | null; return f?.animator?.skeleton ? f : null; }
  takes(): void { this.doing = 'takes'; this.t = 0; this.up.set(0); this.low.set(0); this.cradle.set(0); this.keyT = 9; this.admires = null; this.player.use(this.plan); }
  /** Back into the bag from wherever it is, without a jerk: the hand goes on as it goes and joins the way into the bag (bag.ts) while it moves. From beside the hip that is short; from his eye it comes down before him first; and whoever is only just taking it out turns round. */
  puts(): void {
    if (this.doing === 'puts' || this.doing === 'nothing') return; const { hand: g, was, rate, gap, pace } = this, eye = this.up.x > 0.12, takes = this.doing === 'takes', t = (this.empty = takes && this.t < TAKE.has) ? 1.2 - 1.04 * this.t : takes ? 0.94 * (TAKE.over - this.t) - 0.2 : eye ? -0.15 : this.low.x > 0.5 ? 0.12 : 0; this.long = eye ? 0.5 : this.empty ? 0.3 : 0.4;
    into(t, g); flat(g, HERE); into(t + (t < 0 ? 0 : 0.01), g); flat(g, NEXT); for (let i = 0; i < NUM; i++) { gap[i] = was[i] - HERE[i]; pace[i] = (rate[i] - (NEXT[i] - HERE[i]) / 0.01) * this.long; } bends(Math.max(0, t), true, BENT); bent(BENT, this.bowed); for (let i = 0; i < 4; i++) this.bowed[i] = this.bow[i] - this.bowed[i]; this.doing = 'puts'; this.t = this.begun = t; this.admires = null; this.cradle.go(0, 0.4);
  }
  /** Out of his hands at once. */ drop(): void { if (this.doing !== 'nothing') this.player.use(null); this.doing = 'nothing'; this.up.set(0); this.low.set(0); this.cradle.set(0); this.admires = null; }
  raise(on: boolean, calm: boolean): void { this.up.go(on ? 1 : 0, calm ? 0.42 : on ? 0.64 : 0.6); this.cradle.go(on ? 1 : 0, on ? 0.7 : 0.62); }
  /** He holds it before him and reads what stands on it, for so many seconds; then the hand goes down. */ reads(s: number): void { this.looks = s; this.low.go(0, 0.5); }
  /** The finger goes down on the key. */ press(): void { this.keyT = 0; }
  /** On its way down, out of the picture. */ get sinks(): boolean { return this.doing !== 'nothing' && ((this.low.to > 0.5 && this.low.x > 0.02 && this.low.x < 0.97) || (this.up.to < 0.5 && this.up.x > 0.01)); }
  /** It is before him, or on its way there or back: whoever looks out of his eyes sees it. */ get shown(): boolean { return this.doing !== 'nothing' && (this.low.x < 0.97 || this.up.x > 0.01); }
  get ready(): boolean { return this.doing === 'has'; } get busy(): boolean { return this.doing === 'takes' || this.doing === 'puts'; }
  /** 0 … 1: how far down the key is. */ get key(): number { const t = this.keyT; return soft(0, 0.07, t) * (1 - soft(0.14, 0.3, t)); }

  /** Where his right eye is, in the world; without a figure where it would be. */
  eye(out: THREE.Vector3): THREE.Vector3 { const b = this.bones, p = this.player, o = p.figure?.object3D; if (!b || !o) return out.set(0, 1.62, 0); const i = REYE * 3, P = b.animator.skeleton.P; return out.set(P[i], P[i + 1], P[i + 2]).applyMatrix4(o.matrixWorld); }

  /** One frame further. `yaw` and `pitch`: where the thing aims when it is up; `speed`: metres per second he walks; `first`: one looks out of his own eyes, on a picture so many times as wide as high. Returns true in the frame in which it is back in the bag. */
  update(dt: number, yaw: number, pitch: number, speed: number, device: Device, first: boolean, aspect: number): boolean {
    if (this.doing === 'nothing') { if (device.object.parent) device.object.removeFromParent(); return false; }
    const b = this.bones; if (b) { if (!REYE) { const l = b.animator.anim.bones; REYE = l.indexOf('REye'); LFOOT = l.indexOf('L Foot'); RFOOT = l.indexOf('R Foot'); } this.grip = GRIPS[b.info?.gender ?? 'm']; } const right = this.grip.right;
    const { plan: h } = this, g = h.right!, up = this.up.step(dt), low = this.low.step(dt), cradle = this.cradle.step(dt); this.t += dt; this.keyT += dt; const { t } = this; let inHand = true, closed = 1, thumbed = 1; h.gaze = null; h.left = null; h.lean = h.twist = h.side = 0; h.head!.fill(0); h.face!.fill(0); h.shift!.fill(0); g.from = 'chest'; this.own += (+first - this.own) * (1 - Math.exp(-10 * dt)); this.before(b, speed, aspect);
    if (this.doing === 'takes') {
      takes(t, g); mix(OUTWARD, OUTWARD, 0, g.elbow!); const k = soft(0.8, TAKE.over, t); if (k > 0) this.mixed(g, this.reading, k); bends(t, false, h); bent(h, this.bow); inHand = t >= TAKE.has; closed = this.shut = soft(0.46, 0.68, t); thumbed = soft(0.66, 0.88, t); if (t > 1) h.gaze = this.gaze;
      if (t >= TAKE.over) { this.doing = 'has'; this.looks = 1.15; this.press(); } // he switches it on
    } else if (this.doing === 'puts') {
      thumbed = 1 - soft(PUT.has - 0.26, PUT.has - 0.05, t); closed = 1 - soft(PUT.has - 0.05, PUT.has + 0.12, t); inHand = t < PUT.has && !this.empty; if (this.empty) closed = thumbed = this.shut *= Math.exp(-12 * dt); into(t, g); bends(Math.max(0, t), true, h); const s = (t - this.begun) / this.long; bent(h, this.bow); if (s < 1) this.joins(g, h, s); if (up > 0) this.bears(up, yaw, pitch); if (cradle > 0) { const l = this.left, v = this.lrate, k = Math.exp(-9 * dt); for (let i = 0; i < 3; i++) l.at[i] += (v[i] *= k) * dt; l.w = cradle; h.left = l; } if (t >= PUT.over) { this.drop(); device.object.removeFromParent(); return true; }
    } else {
      this.bow.fill(0); if (this.looks > 0 && up < 0.01) { this.looks -= dt; if (this.looks <= 0) this.low.go(1, 0.75); } else if (up > 0.5) { this.looks = 0; this.low.set(1); }
      blend(this.reading, this.carrying, low, this.pose); this.sets(g, this.pose); if (up > 0 || cradle > 0) this.lifts(dt, up, cradle, yaw, pitch); else if (this.looks > 0 && low < 0.6) h.gaze = this.gaze;
    }
    // The fingers round it; the index finger lies over the key, a little off it.
    const c = g.curl!, key = this.key; for (let i = 0; i < 3; i++) c[i] += (right.curl[i] - c[i]) * closed; c[1] += (0.036 * key - 0.028) * closed; thumb(g, right, thumbed); if (this.admires && up < 0.3 && this.looks <= 0) h.gaze = this.admires;
    { const P = b?.animator.skeleton.P, high = (g.from as Grasp['from']) === 'head' && P; flat(g, HERE); for (let i = 0; i < NUM; i++) { const x = HERE[i] + (high && i < 3 ? high[15 + i] - high[9 + i] : 0); this.rate[i] = dt > 0 ? (x - this.was[i]) / dt : 0; this.was[i] = x; } }
    // The thing lies in the hand as this picture shows it.
    const o = device.object, f = this.player.figure; if (!inHand || !f?.hand) { if (o.parent) o.removeFromParent(); return false; } if (!o.parent) this.scene.add(o); device.press(key);
    held(f.hand('right', M), right, o.matrix); o.updateMatrixWorld(true); device.hang(dt); o.updateMatrixWorld(true); const e = this.gaze; X.copy(FACE).applyMatrix4(o.matrix); e.x = X.x; e.y = X.y; e.z = X.z; return false;
  }
  /** What is left of the place and of the speed that the hand had when he began to put the thing away, `s` (0 … 1) of the way to where nothing is: the way with the least jerk. */
  private joins(g: Grasp, h: Handling, s: number): void { const c = s * s * s, a = 1 - c * (10 - s * (15 - 6 * s)), b = s - c * (6 - s * (8 - 3 * s)), { gap: d, pace: v } = this; for (let i = 0; i < 3; i++) { g.at[i] += d[i] * a + v[i] * b; g.fingers[i] += d[3 + i] * a + v[3 + i] * b; g.palm[i] += d[6 + i] * a + v[6 + i] * b; g.elbow![i] += d[9 + i] * a + v[9 + i] * b; } g.w = clamp((g.w ?? 1) + d[12] * a + v[12] * b, 0, 1); const { bowed: q } = this; h.twist! += q[0] * a; h.side! += q[1] * a; h.head![0] += q[2] * a; h.head![1] += q[3] * a; }
  private sets(g: Grasp, p: Pose): void { mix(p.at, p.at, 0, g.at); mix(p.fingers, p.fingers, 0, g.fingers); mix(p.palm, p.palm, 0, g.palm); mix(p.elbow, p.elbow, 0, (g.elbow ??= [0, 0, 0])); g.w = p.w; }
  private mixed(g: Grasp, p: Pose, k: number): void { mix(g.at, p.at, k, g.at); mix(g.fingers, p.fingers, k, g.fingers); mix(g.palm, p.palm, k, g.palm); mix(g.elbow!, p.elbow, k, g.elbow!); }
  /** Where the hand is when he reads the display, which looks into his eyes; and when he carries it: the arm swings against the legs, and is bent when he runs. */
  private before(b: Bones | null, speed: number, aspect: number): void {
    const { reading: r, carrying: c, hand: h } = this, J = b?.animator.skeleton.J, P = b?.animator.skeleton.P, i = REYE * 3, eyeY = J ? J[i + 1] - J[10] : 0.36, eyeZ = J ? J[i + 2] - J[11] : 0.1; E.set(READ_AT[0], READ_AT[1], READ_AT[2]);
    if (this.own > 0.01) { const p = clamp(this.player.pitch, -0.5, 0.4), d = this.aside(this.player.yaw, 0.6), c = Math.cos(d), n = Math.sin(d), out = OWN.far * Math.cos(p) + OWN.down * Math.sin(p), side = OWN.side[1] + (OWN.side[0] - OWN.side[1]) * soft(0.6, 1.3, aspect); E.lerp(X.set(-n * out - c * side, eyeY + OWN.far * Math.sin(p) - OWN.down * Math.cos(p), eyeZ + c * out - n * side), this.own); } X.set(-E.x, eyeY - E.y, eyeZ - E.z).normalize(); Z.crossVectors(X, Y.set(-0.12, 1, 0.9)).normalize(); Y.crossVectors(Z, X); N.makeBasis(X, Y, Z); X.copy(MIDDLE).applyMatrix4(N); N.setPosition(E.x - X.x, E.y - X.y, E.z - X.z); holding(N, this.grip.right, h);
    mix(h.at, h.at, 0, r.at); mix(h.fingers, h.fingers, 0, r.fingers); mix(h.palm, h.palm, 0, r.palm); r.elbow[0] = -0.4; r.elbow[1] = -0.85; r.elbow[2] = -0.5; CARRIES.at[1] = 0.075 - (b?.animator.limbs.armLength ?? 0.49); const run = soft(2.4, 4.2, speed); blend(CARRIES, RUNS, run, c); const s = P ? clamp((P[LFOOT * 3 + 2] - P[RFOOT * 3 + 2]) * (0.15 + 0.05 * run), -0.1, 0.1) : 0; c.at[2] += s; c.at[1] += Math.abs(s) * 0.12 + s * 0.22; c.fingers[1] += s * 1.3;
  }
  /** Between the hip and the eye. The eyepiece goes to where his eye is in this very picture, so the two stay together while he breathes and leans back. */
  private lifts(dt: number, up: number, cradle: number, yaw: number, pitch: number): void {
    const { plan: h, raised: r, grip } = this, g = h.right!, b = this.bones, fig = this.player.figure; if (!b || !fig) return; const P = b.animator.skeleton.P, i = REYE * 3, d = this.aside(yaw, 0.9), gap = OWN.gap * this.own, cp = Math.cos(pitch), sp = Math.sin(pitch);
    Z.set(-Math.sin(d) * cp, sp, Math.cos(d) * cp); Y.set(Math.sin(d) * sp, cp, -Math.cos(d) * sp); X.crossVectors(Y, Z); N.makeBasis(X, Y, Z); E.copy(EYE).applyMatrix4(N); N.setPosition(P[i] - E.x + Z.x * gap, P[i + 1] - E.y + Z.y * gap, P[i + 2] - E.z + Z.z * gap);
    holding(N, grip.right, r); for (let k = 0; k < 3; k++) r.at[k] -= P[15 + k]; // from the head, wherever it is now
    const k = clamp(up, 0, 1), l = this.left; if (k > 0 || cradle > 0) { g.from = 'head'; for (let q = 0; q < 3; q++) g.at[q] += P[9 + q] - P[15 + q]; }
    // The left one meets it half way up, goes on with it, and lets go of it there again: a hand that stayed at the eye would have it sink through its fingers, one that followed it to the hip would have to hurry.
    if (cradle > 0) { this.way(g, r, k < 0.75 ? 0.5 + Math.max(0, k - 0.25) ** 2 : k, l); holding(held(frameOf(l, M), grip.right, N), grip.left, l); l.w = cradle; thumb(l, grip.left, 1); h.left = l; for (let q = 0; q < 3; q++) { this.lrate[q] = (l.at[q] - this.lwas[q]) / dt; this.lwas[q] = l.at[q]; } } if (k > 0) { this.way(g, r, k, g); mix(g.elbow!, grip.right.elbow, k, g.elbow!); }
    this.bears(up, yaw, pitch);
  }
  /** The eyes on what he aims at; what the neck cannot do the back does. */
  private bears(up: number, yaw: number, pitch: number): void {
    const { plan: h, player: { figure: fig } } = this; if (!fig) return; const cp = Math.cos(pitch), sp = Math.sin(pitch), q = soft(0.1, 0.8, up), back = 0.24 * soft(0.35, 1.15, pitch); h.lean = -back * q; h.shift![2] = -0.05 * back * q; const far = this.far, w = fig.object3D.position, s = 30; far.x = w.x + Math.sin(yaw) * cp * s; far.y = w.y + 1.62 + sp * s; far.z = w.z - Math.cos(yaw) * cp * s; if (up > 0.15) h.gaze = far; const down = clamp(-pitch, -0.6, 0.65); h.head![0] += (-pitch - 0.95 * down + back) * q; h.head![2] -= 0.07 * q; h.face![1] = -0.85 * soft(0.55, 0.95, up); h.side = (h.side ?? 0) - 0.02 * q;
  }
  /** `k` of the way from the one place to the other. It goes out before the chest: a hand does not brush past his chin. */
  private way(a: Grasp, b: Grasp, k: number, out: Grasp): void { mix(a.at, b.at, k, out.at); out.at[2] += Math.sin(Math.PI * k) * 0.1; mix(a.fingers, b.fingers, k, out.fingers); mix(a.palm, b.palm, k, out.palm); }
  /** How far to the right of where his body faces that is, radians, and no more than `most`. */
  private aside(yaw: number, most: number): number { const fig = this.player.figure; if (!fig) return 0; const f = Math.PI - fig.object3D.rotation.y; return clamp(Math.atan2(Math.sin(yaw - f), Math.cos(yaw - f)), -most, most); }
}
