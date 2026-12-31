import * as THREE from 'three';
import type { Grasp, Handling, Spot3, Trio } from '../../contracts.ts';
import { frameOf, type Hold } from '../../hands.ts';
import { chalkAt, SWUNG, wristOf, type Desk } from './desk.ts';
import { BUILDS, shoulder, thumbTip, type Build } from './figure.ts';
import { Flight, SPEED } from './flight.ts';
import { ease, Flow, hump, type Lead } from './flow.ts';

/** What a hand can hold: whoever has it writes where it is, in the world. */
export interface Thing { readonly at: THREE.Matrix4; moved(): void }
/** The body that throws, the visitor's or a student's: one and the same movement for both. Places in the frame of the lane: +Z to the board, +X to the left of whoever throws, origin on the ground under the face of the board. */
export interface Doll {
  readonly build: 'm' | 'f'; /** His feet, the way he faces and his size. */ readonly at: THREE.Matrix4; /** Reads that anew. */ read(): void; /** A hand of the figure as it is drawn now, without his size; +Y along the fingers, +Z out of the palm. */ hand(side: 'left' | 'right', out: THREE.Matrix4): THREE.Matrix4;
  use(h: Handling | null): void; /** Over these places to the last one, x, z, x, z …, there he turns: radians to the left of the board. */ walk(way: readonly number[], turn: number, pace?: number): void; turn(turn: number): void; /** He stands where he was told to and faces that way. */ readonly there: boolean; /** Metres to where he goes. */ readonly far: number; /** m/s. */ readonly speed: number;
  /** Sets his feet himself when the plan moves them. */ readonly steps: boolean; /** A place of the lane in the world, for the eyes. */ world(p: THREE.Vector3): THREE.Vector3; step?(dt: number): void;
}

/** A hand in numbers: place of the palm, fingers, palm, thumb and fingers closed, way of the elbow, the tip of the thumb against where it would be by itself, how much of the arm is taken, and how far the shoulder is raised. */
const AT = 0, FI = 3, PA = 6, CU = 9, EL = 12, TH = 15, WE = 18, GI = 19, HAND = 20;
/** The back forward, turned to the left, leaning to the left; head down, left, tilted; hips left, up, ahead; smile, eyebrows, mouth. */
const LEAN = 0, TWIST = 1, SIDE = 2, HEAD = 3, HIPS = 6, FACE = 9, TRUNK = 12;
/** The throwing arm: the forearm over the line to the board, the upper arm over it, the dart over it; how far the arm leans inward, before the eye. */
const FORE = 0, UPPER = 1, NOSE = 2, IN = 3, ARM = 4;
const DEG = Math.PI / 180, clamp = (x: number, a: number, b: number): number => (x < a ? a : x > b ? b : x);

/** Seconds from letting go of the button: the arm is drawn back until, the dart leaves the hand, and then the arm comes to rest. */
export const THROW = { back: 0.16, off: 0.272, rest: 0.27 } as const;
/** The angles of a throw, degrees. */
interface Style { set: number; back: number; off: number; upper: number; inward: number }
const PLAIN: Style = { set: 106, back: 140, off: 103, upper: -10, inward: 12 };
/** Where he stands: his left foot is so far behind the middle of his body on the way to the board, his right one ahead; how far he turns away from the board. */
export const STANCE = { left: -0.22, right: 0.17, wide: 0.05, turn: 60 * DEG } as const;
/** How far behind the line the middle of his body is, metres of an ordinary size. */ export const BEHIND = 0.3;

const M = new THREE.Matrix4(), N = new THREE.Matrix4(), BACK = new THREE.Matrix4(), DM = new THREE.Matrix4(), S = new THREE.Vector3(), E = new THREE.Vector3(), W = new THREE.Vector3(), G = new THREE.Vector3(), D = new THREE.Vector3(), L = new THREE.Vector3(), F = new THREE.Vector3(), P = new THREE.Vector3(), X = new THREE.Vector3(), Y = new THREE.Vector3(), Z = new THREE.Vector3(), T = new THREE.Vector3(), Q = new THREE.Quaternion(), Q2 = new THREE.Quaternion(), ONE = new THREE.Vector3(1, 1, 1), UP = new THREE.Vector3(0, 1, 0);
const put = (o: Float64Array, i: number, x: number, y: number, z: number): void => { o[i] = x; o[i + 1] = y; o[i + 2] = z; };
const grasp = (): Grasp & { curl: [number, number, number]; elbow: [number, number, number] } => ({ from: 'body', at: [0, 0, 0], fingers: [0, 0, 1], palm: [0, 1, 0], curl: [0.2, 0.2, 0.2], elbow: [0, -1, 0], w: 0, girdle: 0 });

/** One of the ways to have a dart, or the chalk, between the fingers of the right hand (figure.ts: `pinch`, `draw`). */
interface Grip { hold: Hold; /** The dart in the frame of the hand. */ readonly lies: THREE.Matrix4; /** From where the tip of the thumb would be by itself to where it touches. */ readonly press: THREE.Vector3 }
const grip = (hold: Hold): Grip => ({ hold, lies: new THREE.Matrix4(), press: new THREE.Vector3() });
/** A dart, or the chalk, that one of his hands has: how it lies there, easing from how it was taken to how it is held. */
interface Held { dart: Thing; side: 'left' | 'right'; /** In the left hand: which of the three places. */ place: number; /** In the right one: how. */ grip: Grip; p0: THREE.Vector3; q0: THREE.Quaternion; p1: THREE.Vector3; q1: THREE.Quaternion; t: number; span: number }

/** The place and the way of a dart, whichever feather is on top. */
const plain = (m: THREE.Matrix4): THREE.Matrix4 => { const e = m.elements; Z.set(e[8], e[9], e[10]).normalize(); X.crossVectors(UP, Z).normalize(); Y.crossVectors(Z, X); return new THREE.Matrix4().makeBasis(X, Y, Z).setPosition(e[12], e[13], e[14]); };
/** The three darts in his left hand: they lie across the fingers, the tips out beside the thumb, the feathers behind the little finger. In the frame of that hand, whose +X goes to the little finger: how far along the fingers and out of the palm the middle of each is, and how much it leans to the finger tips and out of the palm. Place 0 lies deepest. */
/** How far his left thumb is bent over them. */ const SHUT = 0.25;
const FIST = [[-0.0007, -0.0053, 0.47, -0.02], [0.0083, -0.0035, 0.37, 0.09], [0.0023, 0.0029, 0.33, -0.06]] as const;
const slot = (i: number, out: THREE.Matrix4): THREE.Matrix4 => { const [y, z, a, b] = FIST[i]; Z.set(-1, Math.tan(a), Math.tan(b)).normalize(); X.set(0, 0, 1).cross(Z).normalize(); Y.crossVectors(Z, X); return out.makeBasis(X, Y, Z).setPosition(0, y, z); };

