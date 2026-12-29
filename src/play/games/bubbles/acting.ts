import * as THREE from 'three';
import type { PlayerSystem } from '../../../player/player.ts';
import type { Handling, Spot3 } from '../../contracts.ts';
import { grasp } from '../../hands.ts';
import { clamp, DEG, Line, Mover, onto, soft, Spot, stand, type Where } from './moving.ts';
import { BOTTLE, handsOf, WAND, type Hands, type Things } from './things.ts';

/** What the figure must know of itself for this. */
interface Body { animator: { /** Where the visitor looks, from the way he stands: left and down; and where his head has got to. */ lookYaw: number; lookPitch: number; look: ArrayLike<number>; skeleton: { P: Float32Array; D: Float32Array }; mien: Float32Array; face: { pin: readonly number[] | null; smile: number; brow: number; frown: number; open: number } }; info: { id: string; gender: 'f' | 'm' } }
interface Figure extends Body { object3D: THREE.Object3D; hand(s: 'left' | 'right', o: THREE.Matrix4): THREE.Matrix4; /** The same person in what he wears now. */ worn?: { id: string }; figure?: { /** There is a bag on his back. */ carried: boolean } }
const CHEST = 9, HEAD = 15, HEAD_Q = 20, CHEST_Q = 12;
/** From the joint of the head to the front of the lips. */ const LIPS = { f: new THREE.Vector3(0, 0.026, 0.11), m: new THREE.Vector3(0, 0.028, 0.122) } as const;
/** From the lips to the middle of the ring. */ const GAP = 0.08;
/**
 * How far everybody's clothes stand out before the joint of the chest, there where the hands are at work, centimetres, measured on the figures: on mild days, in the coat for the cold, in what is worn in the rain. Whoever is stouter or wears a coat
 * holds everything farther before him and his elbows farther out; otherwise his arms would go through the cloth.
 */
const FRONT: Record<string, readonly [number, number, number]> = { f01: [7, 11, 8], f03: [6, 9, 11], f06: [11, 11, 11], f08: [8, 11, 11], f09: [8, 11, 8], f12: [12, 13, 10], f15: [6, 12, 12], f31: [8, 8, 8], f34: [10, 9, 11], f35: [8, 11, 11], f36: [10, 15, 15], p15: [10, 13, 13], p27: [11, 14, 11], m01: [16, 17, 16], m04: [15, 18, 14], m06: [13, 15, 18], m09: [12, 15, 14], m10: [14, 15, 14], m12: [15, 18, 18], m16: [13, 15, 18], m17: [14, 16, 14], m21: [15, 15, 18], m23: [13, 14, 18], m28: [18, 22, 18], p03: [16, 17, 20], p05: [21, 21, 21], p28: [16, 18, 21] };
const frontOf = (id: string, sex: 'f' | 'm'): number => (FRONT[id.slice(0, 3)]?.[id[3] === 'w' ? 1 : id[3] === 'r' ? 2 : 0] ?? (sex === 'f' ? 11 : 16)) / 100;

/** Where he holds things. The wand: while nothing is done with it, and where he shakes it. */
type Which = 'pocket' | 'hip' | 'open' | 'carry' | 'dip' | 'blow' | 'rests' | 'shake';
/** A wand: its origin, the stem leaning to the left and forward, the axis of the ring turned to the left; degrees. */
function wand(x: number, y: number, z: number, left: number, fore: number, turn: number): THREE.Matrix4 { const a = left * DEG, b = fore * DEG, c = turn * DEG, Y = new THREE.Vector3(Math.sin(a), Math.cos(a) * Math.cos(b), Math.sin(b)).normalize(), Z = new THREE.Vector3(Math.sin(c), 0, Math.cos(c)); Z.addScaledVector(Y, -Z.dot(Y)).normalize(); return new THREE.Matrix4().makeBasis(new THREE.Vector3().crossVectors(Y, Z), Y, Z).setPosition(x, y, z); }
/** Counted from his chest. */
const BODY: Record<Exclude<Which, 'pocket'>, THREE.Matrix4> = { hip: stand(0.28, -0.33, 0.06, 0, -55), open: stand(0.0715, -0.146, 0.311, 12, 6), carry: stand(0.135, -0.215, 0.285), dip: stand(0.075, -0.178, 0.3), blow: stand(0.165, -0.245, 0.285), rests: wand(-0.105, -0.1, 0.3, 36, 26, -4), shake: wand(-0.05, -0.02, 0.34, 40, 20, -20) };
/** Where the bottle comes from: the side pocket of the bag, or, for whoever has none, the pocket of the coat or of the trousers at the hip. The palm lies to the body, the fingers point down, and the bottle is so deep in there that nothing of it is to be seen before the hand draws it out. */
const BAG = { f: stand(0.1, -0.155, -0.28, 0, -110, -18), m: stand(0.115, -0.155, -0.28, 0, -110, -18) } as const, COAT = { f: stand(0.155, -0.37, -0.03, 0, -105, -18, -14), m: stand(0.145, -0.385, -0.03, 0, -105, -18, -14) } as const;
/** And counted from the lens, when he looks out of his own eyes: there everything is held higher and farther out than one would, for the picture ends where the eyes of a real person do not. */
const EYES: Partial<Record<Which, THREE.Matrix4>> = { open: stand(0.053, -0.27, 0.383, 13, 12), carry: stand(0.17, -0.3, 0.44, -4, 2), dip: stand(-0.03, -0.3, 0.389, 14, 14), blow: stand(0.19, -0.335, 0.44, -4, 2), rests: wand(-0.15, -0.19, 0.42, 24, 12, 10), shake: wand(-0.08, -0.13, 0.42, 30, 15, 0) };
/** The ring before the lens while he blows. */ const BEFORE = new THREE.Vector3(0, -0.07, 0.2);
/** In the bottle the stem points down, and the ring looks to his left, for that is how the hand comes from there with the elbow out. Before his own eyes the elbow stays down, out of the picture: then it looks ahead. Radians. */
const DIPPED = 73 * DEG, SEEN = 8 * DEG;
/** The hand on the cap turns from here by so much to either side, and the bottle in the other hand against it; and by so much farther round it takes hold when the elbow stays down, before his own eyes. Radians. */
const TWIST = { mid: 51 * DEG, half: 46 * DEG, bottle: 20 * DEG, low: -49 * DEG };
/** Lips when he blows: open, wide, round, pressed, teeth, smile, brow, frown. Beyond 1 and below 0 the shapes go on in the same direction: that makes a small round mouth of them, on every face. */
const BLOWS = [-0.22, -0.45, 1.65, 0.4, 0, -0.1, 0.1, 0.08];