export class Thrower {
  readonly plan: Handling & { left: Grasp | null; right: Grasp | null }; private rg = grasp(); private lg = grasp(); private build: Build; /** The right hand on a dart that is to be thrown, and on one that goes from hand to hand. */ private thrown: Grip; private drawn: Grip; /** And on the chalk: as on a dart that is drawn, but nearer to its tail, so that its end looks out beyond the fingers. */ private chalked: Grip; /** The left thumb from where it is by itself onto each of the three places in the fist, in the frame of that hand; and how far it has gone. */ private onto = [new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3()]; private thumb = new THREE.Vector3(); private soon = 0;
  readonly right: Flow; readonly left: Flow; readonly trunk: Flow; readonly arm: Flow; private feet = new Float64Array(4); private stand = 0; private heels = new Float64Array(2); /** Where the feet belong, for which stand and which way to the board that was worked out, and whether they are there. */ private goes = new Float64Array(4); private went = -1; private way = new Float64Array(2); private rests = false; private stepping: { foot: 0 | 1; t: number; from: [number, number]; to: [number, number] } | null = null;
  /** Lane → his own frame. */ private into = new THREE.Matrix4(); /** The point he aims at, in the lane. */ readonly goal = new THREE.Vector3(0, 1.73, 0); /** Seconds since he let go; below 0 he has not. */ tau = -1; private style: Style; /** How steeply it leaves this time, radians. */ private climb = 0.25;
  readonly held: Held[] = []; private cues: { t: number; f: () => void }[] = []; private clock = 0; /** Faster or slower than others. */ tempo = 1; /** How much of what his arms turn about their length the elbows take over (contracts.ts, `Grasp`): without that a shoulder that reaches up is turned by up to 100 degrees, and the sleeve wrung. */ private readonly spread = 0.5; /** What his eyes are on, in the lane; null: he looks about. */ private look: THREE.Vector3 | null = null; private eye: Spot3 = { x: 0, y: 0, z: 0 };
  /** Where the hands were wanted in the picture that is shown now, and what they lack there. */ private wanted = { left: new THREE.Vector3(), right: new THREE.Vector3() }; private miss = { left: new THREE.Vector3(), right: new THREE.Vector3() }; private touch = { left: false, right: false };
  /** The dart has left the hand: where it was. */ onOff: ((d: Thing, m: THREE.Matrix4) => void) | null = null; /** A dart goes into the hand that holds others, or comes out of it: they touch. */ onClick: (() => void) | null = null;

  constructor(readonly doll: Doll, o: Partial<Style> = {}) {
    this.build = BUILDS[doll.build]; this.thrown = grip(this.build.pinch); this.drawn = grip(this.build.draw); this.chalked = grip(this.build.draw); this.style = { ...PLAIN, ...o }; this.fit();
    this.trunk = new Flow(TRUNK, this.easy); this.arm = new Flow(ARM, this.low); this.right = new Flow(HAND, this.free); this.left = new Flow(HAND, this.freeL); this.plan = { left: this.lg, right: this.rg, lean: 0, twist: 0, side: 0, head: [0, 0, 0], gaze: null, shift: [0, 0, 0], feet: [0, 0, 0, 0], step: [0, 0], heel: [0, 0], face: [0, 0, 0] };
  }
  private get size(): number { const e = this.doll.at.elements; return Math.hypot(e[0], e[1], e[2]); }

  // ---- what he does -------------------------------------------------------------------------------------------------------------
  /** One thing after the other: seconds and what happens then. A new list replaces the old one. */
  private script(...l: [number, () => void][]): void { this.cues = l.map(([t, f]) => ({ t, f })); this.clock = 0; }
  /** Nothing is going on any more. */ get idle(): boolean { return !this.cues.length; }
  /** Sideways behind the line, the right foot ahead and the weight on it, the darts in his left hand. */
  take(): void { this.stand = 1; this.trunk.follow(this.stance, 0.6); this.left.follow(this.fist, 0.5); }
  /** The next dart comes from the left hand into the right one. */
  next(then?: () => void): void {
    const d = this.last('left'); if (!d) return; const p = d.place; this.tau = -1; this.script(
      [0, () => { this.arm.follow(this.low, 0.5); this.right.follow((o) => this.atSlot(p, 0.045, 0, TAKE_ROLL, o), 0.36); this.left.follow(this.offer, 0.32); this.eyes(this.mine); }],
      [0.32, () => this.right.follow((o) => this.atSlot(p, 0, 1, TAKE_ROLL, o), 0.15)], [0.47, () => { this.pass(d, 'right', 0.3); /* on the way up it turns between his fingers until it lies as it is thrown */ this.right.follow(this.cast, 0.5); this.left.follow(this.fist, 0.45); }], [0.62, () => this.eyes(this.goal)], [0.9, () => then?.()]);
  }
  /** Up before the eye. */
  raise(): void { this.tau = -1; this.eyes(this.goal); this.arm.follow(this.high, 0.42); this.right.follow(this.cast, 0.3); this.trunk.follow(this.keen, 0.45); }
  lower(): void { this.arm.follow(this.low, 0.45); this.trunk.follow(this.stance, 0.5); }
  /** He lets go of the button: back, forward, and off it goes. `far`, `rise`: from the hand to where it will strike. */
  loose(): void { this.tau = 0; const e = this.doll.at.elements, z = e[14] + 0.42 * this.size; this.climb = Flight.climb(Math.max(1.2, -z), this.goal.y - (this.build.eye[1] + 0.03) * this.size, SPEED); }
  /** The last dart has struck: the arm comes down before he turns to go. */ sink(): void { this.right.follow(this.free, 0.6); }
  /** Nothing in the right hand and nothing to do for it. */
  rest(): void { this.right.follow(this.free, 0.55); this.trunk.follow(this.easy, 0.6); this.stand = 0; }
  /** The left hand goes on holding what it has while he walks and waits; empty, it hangs like the other one. */
  carry(): void { this.rest(); this.left.follow(this.held.some((h) => h.side === 'left') ? this.bears : this.freeL, 0.5); this.eyes(null); }
  /** Hands and back are his own again. */
  drop(): void { this.cues = []; this.held.length = 0; this.tau = -1; this.stand = 0; this.doll.use(null); }
  eyes(at: THREE.Vector3 | null): void { this.look = at; }
  /** Glad for somebody: a smile and a nod. Rueful: the eyebrows up, the head to one side, and, when his right hand is free, its palm turned up. */
  feel(how: 'glad' | 'rueful', seconds: number): void { const m = this.mood; m.glad = how === 'glad'; m.t = 0; m.span = seconds; m.palm = !m.glad && !this.armed && !this.cues.length; if (m.palm) this.right.follow(this.palmUp, 0.4); } private mood = { glad: true, t: 9, span: 1, palm: false };
  /** He has become somebody else meanwhile: other lengths, and another grip. */
  grow(): void { const b = BUILDS[this.doll.build]; if (b === this.build) return; this.build = b; this.went = -1; this.fit(); this.doll.use(this.plan); for (const h of this.held) if (h.side === 'right') { h.grip.lies.decompose(h.p1, h.q1, T); h.t = h.span; } }
  private fit(): void { const b = this.build, one = (g: Grip, h: Hold, touch: Trio): void => { g.hold = h; frameOf(h, g.lies); g.lies.invert(); thumbTip(b, h.curl[0], T); g.press.set(...touch).applyMatrix4(g.lies).sub(T); }; one(this.thrown, b.pinch, b.touch); one(this.drawn, b.draw, b.grab); one(this.chalked, { ...b.draw, at: [b.draw.at[0], b.draw.at[1], b.draw.at[2] - BACKWARD] }, [b.grab[0], b.grab[1], b.grab[2] - BACKWARD]);
    thumbTip(b, SHUT, T); T.x = -T.x; this.onto.forEach((v, i) => { slot(i, M); P.setFromMatrixPosition(M); Z.setFromMatrixColumn(M, 2).normalize(); P.addScaledVector(Z, clamp(v.copy(T).sub(P).dot(Z), -0.06, 0.02)); /* the nearest point of the dart; the flesh of a thumb is a finger's breadth thick */ v.copy(T).sub(P).setLength(0.0115).add(P).sub(T); }); }

  /** Pulls the darts out of the board, one after the other, and lays them into his left hand. `m`: how each sits there. The hand comes from below and behind, as it would to write on a wall, and draws the dart straight out; the elbow stays under it and goes back with it. His left hand waits open before him. */
  pull(list: readonly { dart: Thing; m: THREE.Matrix4 }[], got: (d: Thing) => void, then: () => void): void {
    if (!list.length) { then(); return; } const cues: [number, () => void][] = [[0, () => this.left.follow(this.receive, 0.6)]], had = this.count; let t = 0.04;
    list.forEach(({ dart, m }, i) => {
      const from = plain(m), place = i + had, last = i === list.length - 1, start = { t: 0 }, at = new THREE.Vector3().setFromMatrixPosition(m), next = last ? null : new THREE.Vector3().setFromMatrixPosition(list[i + 1].m), roll = clamp((at.y - 1.7) * 2, 0, 0.4) + [0, 0.08, -0.06][i % 3], far = i ? 0 : 0.14; /* the first time the hand comes all the way from beside the leg */ cues.push(
        [t, () => { this.eyes(at); this.trunk.follow((o) => this.reach(at, o), 0.5 + far); this.right.follow((o) => this.onDart(from, 0.05, 0, roll, o, this.drawn), 0.4 + far); }]); t += far; cues.push(
        [t + 0.36, () => { this.touch.right = true; this.right.follow((o) => this.onDart(from, 0, 1, roll, o, this.drawn), 0.16); }],
        [t + 0.53, () => { this.pass(dart, 'right', 0.12, 0, this.drawn); got(dart); start.t = this.clock; this.right.follow((o) => { const s = this.clock - start.t; M.copy(from).multiply(N.makeRotationZ(-0.4 * ease(0, 0.2, s))).multiply(N.makeTranslation(0, 0, -0.045 * ease(0, 0.18, s))); this.onDart(M, 0, 1, roll, o, this.drawn); }, 0.05); }],
        [t + 0.66, () => { this.touch.right = false; this.trunk.follow(this.atBoard, 0.5); this.right.follow((o) => this.atSlot(place, 0.035, 1, LAY_ROLL, o), 0.45); }], /* he looks at his hand when it has all of them; before that his eyes are half with the next one */ [t + 0.76, () => this.eyes(next ? this.half.addVectors(this.mine, next).multiplyScalar(0.5) : this.mine)],
        [t + 1.07, () => this.right.follow((o) => this.atSlot(place, 0.003, 1, LAY_ROLL, o), 0.12)], [t + 1.18, () => { this.pass(dart, 'left', 0.12, place); if (last) this.right.follow(this.free, 0.6); }]); t += 1.16;
    });
    cues.push([t + 0.16, () => { this.carry(); then(); }]); this.script(...cues.sort((a, b) => a[0] - b[0]));
  }
  /** Where he stands best to take these darts out of the board, x and z of his feet in the lane: they are before his right shoulder, and he has room for his arm: it goes up to them in one long line, a little bent. The points count from the middle of the board, `high` metres over the ground. */
  before(list: readonly { x: number; y: number }[], high: number): [number, number] {
    const b = this.build, k = this.size, arm = (b.upper + b.fore) * k * 0.94, s = b.shoulder; let x = 0, up = high - 0.073 - s[1] * k; for (const q of list) { x += q.x / list.length; up += q.y / list.length; } return [x + (-s[0] - 0.045) * k, -clamp(Math.sqrt(Math.max(0.01, arm * arm - up * up)) + 0.09 + (s[2] + 0.05) * k, 0.52 * k, 0.6 * k)];
  }
  /** Picks one up that lies on the ground before him: down in the knees, thumb and two fingers from above, up again, and over into the left hand. */
  lift(dart: Thing, m: THREE.Matrix4, got: () => void, then: () => void): void {
    const lies = plain(m), at = new THREE.Vector3().setFromMatrixPosition(m), place = this.count; this.stand = 2; this.script(
      [0, () => { this.eyes(at); this.trunk.follow((o) => this.crouch(at, o), 0.66); this.left.follow(this.aside, 0.5); this.right.follow((o) => this.onDart(lies, 0.13, 0, Math.PI, o), 0.62); }],
      [0.6, () => { this.touch.right = true; this.right.follow((o) => this.onDart(lies, this.above, 0.36, Math.PI, o), 0.2); }], [0.82, () => { this.touch.right = false; this.pass(dart, 'right', 0.4); got(); this.trunk.follow(this.atBoard, 0.72); this.left.follow(this.receive, 0.6); this.right.follow((o) => this.atSlot(place, 0.04, 1, LAY_ROLL, o), 0.66); }],
      [1.0, () => { this.eyes(this.mine); this.settle(this.drawn, 0.4); }], [1.2, () => { this.stand = 0; }], [1.48, () => this.right.follow((o) => this.atSlot(place, 0.003, 1, LAY_ROLL, o), 0.12)], [1.6, () => { this.pass(dart, 'left', 0.14, place); this.right.follow(this.free, 0.5); }], [1.72, () => { this.carry(); then(); }]);
  }
  /** Hangs his darts into the shelf, the one that is still in his right hand first. */
  store(rests: readonly THREE.Matrix4[], put: (d: Thing, i: number) => void, then: () => void): void {
    const mine = this.held.filter((h) => h.side === 'left').sort((a, b) => b.place - a.place), cues: [number, () => void][] = [], first = this.held.find((h) => h.side === 'right'); let t = 0.05, n = 0; this.trunk.follow(this.atBoard, 0.4); this.left.follow(this.receive, 0.4);
    const hang = (h: Held, from: number): number => { const i = n++, hole = rests[i], up = hole.clone(), at = new THREE.Vector3().setFromMatrixPosition(hole); up.elements[13] += 0.075; cues.push([from, () => { this.eyes(at); this.right.follow((o) => this.onDart(up, 0, 1, HANG_ROLL, o), 0.34); }], [from + 0.33, () => { this.touch.right = true; this.right.follow((o) => this.onDart(hole, 0, 1, HANG_ROLL, o), 0.18); }], [from + 0.52, () => { this.touch.right = false; this.let(h); put(h.dart, i); }]); return from + 0.53; };
    if (first) t = hang(first, t); for (const h of mine) { const s = t; cues.push([s, () => { this.eyes(this.mine); this.right.follow((o) => this.atSlot(h.place, 0.04, 0, TAKE_ROLL, o), 0.27); }], [s + 0.25, () => this.right.follow((o) => this.atSlot(h.place, 0, 1, TAKE_ROLL, o), 0.12)], [s + 0.38, () => this.pass(h.dart, 'right', 0.2)]); t = hang(h, s + 0.39); }
    cues.push([t + 0.03, () => { this.right.follow(this.free, 0.5); }], [t + 0.2, () => { this.carry(); then(); }]); this.script(...cues);
  }
  /** A piece of chalk is in his right hand from the beginning. */
  chalk(d: Thing): void { const h: Held = { dart: d, side: 'right', place: 0, grip: this.chalked, p0: new THREE.Vector3(), q0: new THREE.Quaternion(), p1: new THREE.Vector3(), q1: new THREE.Quaternion(), t: 1, span: 0.1 }; this.chalked.lies.decompose(h.p1, h.q1, T); h.p0.copy(h.p1); h.q0.copy(h.q1); this.held.push(h); }
  /** How the chalk lies in his hand, for whoever plans where he stands. */ get writes(): Hold { return this.chalked.hold; }
  /** How his thumb and fingers lie on it, whatever the arm does. */ get pinches(): { curl: Trio; tip: Trio } { const { hold, press } = this.chalked, t = thumbTip(this.build, hold.curl[0], T).add(press); return { curl: [hold.curl[0], hold.curl[1], hold.curl[2]], tip: [t.x, t.y, t.z] }; }
  /** He is about to stand before a slate as `d` says: the forearm comes up before him while he takes the last step. */
  lifts(d: Desk): void { this.desk = d; this.near.set(0, 0, 0); this.reaches = false; this.right.follow(this.carries, 0.5); }
  /** From there the hand goes to the slate, so that it comes round the shoulder and round the shelf, and then the end of the chalk is where `pen` is, in the lane. */
  jot(pen: THREE.Vector3): void { this.pen = pen; this.mid.copy(pen); this.reaches = true; this.trunk.follow(this.leans, 0.7); this.right.follow(this.chalks, 0.54); } private reaches = false; private desk: Desk | null = null; private pen = new THREE.Vector3(); /** The middle of what he writes just now: it goes after the pen, slowly. */ private mid = new THREE.Vector3();
  /** He stands. People do not stop on the very spot, so hips and back bring his shoulder to where the plan has it, once and not again with every stroke. */
  settles(): void {
    const d = this.desk, b = this.build; if (!d) return; this.hand(d.at, d.rise, d.way + d.aside, d); wristOf(b, DM, W); this.leans(this.trunk.goal); shoulder(b, true, d.lean, d.twist, 0, this.trunk.goal, HIPS, S); S.y += 0.14 * d.girdle; W.sub(S); const flat = Math.hypot(W.x, W.z) || 1, lack = clamp(flat - Math.sqrt(Math.max(0.01, d.arm * d.arm - W.y * W.y)), -0.05, 0.09); this.near.set((W.x / flat) * lack, 0, (W.z / flat) * lack); this.trunk.follow(this.leans, 0.6); this.touch.right = true;
  } private near = new THREE.Vector3();
  /** It is written: the hand sinks until the forearm is level, he sees whether one can read it, and then the arm comes to rest beside him. */ lowers(): void { this.touch.right = false; this.script([0, () => this.right.follow(this.carries, 0.5)], [0.4, () => { this.right.follow(this.free, 0.6); this.trunk.follow(this.easy, 0.7); }]); }
  /** How much of the way to the slate is still to come, 1 … 0. */ get reaching(): number { return this.reaches ? this.right.left : 1; }