const M = new THREE.Matrix4(), N = new THREE.Matrix4(), V = new THREE.Vector3(), W = new THREE.Vector3(), X = new THREE.Vector3(), Y = new THREE.Vector3(), Z = new THREE.Vector3(), Q = new THREE.Quaternion(), Q2 = new THREE.Quaternion(), S = new THREE.Vector3(), ONE = new THREE.Vector3(1, 1, 1), E = new THREE.Matrix4(), TURN = new THREE.Euler(0, 0, 0, 'YXZ');
/** From one way of lying in the hand to another one. */
function between(a: THREE.Matrix4, b: THREE.Matrix4, k: number, out: THREE.Matrix4): void { if (k >= 1) { out.copy(b); return; } a.decompose(V, Q, S); b.decompose(W, Q2, S); out.compose(V.lerp(W, k), Q.slerp(Q2, k), ONE); }

export type Doing = 'nothing' | 'takes' | 'has' | 'puts';
/**
 * What his body does with bottle, cap and wand. The bottle comes out of the side pocket of the bag with the left hand, the right one unscrews the cap in three turns, puts it into the pocket at the hip and lifts the wand out of the neck; then he has both, may walk about,
 * dips the ring and holds it before his lips; and in the end everything goes back the same way. Nothing here is a clip: the places of the things are told, the hands follow them, and the figure follows its hands.
 */
export class Acts {
  readonly plan: Handling = { left: grasp('chest'), right: grasp('chest'), lean: 0, twist: 0, side: 0, head: [0, 0, 0], shift: [0, 0, 0], face: [0, 0, 0], gaze: null };
  doing: Doing = 'nothing'; private bottle: 'away' | 'hand' = 'away'; private cap: 'on' | 'hand' | 'away' = 'on'; private wand: 'in' | 'hand' = 'in'; /** The ring is in the neck or below it. */ private inside = true;
  private left = new Mover(); private right = new Mover(); /** Lean, twist, side; head down, left, tilted; hips left, up, forward. */ private post = new Line([0, 0, 0, 0, 0, 0, 0, 0, 0]); /** The right hand on the cap and the bottle under it, radians; how far the fingers are off the cap. */ private turns = new Line([0, 0]); private off = new Line([0]); /** How far he is before the lips with the ring, and how much of that the bobbing of the walk still moves. */ private near = new Line([0]); private lips01 = new Line([0]); private grin = new Line([0.12]);
  /** 0 … 1: how far the cap is unscrewed; how it stands on the neck, and how it lay in the hand when that closed. */ private loose = 0; private capTurn = 0; private capIn = 0; private grips = false; private twirl = new Line([0]); private lastTurn = 0;
  /** Seconds since the wand, the cap and the bottle changed hands. */ private since = { wand: 9, cap: 9 };
  private agenda: { t: number; f: () => void }[] = []; private clock = 0; private h: Hands = handsOf('f'); private sex: 'f' | 'm' = 'f';
  /** The bottle, in the frame that counts now. */ private B = new THREE.Matrix4(); private L = new Spot(); private R = new Spot(); /** His lips, and the way he blows, from the chest. */ private lips = new THREE.Vector3(0.01, 0.26, 0.09); private lipsV = new THREE.Vector3(); readonly way = new THREE.Vector3(0, 0, 1); /** Where he wants to blow: radians to the left of where he stands, and up. */ aside = 0; up = 0.06; private aLeft = 0; private aUp = 0.06; private vLeft = 0; private vUp = 0;
  /** The ring as this picture shows it: its middle, and the way it looks. */ readonly ring = new THREE.Vector3(); readonly axis = new THREE.Vector3(0, 0, 1); private fresh = true;
  /** The lens when it stands in for his eyes, otherwise null; how much that counts; where it is, from the chest, and which way it looks: left and up. */ lens: THREE.Camera | null = null; private had = false; private mine = new Line([0]); private own = 0; private eye = new THREE.Vector3(); private eyeLeft = 0; private eyeUp = 0; /** On a phone held upright the ring is held a little higher before the lens, and two fingers' breadth to the left: the buttons lie below and at the right. */ private higher = 0;
  /** What his eyes are on; null: wherever the visitor looks. */ private looks: 'free' | 'bottle' | 'cap' | 'pocket' | 'ring' | 'far' | 'given' = 'free'; private spot: Spot3 = { x: 0, y: 0, z: 0 }; /** Something in the air that he looks after. */ readonly after = new THREE.Vector3(); private sees = 0;
  /** His head goes where his eyes want to be as a head does: it starts softly, is fastest half way and comes to rest. Left and up from the way he stands, radians, and how fast. */ private gaze = { on: false, l: 0, u: 0, vl: 0, vu: 0 };
  private bobY = 0; private bobX = 0; private slowY = 0; private slowX = 0; private sway = 0; private pin: number[] = [0, 0, 0, 0, 0, 0, 0, 0]; private breath = new Line([0]); /** Air that is on its way out now, 0 … 1. */ blows = 0; private flow = 0;
  /** How far his clothes stand out, metres; how much farther than those of the slimmest: 0 … 1.7; whether he has a bag. */ private front = 0.11; private broad = 0; private bagged = true;
  private W = new THREE.Matrix4(); private C = new THREE.Matrix4(); private HL = new THREE.Matrix4(); private HR = new THREE.Matrix4();
  constructor(private player: PlayerSystem, readonly things: Things) {}