  // ---- what his hands have ---------------------------------------------------------------------------------------------------------
  /** So many darts are in his left hand from the beginning. */
  give(darts: readonly Thing[]): void { this.held.length = 0; darts.forEach((dart, i) => { slot(i, M); const h: Held = { dart, side: 'left', place: i, grip: this.thrown, p0: new THREE.Vector3(), q0: new THREE.Quaternion(), p1: new THREE.Vector3(), q1: new THREE.Quaternion(), t: 1, span: 0.1 }; M.decompose(h.p1, h.q1, T); h.p0.copy(h.p1); h.q0.copy(h.q1); this.held.push(h); }); }
  private last(side: 'left' | 'right'): Held | null { let b: Held | null = null; for (const h of this.held) if (h.side === side && (!b || h.place > b.place)) b = h; return b; }
  get count(): number { let n = 0; for (const h of this.held) if (h.side === 'left') n++; return n; }
  get armed(): Thing | null { return this.last('right')?.dart ?? null; }
  private let(h: Held): void { const i = this.held.indexOf(h); if (i >= 0) this.held.splice(i, 1); }
  /** From one hand, or from where it is, into the other one: it stays where it is and settles between the fingers. */
  private pass(d: Thing | Held, side: 'left' | 'right', span: number, place = 0, how = this.thrown): void {
    if (!('dart' in d && d.side === side) && this.count > (side === 'left' ? 0 : 1)) this.onClick?.();
    const dart = 'dart' in d ? d.dart : d; let h = this.held.find((x) => x.dart === dart); if (!h) this.held.push((h = { dart, side, place, grip: how, p0: new THREE.Vector3(), q0: new THREE.Quaternion(), p1: new THREE.Vector3(), q1: new THREE.Quaternion(), t: 0, span })); h.side = side; h.place = place; h.grip = how; h.t = 0; h.span = span;
    this.doll.hand(side, M).invert().multiply(this.laneOf(dart.at, N)); M.decompose(h.p0, h.q0, T); if (side === 'right') how.lies.decompose(h.p1, h.q1, T); else slot(place, M).decompose(h.p1, h.q1, T); /* how far it is turned about its own length nobody sees, so it stays as it is */ Q2.copy(h.q1).invert().multiply(h.q0); const l = Math.hypot(Q2.z, Q2.w) || 1; h.q1.multiply(Q2.set(0, 0, Q2.z / l, Q2.w / l));
  }
  /** The dart in his right hand turns between the fingers until it lies in them that way. */
  private settle(how: Grip, span: number): void { const h = this.last('right'); if (h) this.pass(h, 'right', span, 0, how); }
  /** World → lane, as the game has it. */ laneOf: (m: THREE.Matrix4, out: THREE.Matrix4) => THREE.Matrix4 = (m, out) => out.copy(m); /** Lane → world. */ worldOf: (m: THREE.Matrix4, out: THREE.Matrix4) => THREE.Matrix4 = (m, out) => out.copy(m);