  private get body(): Figure | null { const f = this.player.figure as unknown as Partial<Figure> | null; return f?.animator?.skeleton && f.hand ? (f as Figure) : null; }

  // ---- places ----------------------------------------------------------------------------------------------------------------
  /** One of the places as it counts now. `k`: how much of it goes up and down with the view. */
  private spotOf(which: Which, out: THREE.Matrix4, k = 0.45): THREE.Matrix4 {
    if (which === 'pocket') { const b = this.body; out.copy((this.bagged ? BAG : COAT)[this.sex]); if (!this.bagged) { if (this.sex === 'm') out.elements[12] += 0.03 * this.broad; } else if (b) { const D = b.animator.skeleton.D; /* the bag turns with his back */ out.premultiply(M.makeRotationFromQuaternion(Q.set(D[CHEST_Q], D[CHEST_Q + 1], D[CHEST_Q + 2], D[CHEST_Q + 3]))); } return out; }
    out.copy(BODY[which]); if (which === 'hip') { out.elements[12] += 0.015 * this.broad; return out; } out.elements[14] += this.ahead; const e = EYES[which]; if (this.own <= 0 || !e) return out; M.makeRotationFromEuler(TURN.set(-this.eyeUp * k, this.eyeLeft, 0)).setPosition(this.eye).multiply(e); between(out, M, this.own, out); return out;
  }
  private get ahead(): number { return Math.max(0, this.front - 0.11); }
  /** So far round the trunk goes a hand on its way between the hip and what is before the chest: it is the elbow that bends, and the hand swings out and forward. To the left (1), to the right (-1). */ private round(side: 1 | -1): THREE.Vector3 { const a = this.ahead; return new THREE.Vector3(side * (0.085 + 0.3 * a), -0.03, 0.085 + 0.3 * a); }
  private measure(b: Figure, k: number): void { this.sex = b.info.gender; this.bagged = b.figure?.carried ?? true; this.front += (frontOf(b.worn?.id ?? b.info.id, this.sex) - this.front) * k; this.broad = clamp(this.sex === 'f' ? (this.front - 0.06) / 0.056 : (this.front - 0.13) / 0.08, 0, 1.7); }
  /** Arms that hang down. */ private restL: Where = (o) => { o.p.set(0.27, -0.42, 0.02); o.q.setFromRotationMatrix(M.makeBasis(X.set(0, 0.1, 1), Y.set(0.05, -0.98, 0.18), Z.set(-1, 0, 0.05))).normalize(); o.c[0] = o.c[1] = o.c[2] = 0.2; o.t.copy(this.h.free.left); o.e.set(0.65, -0.2, -0.75); o.w = 0; };
  private restR: Where = (o) => { o.p.set(-0.27, -0.42, 0.02); o.q.setFromRotationMatrix(M.makeBasis(X.set(0, 0.1, 1), Y.set(-0.05, -0.98, 0.18), Z.set(1, 0, 0.05))).normalize(); o.c[0] = o.c[1] = o.c[2] = 0.2; o.t.copy(this.h.free.right); o.e.set(-0.65, -0.2, -0.75); o.w = 0; };
  /** The left hand with the bottle at one of its places. */ private at(which: Which, open = 0): Where { return (o) => { this.spotOf(which, N, which === 'blow' ? 0.8 : 0.45); if (which === 'open') N.multiply(M.makeRotationY(this.turns.now[1])); onto(N, this.h.bottle, o, open, this.h.free.left); if (which === 'pocket') { if (this.bagged) o.e.set(0.85, 0.1, -0.5); else o.e.set(0.5, -0.1, -0.85); if (open) o.p.addScaledVector(V.set(0, 0, 1).applyQuaternion(o.q), -0.045 * open); } else if (which === 'hip') o.e.set(0.55, -0.2, -0.8); else { const a = this.broad + (which === 'open' || which === 'dip' ? 1 : 0); V.copy(o.e); o.e.set(0.22 + 0.21 * a, -0.66 + 0.04 * a, -0.72 + 0.15 * a).lerp(V, this.own); } }; }
  private pocketOpen = this.at('pocket', 1); private pocket = this.at('pocket'); private hip = this.at('hip'); private open = this.at('open'); private carry = this.at('carry'); private dips = this.at('dip'); private low = this.at('blow');
  /** The right hand on the cap, so high over its seat. */ private onCap(lift: number, open: number): Where { return (o) => { const [a, b] = this.turns.now, r = this.off.now[0], f = clamp((a - TWIST.mid) / TWIST.half, -1, 1); N.copy(this.B).multiply(M.makeRotationY(a - b + TWIST.low * this.own).setPosition(0, BOTTLE.seat + BOTTLE.rise * this.loose + lift + 0.007 * r, 0)); onto(N, this.h.cap, o, Math.max(open, 0.42 * r), this.h.free.right); if (f < 0) o.e.set(-0.85 - 0.13 * f, -0.45 + 0.17 * f, 0.2 - 0.09 * f); else o.e.set(-0.85 - 0.08 * f, -0.45 + 0.52 * f, 0.2 + 0.14 * f); if (this.own > 0) o.e.lerp(f < 0 ? V.set(-0.68 - 0.24 * f, -0.56 + 0.14 * f, 0.47 - 0.04 * f) : V.set(-0.68 - 0.24 * f, -0.56 + 0.33 * f, 0.47 - 0.17 * f), this.own); }; }
  private capOver = this.onCap(0.045, 1); private capNear = this.onCap(0.012, 0.8); private capAt = this.onCap(0, 0); private capUp = this.onCap(0.05, 0);
  /** Beside the right hip, where trousers have their pocket; the palm to the body. */ private hipR = (open: number): Where => (o) => { o.p.set(this.sex === 'm' ? -0.225 - 0.03 * this.broad : -0.225, -0.4, 0.045); o.q.setFromRotationMatrix(M.makeBasis(X.set(0.05, 0.3, 0.95), Y.set(0.1, -0.95, 0.3), Z.set(1, 0.12, -0.05))).normalize(); const c = this.h.cap; for (let i = 0; i < 3; i++) o.c[i] = c.curl[i] * (1 - 0.7 * open) + 0.05; o.t.copy(c.thumb).lerp(this.h.free.right, open); o.e.set(-0.6, -0.1, -0.8); o.w = 1; };
  private hipShut = this.hipR(0); private hipOpen = this.hipR(1);
  /** The right hand on the wand while that stands so high over the bottom of the bottle. */ private inNeck(y: number, open = 0, lift = 0): Where { return (o) => { N.copy(this.B).multiply(this.stem(y)); onto(N, this.h.wand, o, open, this.h.free.right); if (lift) o.p.addScaledVector(V.set(0, 1, 0).transformDirection(this.B), lift); o.e.set(-0.78, -0.45, 0.35); if (this.own > 0) o.e.lerp(V.set(-0.4, -0.84, 0.36), this.own); }; }
  /** The wand in the bottle, so high over its bottom. */ private stem(y: number): THREE.Matrix4 { const a = DIPPED + (SEEN - DIPPED) * this.own, c = Math.cos(a), s = Math.sin(a); return M.set(-c, 0, s, 0, 0, -1, 0, y, s, 0, c, 0, 0, 0, 0, 1); }
  private neckOver = this.inNeck(WAND.stands, 1, 0.055); private neckAt = this.inNeck(WAND.stands); private neckOff = this.inNeck(WAND.stands, 1, 0.012); private dipLow = this.inNeck(WAND.dips); private dipOver = this.inNeck(BOTTLE.rim + WAND.ring + WAND.edge + 0.014);
  private rests: Where = (o) => { onto(this.spotOf('rests', N), this.h.wand, o); o.e.set(-0.45, -0.88, 0.05); }; private shakes: Where = (o) => { onto(this.spotOf('shake', N), this.h.wand, o); o.e.set(-0.5, -0.84, 0.1); };
  /** The wand with its ring before the lips, square to the way he blows, the stem coming up from the right. */
  private mouth(out: THREE.Matrix4): THREE.Matrix4 { const d = this.way, gap = GAP, a = 31 * DEG; V.copy(this.lips).addScaledVector(d, gap); if (this.own > 0) { W.copy(BEFORE); W.x += 0.6 * this.higher; W.y += this.higher; V.lerp(W.applyEuler(TURN.set(-this.eyeUp, this.eyeLeft, 0)).add(this.eye), this.own); } Y.set(Math.sin(a), Math.cos(a), 0); Y.addScaledVector(d, -Y.dot(d)).normalize(); X.crossVectors(Y, d); return out.makeBasis(X, Y, d).setPosition(V.addScaledVector(Y, -WAND.ring)); }
  private before: Where = (o) => { onto(this.mouth(N), this.h.wand, o); const a = this.broad, k = this.own, x = -0.4 * this.way.x; o.e.set(-0.3 - 0.3 * a + x, -0.93 + 0.13 * a, 0.05 + 0.1 * a); if (k > 0) o.e.lerp(V.set(-0.16 + x, -0.97, 0.05), k); };