  // ---- where the hands belong ------------------------------------------------------------------------------------------------------------
  private free: Lead = (o) => { this.hang(o, -1); }; private freeL: Lead = (o) => { this.hang(o, 1); };
  /** Beside the leg, and nothing of the arm is taken. */
  private hang(o: Float64Array, s: number): void { put(o, AT, 0.27 * s, 0.84, 0.05); put(o, FI, 0.05 * s, -1, 0.15); put(o, PA, -s, 0, 0.1); put(o, EL, 0.4 * s, 0, -1); if (s < 0 && this.desk) this.close(o, 1, this.chalked); /* the chalk stays between his fingers */ else { put(o, CU, 0.25, 0.25, 0.3); put(o, TH, 0, 0, 0); } o[WE] = o[GI] = 0; }
  /** The left hand with the darts, `open`: how far the fingers have let go of them for the next one. */
  private holds(o: Float64Array, x: number, y: number, z: number, open: number): void { put(o, AT, x, y, z); put(o, CU, SHUT - 0.15 * open, 0.61 - 0.27 * open, 0.79 - 0.36 * open); put(o, EL, 0.38, -0.92, -0.1); put(o, TH, 0, 0, 0); o[WE] = 1; o[GI] = 0; }
  /** While he throws: at ease beside the belly, the thumb up, and it keeps the balance. */ private fist: Lead = (o) => { this.holds(o, 0.11 * this.reachy, 1.06 * this.tall, 0.28 * this.reachy, 0); put(o, FI, -0.31, -0.35, 0.88); put(o, PA, -0.94, 0.26, -0.22); };
  /** Before him, palm up, where the other hand finds the next dart. */ private offer: Lead = (o) => { this.holds(o, 0.01 * this.reachy, 1.14 * this.tall, 0.31 * this.reachy, 0.45); put(o, FI, -0.75, -0.24, 0.62); put(o, PA, -0.46, 0.86, -0.23); };
  /** At the board: palm up and open, a hand's breadth higher. */ private receive: Lead = (o) => { this.holds(o, 0.02 * this.reachy, 1.22 * this.tall, 0.31 * this.reachy, 0.8); put(o, FI, -0.77, -0.03, 0.64); put(o, PA, -0.36, 0.85, -0.39); };
  /** On the way: the arm almost hangs, the tips of the darts look ahead. */ private bears: Lead = (o) => { this.holds(o, 0.235, 0.93 * this.tall, 0.16, 0); put(o, FI, -0.05, -0.72, 0.69); put(o, PA, -0.98, 0, -0.1); };
  /** Beside the knee, out of the way. */ private aside: Lead = (o) => { this.holds(o, 0.22, 0.92 * this.tall + this.trunk.v[HIPS + 1] * 0.75, 0.27, 0); put(o, FI, -0.1, -0.5, 0.86); put(o, PA, -0.98, 0.1, -0.1); };
  private get tall(): number { return this.build.shoulder[1] / 1.4281; } private get reachy(): number { return (this.build.upper + this.build.fore) / 0.5569; }
  /** What can one do? */ private palmUp: Lead = (o) => { put(o, AT, -0.33, 1.06 * this.tall, 0.27); put(o, FI, -0.42, 0.08, 0.9); put(o, PA, 0.12, 0.98, 0.05); put(o, CU, 0.12, 0.18, 0.3); put(o, EL, -0.25, -0.85, -0.45); put(o, TH, 0, 0, 0); o[WE] = 1; o[GI] = 0; };
  /** From the lane into his own frame: without his size, for a dart is as long in everybody's hand. */
  private local(m: THREE.Matrix4): THREE.Matrix4 { m.premultiply(this.into); const e = m.elements, k = 1 / (Math.hypot(e[0], e[1], e[2]) || 1); for (let i = 0; i < 11; i++) if (i % 4 !== 3) e[i] *= k; return m; }
  /** The right hand at a dart in the lane; `off`: so far before it, on the way the fingers point; `shut`: how far they have closed on it. */
  private onDart(m: THREE.Matrix4, off: number, shut: number, roll: number, o: Float64Array, how = this.thrown): void { DM.copy(m); this.local(DM); this.pinch(DM, off, shut, roll, o, how); if (how === this.drawn) put(o, EL, -0.22, -1, 0); /* the elbow hangs under the hand */ }
  /** The right hand at one of the darts in the left one, or at the place for it, from above, the palm down; `up`: so far over it. */
  private atSlot(i: number, up: number, shut: number, roll: number, o: Float64Array): void {
    const v = this.left.v; Y.set(v[FI], v[FI + 1], v[FI + 2]).normalize(); Z.set(v[PA], v[PA + 1], v[PA + 2]).addScaledVector(Y, -(v[PA] * Y.x + v[PA + 1] * Y.y + v[PA + 2] * Y.z)).normalize(); X.crossVectors(Y, Z); BACK.makeBasis(X, Y, Z).setPosition(v[AT], v[AT + 1], v[AT + 2]); DM.multiplyMatrices(BACK, slot(i, M)); if (up) DM.premultiply(M.makeTranslation(v[PA] * up, v[PA + 1] * up, v[PA + 2] * up)); this.pinch(DM, 0, shut, roll, o, this.drawn); put(o, EL, -0.79, -0.62, 0);
  }
  /** Thumb, index and middle finger at a dart that lies so in his own frame: turned about its length by `roll`. */
  private pinch(m: THREE.Matrix4, off: number, shut: number, roll: number, o: Float64Array, how: Grip): void {
    const h = how.hold, c = Math.cos(roll), s = Math.sin(roll); rolled(h.fingers, c, s, F).transformDirection(m); rolled(h.palm, c, s, Z).transformDirection(m); rolled(h.at, c, s, P).applyMatrix4(m).addScaledVector(F, -off - 0.012 * (1 - shut));
    put(o, AT, P.x, P.y, P.z); put(o, FI, F.x, F.y, F.z); put(o, PA, Z.x, Z.y, Z.z); this.close(o, shut, how); put(o, EL, -0.55, -0.8, -0.25); o[WE] = 1; o[GI] = 0;
  }
  /** Where the hand is, in his own frame, when the end of the chalk is at `pen` and it points that way → `DM`. */
  private hand(pen: THREE.Vector3, rise: number, yaw: number, d: Desk): void { this.local(chalkAt(pen, rise, yaw, DM)); DM.multiply(M.makeRotationZ(d.roll)).multiply(frameOf(this.chalked.hold, N)); }
  /** The hand that writes. Its wrist goes after the middle of what is written and makes only half of every stroke; the hand, which turns about it, makes the other half. The elbow hangs under both, a little outward. */
  private chalks: Lead = (o) => {
    const d = this.desk!, b = this.build, p = this.pen, m = this.mid, t = this.trunk.v, x = (p.x - m.x) * Math.cos(d.way) - (p.z - m.z) * Math.sin(d.way); this.hand(p, d.rise + (p.y - m.y) * WRIST, d.way + d.aside + x * WRIST, d); const e = DM.elements; put(o, AT, e[12], e[13], e[14]); put(o, FI, e[4], e[5], e[6]); put(o, PA, e[8], e[9], e[10]); this.close(o, 1, this.chalked); o[WE] = 1; o[GI] = d.girdle;
    shoulder(b, true, t[LEAN], t[TWIST], t[SIDE], t, HIPS, S); S.y += 0.14 * d.girdle; wristOf(b, DM, W); D.copy(W).sub(S).normalize(); P.set(D.x * D.y, D.y * D.y - 1, D.z * D.y).normalize(); L.crossVectors(D, P); const c = Math.cos(SWUNG), s = Math.sin(SWUNG); put(o, EL, P.x * c - L.x * s, P.y * c - L.y * s, P.z * c - L.z * s);
  };
  /** With the chalk in his hand, the forearm level before him. */ private carries: Lead = (o) => { put(o, AT, -0.19 * this.reachy, 1.14 * this.tall, 0.29 * this.reachy); put(o, FI, 0.12, 0.42, 0.9); put(o, PA, 0.96, -0.2, -0.05); this.close(o, 1, this.chalked); put(o, EL, -0.3, -0.92, -0.25); o[WE] = 1; o[GI] = 0; };
  private leans: Lead = (o) => { const d = this.desk!, n = this.near; o.fill(0); o[LEAN] = d.lean; o[TWIST] = d.twist; o[HIPS] = n.x; o[HIPS + 1] = d.up; o[HIPS + 2] = n.z; };
  private close(o: Float64Array, k: number, how = this.thrown): void { const c = how.hold.curl, p = how.press; put(o, CU, 0.1 + (c[0] - 0.1) * k, 0.34 + (c[1] - 0.34) * k, 0.3 + (c[2] - 0.3) * k); put(o, TH, p.x * k, p.y * k, p.z * k); }