  // ---- what he does ----------------------------------------------------------------------------------------------------------
  private then(after: number, f: () => void): void { this.agenda.push({ t: this.clock + after, f }); }
  private stop(): void { this.agenda.length = 0; for (const x of [this.left, this.right, this.post, this.turns, this.off, this.near, this.lips01, this.breath, this.twirl]) x.stop(); }
  private pose(T: number, after: number, lean = 0, twist = 0, side = 0, down = 0, left = 0, tilt = 0, sx = 0, sy = 0, sz = 0): void { this.post.go(T, after, lean, twist, side, down, left, tilt, sx, sy, sz); }

  /** Out of the bag, open, the wand in his hand: seconds until that is so. */
  takes(): number {
    this.reset(); { const b = this.body; if (b) this.measure(b, 1); } const far = this.bagged ? 1 : 0.35, by = this.round(-1); this.doing = 'takes'; this.left.set(this.restL); this.right.set(this.restR); this.player.use(this.plan); const { left: l, right: r } = this;
    // the left hand goes round behind him, or to his hip if he has no bag, closes, and draws the bottle out
    l.go(this.pocketOpen, 0.5); l.go(this.pocket, 0.2, 0.43); this.then(0.4, () => this.heard('bag')); this.then(0.62, () => { this.bottle = 'hand'; }); l.go(this.hip, 0.46, 0.6); l.go(this.open, 0.56, 0.88);
    this.pose(0.55, 0, 0.02, 0.2 * far, 0.06 * far, 0.17, 0.24); this.pose(0.6, 0.62, 0.05, -0.03, 0, 0.12, 0); this.looks = 'free'; this.then(0.85, () => { this.looks = 'cap'; });
    // the right one comes to the cap; three turns, and between them it takes hold anew
    r.go(this.capOver, 0.62, 0.78, by); r.go(this.capAt, 0.26, 1.22); this.turns.set(TWIST.mid - TWIST.half, TWIST.bottle); this.off.set(0); let t = this.unscrews(1.46);
    // off it comes, and into the pocket at the hip
    r.go(this.capUp, 0.28, t - 0.02); this.then(t, () => { this.takesCap(); }); this.twirl.go(0.24, t - 0.03, 84 * DEG); r.go(this.hipShut, 0.5, t + 0.14, by); this.pose(0.45, t + 0.1, 0.02, -0.06, -0.02, 0.1, -0.12); this.then(t + 0.62, () => { this.cap = 'away'; }); r.go(this.hipOpen, 0.16, t + 0.56); l.go(this.dips, 0.55, t + 0.2); this.then(t + 0.34, () => { this.looks = 'pocket'; }); this.then(t + 0.58, () => { this.looks = 'bottle'; });
    // two fingers into the neck, and the wand comes up with its first film
    t += 0.66; r.go(this.neckOver, 0.56, t, by); r.go(this.neckAt, 0.24, t + 0.46); this.pose(0.5, t, 0.05, 0, 0, 0.14, 0); return this.draws(t + 0.72);
  }
  /** Three turns of the cap from `t` on; returns when they are done. `on`: it is screwed on again, and for that two are enough. */ private thread = 3;
  private unscrews(t: number, on = false): number {
    const a = TWIST.mid - TWIST.half, b = TWIST.mid + TWIST.half, c = TWIST.bottle, u = this.turns, o = this.off, [from, to, x, y] = on ? [b, a, -c, c] : [a, b, c, -c], n = on ? 2 : 3; this.then(t, () => { this.thread = n; });
    for (let i = 0; i < n; i++) { this.then(t, () => { this.grips = true; this.lastTurn = this.turns.now[0] - this.turns.now[1]; }); u.go(0.36, t, to, y); this.then(t + 0.03, () => this.heard('twist')); t += 0.35; if (i < n - 1) { this.then(t, () => { this.grips = false; }); o.go(0.12, t - 0.01, 1); u.go(0.24, t + 0.01, from, x); o.go(0.14, t + 0.14, 0); t += 0.27; } } return t;
  }
  private takesCap(): void { this.grips = false; const [a, b] = this.turns.now; this.capIn = this.capTurn - (a - b + TWIST.low * this.own); this.cap = 'hand'; this.since.cap = 0; this.loose = 1; this.twirl.set(0); this.heard('off'); }
  /** The hand has closed on the wand in the neck: up it comes. */
  private draws(t: number): number { this.then(t - 0.02, () => { this.wand = 'hand'; this.since.wand = 0; }); this.right.go(this.dipOver, 0.46, t); this.then(t + 0.34, () => { this.inside = false; this.drawn(); }); this.then(t + 0.4, () => { this.doing = 'has'; this.sights(1.5); }); return t + 0.42; }
  /** A look at the film in the ring, and up again. */ private sights(s: number): void { this.looks = 'ring'; this.sees = s; }
  /** The ring has just come out of the liquid: there is a film in it. */ drawn: () => void = () => undefined; /** The ring is under the liquid. */ dipped: () => void = () => undefined; /** Drops fly off the wand. */ shaken: () => void = () => undefined; /** Something else is to be heard: the bag, the cap on its thread, the cap off, the wand back in the bottle. */ heard: (what: 'bag' | 'twist' | 'off' | 'in') => void = () => undefined; /** Where his lips are, in the world. */ readonly lips0 = new THREE.Vector3();