  /** The throwing arm: shoulder, elbow and wrist in the plane that stands on the line to the point he aims at; the dart in his fingers, or, when it has gone, the hand that points after it. */
  private cast: Lead = (o) => {
    const b = this.build, t = this.trunk.v, a = this.arm.v, th = a[FORE], up = a[UPPER], nose = a[NOSE], gone = this.tau - THROW.off, snap = ease(-0.01, 0.15, gone), open = ease(0, 0.06, gone); shoulder(b, true, t[LEAN], t[TWIST], t[SIDE], t, HIPS, S); G.copy(this.goal).applyMatrix4(this.into);
    D.set(G.x - S.x, 0, G.z - S.z).normalize(); L.set(D.z, 0, -D.x); E.copy(S).addScaledVector(D, b.upper * Math.cos(up)); E.y += b.upper * Math.sin(up); W.copy(E).addScaledVector(D, b.fore * Math.cos(th)).addScaledVector(L, b.fore * Math.sin(th) * Math.sin(a[IN])); W.y += b.fore * Math.sin(th) * Math.cos(a[IN]);
    { const l = b.upper + b.fore, d = W.distanceTo(S), most = 0.975 * l, from = 0.9 * l; if (d > from) W.sub(S).multiplyScalar((from + (most - from) * Math.tanh((d - from) / (most - from))) / d).add(S); } /* out it goes softly and not quite straight: an arm at its very end stands still until what it follows has come back to it */
    P.set(G.x - W.x, 0, G.z - W.z).normalize(); L.set(P.z, 0, -P.x); const cn = Math.cos(nose), sn = Math.sin(nose); Z.copy(P).multiplyScalar(cn); Z.y = sn; Y.copy(P).multiplyScalar(-sn); Y.y = cn; DM.makeBasis(L, Y, Z); const h = b.pinch; F.fromArray(h.fingers).transformDirection(DM); X.fromArray(h.palm).transformDirection(DM);
    if (snap > 0) { const q = th - 0.2; T.copy(P).multiplyScalar(Math.cos(q)); T.y = Math.sin(q); F.lerp(T, snap).normalize(); T.copy(P).multiplyScalar(Math.sin(q)).addScaledVector(L, 0.35); T.y = -Math.cos(q); X.lerp(T, snap).normalize(); }
    /* the palm lies before the wrist */ X.addScaledVector(F, -X.dot(F)).normalize(); T.copy(W).addScaledVector(F, b.palm[0]).addScaledVector(X, b.palm[1]); put(o, AT, T.x, T.y, T.z); put(o, FI, F.x, F.y, F.z); put(o, PA, X.x, X.y, X.z); this.close(o, 1 - open); if (open > 0) { o[CU] += (0.12 - o[CU]) * snap; o[CU + 1] += (0.1 - o[CU + 1]) * snap; o[CU + 2] += (0.16 - o[CU + 2]) * snap; }
    T.copy(E).addScaledVector(S, -0.5).addScaledVector(W, -0.5).normalize(); T.y -= 0.15; put(o, EL, T.x, T.y, T.z); o[WE] = 1; o[GI] = 0;
  };
  /** The angles of that arm: at ease before the chest, before the eye, and through the throw. */
  private low: Lead = (o) => { o[FORE] = 52 * DEG; o[UPPER] = -62 * DEG; o[NOSE] = 9 * DEG; o[IN] = 16 * DEG; };
  private high: Lead = (o) => {
    const s = this.style, t = this.tau, { back, off, rest } = THROW; let th = s.set, up = s.upper, nose = 5; if (t >= 0) {
      const k = ease(0, back, t), way = s.back - s.off, w = (3 * way) / (off - back); if (t < back) th = s.set + (s.back - s.set) * k; else if (t < off) { const u = (t - back) / (off - back); th = s.back - way * u * u * u; } else { const u = Math.min(1, (t - off) / rest), v = 1 - u; th = s.off - (w * rest * (1 - v * v * v)) / 3; }
      up = s.upper - 2 * k + 5 * ease(back, off, t) + 22 * ease(off - 0.04, off + 0.24, t); const c = this.climb / DEG; nose = 5 + (s.back - s.set) * 0.5 * k; nose += (c - nose) * ease(back, off, t);
    } o[FORE] = th * DEG; o[UPPER] = up * DEG; o[NOSE] = nose * DEG; o[IN] = s.inward * DEG;
  };