  /** The ring before his lips. Seconds until it is there. */
  raises(quick = false): number { const T = quick ? 0.3 : 0.5; this.right.go(this.before, T); this.left.go(this.low, 0.55); this.pose(0.5, 0, 0.015, 0, 0, -0.02, 0, 0, 0, 0.004, -0.008); this.near.go(T, 0, 1); this.looks = 'far'; return T; }
  /** Down again, both before him. */
  lowers(after = 0): void { this.right.go(this.rests, 0.7, after); this.left.go(this.carry, 0.7, after); this.pose(0.8, after); this.near.go(0.5, after, 0); }
  /** The ring into the liquid and out again; returns when it is out. */
  redips(): number {
    const r = this.right, over = 0.5; r.go(this.dipOver, over); this.left.go(this.dips, over); this.near.go(0.3, 0, 0); this.pose(0.45, 0, 0.045, 0, 0, 0.16, 0); this.looks = 'bottle'; r.go(this.dipLow, 0.3, over - 0.05); this.then(over, () => { this.inside = true; }); this.then(over + 0.2, () => this.dipped()); const t = over + 0.36; r.go(this.dipOver, 0.36, t); this.then(t + 0.27, () => { this.inside = false; this.drawn(); this.sights(1); }); return t + 0.33;
  }
  /** A little turn of the wrist: that closes the neck of a large bubble. */ snaps(): void { this.snap = this.clock; } private snap = -9;
  /** Air in; `T` seconds. */ breathesIn(T: number): void { this.breath.go(T, 0, 1); this.lips01.go(T * 0.75, T * 0.3, 1); }
  /** And out, for as long as `blows` says so. */ breathesOut(on: boolean): void { this.breath.stop(); if (on) this.breath.go(1.6, 0, -0.35); else { this.breath.go(0.7, 0.05, 0); this.lips01.go(0.35, 0.03, 0); this.looks = 'given'; this.sees = 3; } }
  /** He looks after something for so many seconds. */ watches(s: number): void { this.looks = 'given'; this.sees = s; }