  // ---- back, hips, feet -----------------------------------------------------------------------------------------------------------------------
  private easy: Lead = (o) => { o.fill(0); };
  /** The line to the board as he has it: `D`. */
  private ahead(): void { D.set(0, 0, 1).transformDirection(this.into); }
  /** Behind the line: leaning a little to the board, his weight on the foot ahead. */
  private stance: Lead = (o) => { this.bend(o, 0.11, 0.06); }; private keen: Lead = (o) => { const t = this.tau, k = t < 0 ? 0 : ease(THROW.back - 0.04, THROW.off + 0.1, t) - ease(0.6, 1.1, t); this.bend(o, 0.15 + 0.03 * k, 0.085 + 0.015 * k); o[HEAD] = 0.03; o[HEAD + 2] = -0.07; };
  private bend(o: Float64Array, tip: number, on: number): void { this.ahead(); o.fill(0); o[LEAN] = tip * D.z; o[SIDE] = tip * D.x; o[TWIST] = 0.05; o[HIPS] = D.x * on; o[HIPS + 1] = -0.012; o[HIPS + 2] = D.z * on; }
  private atBoard: Lead = (o) => { o.fill(0); o[LEAN] = 0.04; o[TWIST] = -0.03; o[HEAD] = 0.06; };
  /** Near enough to reach a point of the lane with the right hand: that shoulder ahead, hips and back towards it, and on tiptoe when it is high. */
  private reach(p: THREE.Vector3, o: Float64Array): void {
    o.fill(0); o[LEAN] = 0.08; o[TWIST] = 0.13; const b = this.build, most = (b.upper + b.fore) * 0.93; T.copy(p).applyMatrix4(this.into); T.y -= 0.085; T.z -= 0.05; for (let i = 0; i < 5; i++) {
      shoulder(b, true, o[LEAN], o[TWIST], o[SIDE], o, HIPS, S); W.copy(T).sub(S); const d = W.length(), lack = d - most; if (lack <= 0) break; W.multiplyScalar(lack / d); o[HIPS] = clamp(o[HIPS] + W.x * 0.8, -0.13, 0.13); o[HIPS + 2] = clamp(o[HIPS + 2] + W.z * 0.8, 0, 0.12); o[HIPS + 1] = clamp(o[HIPS + 1] + Math.max(0, W.y) * 0.9, 0, 0.065); o[SIDE] = clamp(o[SIDE] + Math.max(0, W.y) * 1.2, 0, 0.22); o[LEAN] = clamp(o[LEAN] + W.z * 0.5, 0, 0.2);
    }
  }
  /** So far over a dart on the ground is the middle of the hand above where it would hold it: the tips of long fingers take it, and do not dig into the paving. */ private get above(): number { return this.doll.build === 'f' ? 0.044 : 0.031; }
  /** Down to a thing on the ground, only as far as it takes: the knees bend, the back does the rest, and the right shoulder sinks before the left one. */
  private crouch(p: THREE.Vector3, o: Float64Array): void {
    const b = this.build, most = (b.upper + b.fore) * 0.965; T.copy(p).applyMatrix4(this.into); T.y += this.above + 0.085; let lo = 0, hi = 1; for (let i = 0; i < 8; i++) { const k = i < 7 ? (lo + hi) / 2 : hi; o.fill(0); o[LEAN] = 0.84 + 0.44 * k; o[TWIST] = 0.12 + 0.36 * k; o[SIDE] = -0.08 - 0.34 * k; o[HEAD] = -0.12; o[HEAD + 2] = 0.12 + 0.2 * k; o[HIPS] = 0.015; o[HIPS + 1] = -0.36 - 0.22 * k; o[HIPS + 2] = -0.07; shoulder(b, true, o[LEAN], o[TWIST], o[SIDE], o, HIPS, S); if (W.copy(T).sub(S).length() > most) lo = k; else hi = k; }
  }
  /** Between his hands. */ private mine = new THREE.Vector3(); private half = new THREE.Vector3();