  /** Everything back into the bag from wherever it is now. Returns the seconds until the hands are free again. */
  puts(): number {
    this.stop(); this.doing = 'puts'; this.near.go(0.3, 0, 0); this.lips01.go(0.3, 0, 0); this.breath.go(0.4, 0, 0); const { left: l, right: r } = this, far = this.bagged ? 1 : 0.35, by = this.round(-1); let t = 0, { cap } = this;
    if (this.bottle === 'away') { l.go(this.restL, 0.5); r.go(this.restR, 0.5, 0, by); this.pose(0.5, 0); this.looks = 'free'; this.then(0.5, () => this.free()); return 0.5; }
    if (this.wand === 'hand') { // a little shake for the drops, and back to where it lives
      if (!this.inside) { r.go(this.shakes, 0.42); l.go(this.dips, 0.6, 0.1); this.pose(0.5, 0, 0.03, 0, 0, 0.12, -0.04); this.sights(9); t = 0.4; this.flicks = this.clock + t; this.then(t + 0.1, () => this.shaken()); t += 0.42; r.go(this.dipOver, 0.46, t); this.then(t + 0.1, () => { this.looks = 'bottle'; }); t += 0.42; } else { l.go(this.dips, 0.4); this.looks = 'bottle'; }
      this.then(t + 0.05, () => { this.inside = true; }); r.go(this.neckAt, 0.36, t); t += 0.36; this.then(t, () => { this.wand = 'in'; this.since.wand = 0; this.heard('in'); }); r.go(this.neckOff, 0.14, t); t += 0.1;
    }
    if (cap === 'away') { r.go(this.hipOpen, 0.5, t, by); this.pose(0.45, t, 0.02, -0.06, -0.02, 0.1, -0.12); this.then(t + 0.2, () => { this.looks = 'pocket'; }); r.go(this.hipShut, 0.16, t + 0.44); this.then(t + 0.6, () => { this.cap = 'hand'; this.capIn = 0; this.since.cap = 9; this.looks = 'cap'; }); t += 0.6; cap = 'hand'; }
    if (cap === 'hand') { l.go(this.open, 0.5, t); this.turns.stop(); this.turns.go(0.3, t, TWIST.mid + TWIST.half, -TWIST.bottle); this.off.go(0.1, 0, 0); r.go(this.capUp, 0.5, t, by); r.go(this.capAt, 0.24, t + 0.42); this.pose(0.45, t, 0.05, 0, 0, 0.13, 0); t += 0.66; this.then(t - 0.01, () => { const [a, b] = this.turns.now; this.cap = 'on'; this.capTurn = this.capIn + a - b + TWIST.low * this.own; this.since.cap = 9; this.loose = 1; }); t = this.unscrews(t, true); }
    else if (this.loose > 0 || this.grips) { this.grips = false; this.off.go(0.1, 0, 0); r.go(this.capAt, 0.2, t); this.turns.go(0.24, t, TWIST.mid + TWIST.half, -TWIST.bottle); t = this.unscrews(t + 0.24, true); }
    // the right hand lets go, the left one takes it round to where it came from
    this.then(t, () => { this.grips = false; this.loose = 0; this.looks = 'free'; }); r.go(this.capNear, 0.12, t); r.go(this.restR, 0.6, t + 0.06, by); this.turns.go(0.3, t + 0.05, TWIST.mid, 0); l.go(this.hip, 0.5, t + 0.05); l.go(this.pocket, 0.5, t + 0.42); this.pose(0.6, t + 0.2, 0.02, 0.2 * far, 0.06 * far, 0.12, 0.24); this.then(t + 0.8, () => this.heard('bag')); this.then(t + 0.94, () => { this.bottle = 'away'; }); l.go(this.pocketOpen, 0.2, t + 0.9); l.go(this.restL, 0.6, t + 1.02); this.pose(0.6, t + 1); this.then(t + 1.6, () => this.free()); return t + 1.6;
  }
  private flicks = -9;
  /** The bottle is back in the bag. */ get stowed(): boolean { return this.doing === 'puts' && this.bottle === 'away'; }
  private free(): void { this.player.use(null); this.doing = 'nothing'; this.unpin(); }
  /** Empty hands at once. */ drop(): void { if (this.doing !== 'nothing') this.player.use(null); this.unpin(); this.reset(); this.things.show(false, false, false); }
  private unpin(): void { const b = this.body; if (b) b.animator.face.pin = null; }
  private reset(): void { this.agenda.length = 0; this.doing = 'nothing'; this.bottle = 'away'; this.cap = 'on'; this.wand = 'in'; this.inside = true; this.loose = this.capTurn = this.capIn = 0; this.grips = false; this.looks = 'free'; this.blows = this.flow = 0; this.flicks = this.snap = -9; this.own = 0; this.had = false; this.mine.set(0); this.since.wand = this.since.cap = 9; this.post.set(0, 0, 0, 0, 0, 0, 0, 0, 0); this.turns.set(TWIST.mid, 0); this.off.set(0); this.near.set(0); this.lips01.set(0); this.breath.set(0); this.twirl.set(0); this.gaze.on = false; this.fresh = true; }
  /** The ring is where he blows. */ get aimed(): boolean { return this.near.now[0] > 0.985; }