  // ---- every frame ---------------------------------------------------------------------------------------------------------------------------
  /** First: the figure as it is drawn now shows what was planned last. His darts go where its hands are. */
  read(dt: number): void {
    const { doll, into } = this; doll.read(); into.copy(doll.at).invert(); this.grow(); for (const side of SIDES) {
      const m = this.miss[side]; if (this.touch[side]) { doll.hand(side, M); P.setFromMatrixPosition(M).applyMatrix4(into).sub(this.wanted[side]).negate(); m.addScaledVector(P, 1 - Math.exp(-9 * dt)); if (m.length() > 0.05) m.setLength(0.05); } else m.multiplyScalar(Math.exp(-5 * dt));
    }
    for (const h of this.held) { h.t += dt; const u = ease(0, h.span, h.t); doll.hand(h.side, M); M.multiply(N.compose(P.lerpVectors(h.p0, h.p1, u), Q.slerpQuaternions(h.q0, h.q1, u), ONE)); this.worldOf(M, h.dart.at); h.dart.moved(); }
    this.mine.set(this.left.v[AT], this.left.v[AT + 1] + 0.05, this.left.v[AT + 2]).applyMatrix4(doll.at);
  }
  /** Then: what he does next. */
  step(dt: number): void {
    const was = this.tau, d = dt * this.tempo; if (this.tau >= 0) { this.tau += dt; if (was < THROW.off && this.tau >= THROW.off) { const h = this.last('right'); if (h) { this.let(h); this.onOff?.(h.dart, this.laneOf(h.dart.at, BACK)); } } }
    this.mood.t += dt; this.clock += d; this.soon = 1 - Math.exp(-14 * d); if (this.desk) this.mid.lerp(this.pen, 1 - Math.exp(-3.2 * d)); while (this.cues.length && this.cues[0].t <= this.clock) this.cues.shift()!.f();
    this.trunk.step(d); this.arm.step(this.tau >= 0 ? dt : d); this.left.step(d); this.right.step(this.tau >= 0 ? dt : d); this.walkFeet(d); this.write();
  }
  /** On his own feet from where they stood into the stance and back: one after the other, unless the figure does that itself. Most of the time they stand where they belong, and then nothing is done here. */
  private walkFeet(dt: number): void {
    const on = this.stand, w = this.goes, hs = this.heels, y = this.trunk.v[HIPS + 1]; if (on === 1) this.ahead(); const news = on !== this.went || (on === 1 && Math.abs(D.x - this.way[0]) + Math.abs(D.z - this.way[1]) > 1e-3);
    if (news) { this.went = on; this.way[0] = D.x; this.way[1] = D.z; if (on === 1) { const a = this.build.ankle, s = STANCE; w[0] = D.x * s.left + D.z * s.wide + a[0]; w[1] = D.z * s.left - D.x * s.wide - a[2]; w[2] = D.x * s.right - a[0]; w[3] = D.z * s.right - a[2]; } else if (on === 2) { w[0] = 0.01; w[1] = 0.17; w[2] = 0; w[3] = -0.18; } else w[0] = w[1] = w[2] = w[3] = 0; }
    const tip = y > 0.004 ? Math.min(0.55, y * 8) : 0, a = Math.max(tip, on === 1 ? 0.3 : 0) - hs[0], b = Math.max(tip, on === 2 ? 0.6 * ease(0.08, 0.36, -y) : 0) - hs[1]; /* on tiptoe, on the ball of the foot behind, or of the one he kneels over */
    if (!news && this.rests && Math.abs(a) < 1e-3 && Math.abs(b) < 1e-3) return;
    const f = this.feet, p = this.plan, st = p.step!, he = p.heel!, soon = 1 - Math.exp(-9 * dt); hs[0] += a * soon; hs[1] += b * soon; st[0] = st[1] = 0; he[0] = hs[0]; he[1] = hs[1]; let s = this.stepping; if (this.doll.steps) f.set(w); else {
      if (!s) { const l = far(w[0] - f[0], w[1] - f[1]), r = far(w[2] - f[2], w[3] - f[3]), i = l > r ? 0 : 1; if (Math.max(l, r) > 0.035) s = this.stepping = { foot: i as 0 | 1, t: 0, from: [f[i * 2], f[i * 2 + 1]], to: [w[i * 2], w[i * 2 + 1]] }; }
      if (s) { s.t += dt; const u = ease(0, 0.36, s.t), i = s.foot * 2; f[i] = s.from[0] + (s.to[0] - s.from[0]) * u; f[i + 1] = s.from[1] + (s.to[1] - s.from[1]) * u; st[s.foot] = 0.045 * hump(0, 0.36, s.t); he[s.foot] += 0.25 * hump(-0.05, 0.3, s.t); if (s.t >= 0.36) this.stepping = null; }
    } this.rests = !s; for (let i = 0; i < 4; i++) p.feet![i] = f[i];
  }
  private write(): void {
    const t = this.trunk.v, p = this.plan; p.lean = t[LEAN]; p.twist = t[TWIST]; p.side = t[SIDE]; for (let i = 0; i < 3; i++) { p.head![i] = t[HEAD + i]; p.shift![i] = t[HIPS + i]; p.face![i] = t[FACE + i]; } if (this.look) { this.doll.world(P.copy(this.look)); this.eye.x = P.x; this.eye.y = P.y; this.eye.z = P.z; p.gaze = this.eye; } else p.gaze = null;
    const m = this.mood; if (m.palm && m.t > m.span - 0.5) { m.palm = false; if (!this.cues.length && !this.armed) this.right.follow(this.free, 0.55); } const w = m.t < m.span ? ease(0, 0.25, m.t) * (1 - ease(m.span - 0.45, m.span, m.t)) : 0; if (w > 0) { const f = p.face!, h = p.head!; f[0] += (m.glad ? 0.85 : 0.25) * w; f[1] += (m.glad ? 0.3 : 0.9) * w; f[2] += (m.glad ? 0.12 : 0) * w; if (m.glad) h[0] += 0.17 * hump(0.15, 0.6, m.t) + 0.12 * hump(0.6, 1.05, m.t); else { h[2] += 0.15 * w; h[0] += 0.05 * w; } }
    this.fill(this.left.v, this.lg, 'left'); this.fill(this.right.v, this.rg, 'right'); if (this.stepping) p.shift![0] += (this.stepping.foot ? 0.02 : -0.02) * hump(0, 0.36, this.stepping.t);
  }
  private fill(v: Float64Array, g: ReturnType<typeof grasp>, side: 'left' | 'right'): void {
    const m = this.miss[side], c = side === 'right', free = 1 - clamp(v[WE], 0, 1); /* the arm goes back to the walk only when the hand is nearly beside the leg again: half way up it is turned so far from there that it would flip round */ g.w = 1 - free * free * free; g.girdle = v[GI]; g.spread = this.spread; this.wanted[side].set(v[AT], v[AT + 1], v[AT + 2]); g.at[0] = v[AT] + m.x; g.at[1] = v[AT + 1] + m.y; g.at[2] = v[AT + 2] + m.z; for (let i = 0; i < 3; i++) { g.fingers[i] = v[FI + i]; g.palm[i] = v[PA + i]; g.curl[i] = clamp(v[CU + i], 0, 1.05); g.elbow[i] = v[EL + i]; }
    if (!c && !this.count) { g.thumb = undefined; this.thumb.set(0, 0, 0); return; } Y.set(v[FI], v[FI + 1], v[FI + 2]).normalize(); Z.set(v[PA], v[PA + 1], v[PA + 2]).addScaledVector(Y, -(v[PA] * Y.x + v[PA + 1] * Y.y + v[PA + 2] * Y.z)).normalize(); X.crossVectors(Y, Z); thumbTip(this.build, g.curl[0], T); if (c) { T.x += v[TH]; T.y += v[TH + 1]; T.z += v[TH + 2]; } else { let i = 1; for (const h of this.held) if (h.side === 'left' && (h.place === 2 || (h.place === 0 && i === 1))) i = h.place; /* the nearest dart, unless he has opened his hand for the next one */ W.copy(this.onto[i]).multiplyScalar(clamp((v[CU] - SHUT) / 0.03 + 1, 0, 1)); T.x = -T.x; T.add(this.thumb.lerp(W, this.soon)); } const q = (g.thumb ??= [0, 0, 0]); q[0] = g.at[0] + X.x * T.x + Y.x * T.y + Z.x * T.z; q[1] = g.at[1] + X.y * T.x + Y.y * T.y + Z.y * T.z; q[2] = g.at[2] + X.z * T.x + Y.z * T.y + Z.z * T.z;
  }
}
/** A way in the frame of a dart that is turned about its length; cosine and sine of the angle. */ const rolled = (v: readonly number[], c: number, s: number, out: THREE.Vector3): THREE.Vector3 => out.set(v[0] * c - v[1] * s, v[0] * s + v[1] * c, v[2]);
/** From which side the hand comes to a dart that hangs in the shelf. */ const HANG_ROLL = 0.9; /** So much nearer to its tail the chalk is held than a dart, metres. */ const BACKWARD = 0.024;
/** Radians for every metre of a stroke by which the hand turns about its wrist, a hand's length away from the end of the chalk: half of the stroke. */ const WRIST = 0.5 / 0.14;
/** As Math.hypot, which makes an array of its own each time. */ const far = (x: number, z: number): number => Math.sqrt(x * x + z * z); const SIDES = ['left', 'right'] as const; /** How the right hand lays a dart into the left one, and how it takes one out of it. */ const LAY_ROLL = -1.69, TAKE_ROLL = -1.92;