  /** One frame further: what the figure is to do in the next picture, and where the things are in this one. */
  update(dt: number): void {
    const b = this.body; if (this.doing === 'nothing' || !b) { this.things.show(false, false, false); return; } this.clock += dt; this.measure(b, this.fresh ? 1 : 1 - Math.exp(-3 * dt)); this.h = handsOf(this.sex);
    const A = this.agenda; for (let i = 0; i < A.length; i++) if (A[i].t <= this.clock) { const e = A[i]; A.splice(i--, 1); e.f(); if ((this.doing as Doing) === 'nothing') return; }
    this.since.wand += dt; this.since.cap += dt; this.left.step(dt); this.right.step(dt); this.off.step(dt); const post = this.post.step(dt), turns = this.turns.step(dt), near = this.near.step(dt)[0], lips = this.lips01.step(dt)[0], breath = this.breath.step(dt)[0], twirl = this.twirl.step(dt)[0];
    if (this.grips && this.cap === 'on') { const now = turns[0] - turns[1], d = now - this.lastTurn; this.lastTurn = now; this.capTurn += d; this.loose = clamp(this.loose + d / (this.thread * 2 * (TWIST.half + TWIST.bottle)), 0, 1); }
    this.head(dt, b); this.B.multiplyMatrices(this.left.read(this.L).matrix(M), this.h.bottle.thing); this.right.read(this.R); this.drive(dt, b, post, near, lips, breath); this.place(b, twirl);
  }
  /** His lips, from the chest, as the last picture had them; and the way he blows, which follows his wish as a head turns. When he looks after a bubble the ring stays where the lips have been. */
  private head(dt: number, b: Figure): void {
    const { P, D } = b.animator.skeleton; if (this.looks === 'far' || this.near.now[0] < 0.02) { Q.set(D[HEAD_Q], D[HEAD_Q + 1], D[HEAD_Q + 2], D[HEAD_Q + 3]); V.copy(LIPS[this.sex]).applyQuaternion(Q); V.x += P[HEAD] - P[CHEST]; V.y += P[HEAD + 1] - P[CHEST + 1]; V.z += P[HEAD + 2] - P[CHEST + 2]; if (this.fresh) { this.lips.copy(V); this.lipsV.set(0, 0, 0); } else { const w = 15, h = Math.min(dt, 0.04); this.lipsV.addScaledVector(V.sub(this.lips), w * w * h).multiplyScalar(1 / (1 + 2 * w * h)); } } else this.lipsV.multiplyScalar(Math.exp(-16 * dt)); this.lips.addScaledVector(this.lipsV, dt);
    const l = this.lens; if (!!l !== this.had) { this.had = !!l; if (this.fresh) this.mine.set(l ? 1 : 0); else this.mine.go(0.5, 0, l ? 1 : 0); } this.own = clamp(this.mine.step(dt)[0], 0, 1);
    if (l) { N.copy(b.object3D.matrixWorld).invert().multiply(l.matrixWorld); this.eye.setFromMatrixPosition(N); this.eye.x -= P[CHEST]; this.eye.y -= P[CHEST + 1]; this.eye.z -= P[CHEST + 2]; const e = N.elements, h = Math.hypot(e[8], e[9], e[10]); this.eyeLeft = clamp(Math.atan2(-e[8], -e[10]), -0.9, 0.9); this.eyeUp = clamp(Math.asin(clamp(-e[9] / h, -1, 1)), -0.9, 0.9); this.higher += (0.03 * (1 - clamp(((l as THREE.PerspectiveCamera).aspect - 0.5) / 0.8, 0, 1)) - this.higher) * (this.own < 0.02 ? 1 : 1 - Math.exp(-5 * dt)); }
    const w = this.own > 0.5 ? 26 : 11, h = Math.min(dt, 0.03), g = 1 / (1 + 2 * w * h); this.vLeft = (this.vLeft + (clamp(this.aside, -0.75, 0.75) - this.aLeft) * w * w * h) * g; this.aLeft += this.vLeft * h; this.vUp = (this.vUp + (clamp(this.up, -0.5, 0.7) - this.aUp) * w * w * h) * g; this.aUp += this.vUp * h; const c = Math.cos(this.aUp); this.way.set(Math.sin(this.aLeft) * c, Math.sin(this.aUp), Math.cos(this.aLeft) * c);
  }
  /** The numbers for the figure. */
  private drive(dt: number, b: Figure, post: Float32Array, near: number, lips: number, breath: number): void {
    const { plan: h, L, R } = this, { P } = b.animator.skeleton, sp = this.player.motor.speed; this.flow += ((this.blows > 0 ? 1 : 0) - this.flow) * (1 - Math.exp(-9 * dt)); const inn = Math.max(0, breath), out = Math.max(0, -breath) + 0.25 * this.flow;
    // the hands are steadier than the trunk: a full cup does not go up and down with every step
    this.slowY = this.fresh ? P[CHEST + 1] : this.slowY + (P[CHEST + 1] - this.slowY) * (1 - Math.exp(-2.6 * dt)); this.slowX = this.fresh ? P[CHEST] : this.slowX + (P[CHEST] - this.slowX) * (1 - Math.exp(-2.6 * dt)); this.fresh = false; this.bobY = clamp(P[CHEST + 1] - this.slowY, -0.05, 0.05); this.bobX = clamp(P[CHEST] - this.slowX, -0.05, 0.05);
    const w = this.sway += dt, free = 1 - near, y = -0.6 * this.bobY, x = -0.45 * this.bobX, go = Math.min(1, sp / 2), quiet = 0.0022 + 0.002 * go; L.p.y += y; L.p.x += x + quiet * Math.sin(w * 0.9 + 1); L.p.z += quiet * Math.sin(w * 1.3); const own = free * (this.inside && this.wand === 'hand' ? 0 : 1); R.p.y += y * free + quiet * own * Math.sin(w * 1.1 + 2); R.p.x += x * free + 1.4 * quiet * own * Math.sin(w * 0.8); R.p.z += quiet * own * Math.sin(w * 1.5 + 4);
    const f = this.clock - this.flicks; if (f > 0 && f < 0.42) { const k = Math.sin(Math.PI * clamp(f / 0.42, 0, 1)), a = Math.sin(f * 2 * Math.PI / 0.2) * 0.34 * k; R.q.premultiply(Q.setFromAxisAngle(X.set(1, 0, 0.25).normalize(), a)); R.p.y -= 0.012 * Math.sin(f * 2 * Math.PI / 0.2) * k; } const g = (this.clock - this.snap) / 0.46; if (g > 0 && g < 1) { const k = Math.sin(Math.PI * g) ** 2; R.q.premultiply(Q.setFromAxisAngle(X.set(1, 0, 0), 0.26 * k)); R.p.y -= 0.008 * k; }
    L.to(h.left!); R.to(h.right!); h.lean = post[0] - 0.05 * inn + 0.05 * out; h.twist = post[1] + 0.35 * this.aLeft * near; h.side = post[2]; const q = h.head!, seen = 1 - this.own; q[0] = (post[3] - 0.05 * inn + 0.03 * out) * seen; q[1] = post[4] * seen; q[2] = post[5] * seen; const s = h.shift!; s[0] = post[6]; s[1] = post[7] + 0.006 * inn - 0.003 * out; s[2] = post[8] - 0.008 * inn + 0.012 * out;
    const m = h.face!; m[0] = this.grin.step(dt)[0]; m[1] = 0.2 * inn; m[2] = 0; const F = b.animator.face; if (lips > 0.002) { const sm = F.smile, n = this.pin, glad = Math.max(0, sm - 0.55); n[0] = F.open; n[1] = glad * 0.55; n[2] = 0; n[3] = 0; n[4] = glad * 0.3; n[5] = sm * 1.55; n[6] = Math.max(0, F.brow); n[7] = Math.max(F.frown, -F.brow, glad * 0.5); for (let i = 0; i < 8; i++) n[i] += (BLOWS[i] - n[i]) * lips; n[0] += 0.75 * inn * (1 - inn) * lips; F.pin = n; } else if (F.pin) F.pin = null;
    // his eyes
    const e = this.spot, o = b.object3D.matrixWorld; let on = true; if (this.sees > 0 && (this.looks === 'given' || this.looks === 'ring') && (this.sees -= dt) <= 0) this.looks = 'free';
    switch (this.looks) { case 'cap': V.set(0, BOTTLE.seat + 0.01, 0).applyMatrix4(this.things.bottle.matrix); break; case 'bottle': V.set(0, BOTTLE.rim, 0).applyMatrix4(this.things.bottle.matrix); break; case 'pocket': V.setFromMatrixPosition(this.HR); break; case 'ring': V.copy(this.ring); break; case 'given': V.copy(this.after); break; case 'far': V.set(P[CHEST] + this.lips.x + this.way.x * 3, P[CHEST + 1] + this.lips.y + 0.07 + this.way.y * 3, P[CHEST + 2] + this.lips.z + this.way.z * 3).applyMatrix4(o); break; default: on = false; }
    const g0 = this.gaze, an = b.animator, X0 = P[HEAD], Y0 = P[HEAD + 1] + 0.08, Z0 = P[HEAD + 2]; let gl = an.lookYaw, gu = -an.lookPitch; if (on) { V.applyMatrix4(N.copy(o).invert()); const x = V.x - X0, z = V.z - Z0; gl = Math.atan2(x, Math.max(0.05, z)); gu = Math.atan2(V.y - Y0, Math.max(0.2, Math.hypot(x, z))); } gl = clamp(gl, -1.25, 1.25); gu = clamp(gu, -0.65, 0.6);
    if (!g0.on) { g0.l = an.look[0]; g0.u = -an.look[1]; g0.vl = g0.vu = 0; } const gw = 12.5, gh = Math.min(dt, 0.04), gk = 1 / (1 + 2 * gw * gh); g0.vl = (g0.vl + (gl - g0.l) * gw * gw * gh) * gk; g0.vu = (g0.vu + (gu - g0.u) * gw * gw * gh) * gk; g0.l += g0.vl * gh; g0.u += g0.vu * gh; g0.on = this.own < 0.5 && (on || Math.abs(gl - g0.l) + Math.abs(gu - g0.u) + 0.2 * (Math.abs(g0.vl) + Math.abs(g0.vu)) > 0.02);
    if (g0.on) { const c = Math.cos(g0.u) * 2; V.set(X0 + Math.sin(g0.l) * c, Y0 + Math.sin(g0.u) * 2, Z0 + Math.cos(g0.l) * c).applyMatrix4(o); e.x = V.x; e.y = V.y; e.z = V.z; h.gaze = e; } else h.gaze = null;
  }
  /** The things lie in the hands as this picture shows them. */
  private place(b: Figure, twirl: number): void {
    const T = this.things, { bottle, cap, wand } = T, h = this.h; b.hand('left', this.HL); b.hand('right', this.HR); T.show(this.bottle === 'hand', this.bottle === 'hand' && this.cap !== 'away', this.bottle === 'hand'); if (this.bottle !== 'hand') return;
    bottle.matrix.multiplyMatrices(this.HL, h.bottle.thing);
    const seat = N.copy(bottle.matrix).multiply(M.makeRotationY(this.capTurn + twirl).setPosition(0, BOTTLE.seat + BOTTLE.rise * this.loose, 0)); if (this.cap === 'on') cap.matrix.copy(seat); else if (this.cap === 'hand') { this.C.multiplyMatrices(this.HR, h.cap.thing).multiply(M.makeRotationY(this.capIn + twirl)); between(seat, this.C, soft(0, 0.14, this.since.cap), cap.matrix); }
    const sheath = N.copy(bottle.matrix).multiply(this.stem(WAND.stands)); this.W.multiplyMatrices(this.HR, h.wand.thing); const k = soft(0, 0.14, this.since.wand); if (this.wand === 'hand') between(sheath, this.W, k, wand.matrix); else between(this.W, sheath, k, wand.matrix); T.placed();
    this.ring.set(0, WAND.ring, 0).applyMatrix4(wand.matrix); this.axis.set(0, 0, 1).transformDirection(wand.matrix); const { P } = b.animator.skeleton; this.lips0.set(this.lips.x + P[CHEST], this.lips.y + P[CHEST + 1], this.lips.z + P[CHEST + 2]).applyMatrix4(b.object3D.matrixWorld);
  }
}
