import * as THREE from 'three';
import type { PlayerAnimator } from '../../../characters/playerAnimator.ts';
import type { GameContext } from '../../../core/types.ts';
import type { PlayerSystem } from '../../../player/player.ts';
import type { Atlas } from '../../../ui/geo.ts';
import type { Grasp, Handling, Move, Spot3, Trio } from '../../contracts.ts';
import { follow, glide, grasp, held, holding, toward, type Hold, type Key } from '../../hands.ts';
import { Eyes } from './eyes.ts';
import { GRIP, HALF, Phone, READ } from './phone.ts';

/**
 * What he does with his body in this game: he takes the telephone out of his pocket and holds it before his eyes, puts it away again, is glad or laughs at himself, and looks round where he has been set down, every time in another way.
 * All of it gives way the moment the visitor wants to walk. Only the telephone finds its way back into the pocket first, for that can be done while walking.
 * One hand is enough for everything that matters: in the rain he keeps his umbrella in the other.
 */

const clamp = (x: number, a: number, b: number): number => (x < a ? a : x > b ? b : x), D = Math.PI / 180;
/** Starts and ends at rest, without a jerk: the way a hand goes from one place to another. */
const ease = (u: number): number => { const t = clamp(u, 0, 1); return t * t * t * (10 - 15 * t + 6 * t * t); };

/** Seconds: from when on the telephone is in the hand, when the map may cover the picture, when the hand is there; until when it is in the hand on its way back, and the end. */
const TAKE = { has: 0.14, up: 0.36, over: 0.48 } as const, PUT = { has: 0.59, over: 1.02 } as const;
/** Where a hand hangs, from the chest: the right one. */
const REST: Key = [0, 0, -0.19, -0.48, 0.03, -0.15, -0.96, 0.22, 0.96, -0.2, -0.22, 0.2, 0.2, 0.2];
/** Where the tip of a thumb is from the palm (to the side of the thumb, along the fingers, out of the palm): by itself, for a hand that is closed by c, as a + b c + d c²; and laid over the fingers of a fist. */
const FREE: Readonly<Record<'f' | 'm', readonly [a: Trio, b: Trio, d: Trio]>> = { f: [[0.0623, -0.0054, -0.0052], [0.0179, -0.0206, 0.0165], [0.0004, -0.0005, -0.0179]], m: [[0.0639, -0.0128, 0.006], [0.0219, -0.0253, 0.0123], [-0.002, 0.0023, -0.0197]] }, SHUT: Trio = [-0.008, 0.028, 0.05];
/** Which way an elbow points when the arm hangs or does nothing special. */ const ELBOW: Trio = [-0.5, -0.15, -0.85], /** … and while the hand is on its way up or down before the body. */ LOWER: Trio = [-0.5, -1.1, -0.2];
/** The telephone before his eyes, in the frame of the chest: where its middle is, and which way the screen looks. */
const AT: Trio = [-0.02, 0.045, 0.325], TO: Trio = [0.06, 0.66, -0.75];
type Sex = 'f' | 'm';
/** The two ways of the hand, to the pocket and up, and back again: the fingers close as this hand needs it. */
function ways(s: Sex): { takes: readonly Key[]; puts: readonly Key[] } {
  Z.set(...TO).normalize(); X.set(-1, 0, 0).addScaledVector(Z, Z.x).normalize(); Y.crossVectors(Z, X); const g = holding(M.makeBasis(X, Y, Z).setPosition(...AT), READ[s], grasp()), a = GRIP[s].curl, b = READ[s].curl, half: Trio = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2], read = (t: number): Key => [t, 1, ...g.at, ...g.fingers, ...g.palm, ...b] as unknown as Key;
  return {
    takes: [REST, [0.14, 1, -0.15, -0.355, 0.125, 0.1, -0.98, -0.1, 0.45, 0.05, -0.9, 0.05, 0.02, 0.02], [0.2, 1, -0.14, -0.375, 0.12, 0.1, -0.98, -0.1, 0.45, 0.05, -0.9, ...a], [0.33, 1, -0.15, -0.16, 0.25, 0.3, 0.05, 0.95, 0.88, 0.35, -0.3, ...half], read(TAKE.over)],
    puts: [read(0), [0.3, 1, -0.16, -0.17, 0.25, 0.28, -0.1, 0.95, 0.9, 0.3, -0.25, ...half], [0.52, 1, -0.145, -0.355, 0.125, 0.1, -0.98, -0.1, 0.45, 0.05, -0.9, ...a], [0.62, 1, -0.14, -0.375, 0.12, 0.1, -0.98, -0.1, 0.45, 0.05, -0.9, 0.05, 0.02, 0.02],
      [0.76, 0.9, -0.175, -0.36, 0.115, 0, -0.97, 0.1, 0.7, 0, -0.7, 0.15, 0.14, 0.14], [1.02, 0, REST[2], REST[3], REST[4], REST[5], REST[6], REST[7], REST[8], REST[9], REST[10], 0.2, 0.2, 0.2]],
  };
}

/** Seconds; the eyes, degrees to the left and down; the back turned to the left, bent forward, leaning to the left (radians); hips to the left (metres); head tilted to the left, shaken (radians); smile, eyebrows. */
type Row = readonly [t: number, left: number, down: number, twist: number, lean: number, side: number, hips: number, tilt: number, shake: number, smile: number, brow: number];
/** A hand that goes to a place on his body, rests there and comes back. */
interface Reach { on: 'head' | 'chest' | 'elbow'; /** From the head, the chest or the elbow of his other arm. */ at: Trio; fingers: Trio; palm: Trio; curl: Trio; elbow: Trio; /** Sets out, is there, leaves, is back: seconds. */ go: readonly [number, number, number, number]; /** How far beside the straight line it passes. */ arc: Trio; /** Scratches from … to. */ rub?: readonly [number, number] }
interface Act { rows: readonly Row[]; right?: Reach; /** Only when that hand holds no umbrella. */ left?: Reach; keys?: readonly Key[]; /** Where its elbow points on that way. */ elbow?: Trio; /** A recorded movement, from … to. */ say?: readonly [Move, number, number]; /** Seconds, and how high he goes up on his toes, metres; how far his mouth is open. */ toes?: readonly (readonly [number, number])[]; mouth?: readonly (readonly [number, number])[] }
const O = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0] as const, rest = (t: number): Row => [t, ...O];

/** Where am I? Five ways to ask that without a word. */
const LOOKS: readonly Act[] = [
  { rows: [rest(0), [0.42, 46, -3, 0.15, 0, 0, 0.01, 0, 0, 0, 0.3], [0.8, 54, -6, 0.2, 0, 0, 0.013, 0.03, 0, 0, 0.35], [1.35, -44, -4, -0.15, 0, 0, -0.01, 0, 0, 0, 0.35], [1.75, -53, -7, -0.2, 0, 0, -0.013, -0.03, 0, 0.05, 0.35], [2.35, 0, 2, 0, 0, 0, 0, 0, 0, 0.2, 0.3], rest(3.1)], say: ['shrug', 1.35, 9] },
  { rows: [rest(0), [0.5, -34, -2, -0.1, 0, 0, -0.01, 0, 0, 0, 0], [0.75, -40, -3, -0.13, 0.03, 0, -0.012, 0, 0, 0, 0], [1.75, 40, -4, 0.16, 0.03, 0, 0.012, 0, 0, 0, 0.1], [2, 44, -4, 0.17, 0.02, 0, 0.012, 0, 0, 0, 0.1], rest(2.65)],
    right: { on: 'head', at: [-0.078, 0.122, 0.112], fingers: [0.9, 0.16, 0.22], palm: [0.02, -0.9, 0.42], curl: [0.1, 0.12, 0.14], elbow: [-0.9, -0.4, 0.05], go: [0.08, 0.66, 2.1, 2.72], arc: [-0.07, 0, 0.25] } },
  { rows: [rest(0), [0.4, 36, -2, 0.1, 0, 0, 0.012, 0, 0, 0, 0.1], [0.85, 42, 0, 0.12, 0, 0, 0.014, -0.05, 0, 0, 0.1], [1.45, -22, 6, -0.06, 0.02, 0, 0.004, -0.13, 0, 0.1, 0.35], [1.8, -30, 4, -0.08, 0.02, 0, 0, -0.12, 0, 0.12, 0.3], rest(2.5)],
    right: { on: 'head', at: [-0.092, 0.1, -0.068], fingers: [0.5, 0.72, -0.48], palm: [0.72, 0, 0.7], curl: [0.2, 0.34, 0.36], elbow: [-0.92, 0.1, 0.35], go: [0.28, 0.94, 1.75, 2.42], arc: [-0.12, -0.02, 0.29], rub: [0.9, 1.72] } },
  { rows: [rest(0), [0.45, 6, -8, 0, -0.03, 0, 0.016, 0, 0, 0, 0], [0.95, 44, -17, 0.12, -0.04, 0, 0.018, 0.03, 0, 0, 0.15], [1.25, 47, -17, 0.13, -0.04, 0, 0.018, 0.03, 0, 0, 0.15], [1.95, -42, -12, -0.12, -0.03, 0, 0.012, -0.02, 0, 0, 0.15], [2.2, -45, -10, -0.13, -0.02, 0, 0.01, -0.02, 0, 0, 0.1], rest(2.9)],
    right: { on: 'chest', at: [-0.152, -0.268, 0.028], fingers: [0.42, -0.42, 0.8], palm: [0.93, 0, -0.36], curl: [0, 0.18, 0.2], elbow: [-1, 0, -0.25], go: [0.06, 0.55, 2.3, 2.85], arc: [-0.09, 0.02, -0.02] }, left: { on: 'chest', at: [0.152, -0.268, 0.028], fingers: [-0.42, -0.42, 0.8], palm: [-0.93, 0, -0.36], curl: [0, 0.18, 0.2], elbow: [1, 0, -0.25], go: [0.02, 0.5, 2.36, 2.9], arc: [0.09, 0.02, -0.02] } },
  { rows: [rest(0), [0.55, 12, 4, 0, 0.02, 0, -0.012, 0.05, 0, 0, 0], [0.95, 34, -2, 0.08, 0.02, 0, -0.014, 0.08, 0, 0, 0.25], [1.25, 37, -3, 0.09, 0.02, 0, -0.014, 0.08, 0, 0, 0.3], [1.9, -9, -6, -0.02, 0.01, 0, -0.012, -0.05, 0, 0, 0.35], [2.15, -12, -6, -0.02, 0.01, 0, -0.012, -0.06, 0, 0.05, 0.35], [2.42, -5, 11, 0, 0.03, 0, -0.006, 0, 0, 0.2, 0.1], [2.65, -3, 2, 0, 0.02, 0, 0, 0, 0, 0.25, 0.1], rest(3.2)],
    right: { on: 'head', at: [-0.035, -0.062, 0.118], fingers: [0.42, 0.86, -0.1], palm: [0.25, -0.1, -0.95], curl: [0.25, 0.3, 0.82], elbow: [-0.35, -0.9, -0.1], go: [0.08, 0.72, 2.5, 3.1], arc: [-0.03, 0, 0.12] }, left: { on: 'elbow', at: [0.012, -0.05, 0.012], fingers: [-0.95, 0.16, 0.2], palm: [0.1, 0.96, -0.2], curl: [0.15, 0.42, 0.46], elbow: [0.85, -0.42, 0.3], go: [0.14, 0.84, 2.42, 3.12], arc: [0.07, 0, 0.27] } },
];

const HANGS = REST.slice(1) as unknown as readonly [number, number, number, number, number, number, number, number, number, number, number, number, number];
/** Within a few steps of the true place: the fist goes up beside his shoulder and comes down to the hip, twice. */
const FIST: Act = {
  rows: [rest(0), [0.2, 0, 2, 0.02, 0, 0, 0, 0, 0, 0.5, 0.3], [0.46, 0, -4, 0.07, -0.03, 0.02, 0.004, 0, 0, 0.85, 0.4], [0.66, 0, 11, -0.14, 0.12, -0.03, -0.01, 0, 0, 0.95, 0.1], [0.86, 0, 3, -0.04, 0.05, -0.01, -0.004, 0, 0, 0.95, 0.2], [1.04, 0, 10, -0.13, 0.1, -0.03, -0.01, 0, 0, 0.9, 0.1], [1.4, 0, 2, -0.03, 0.02, 0, 0, 0, 0, 0.6, 0.1], rest(1.9)],
  keys: [REST, [0.14, 1, -0.24, -0.36, 0.11, -0.02, -0.4, 0.92, 0.98, 0.1, -0.15, 0.25, 0.7, 0.7], [0.42, 1, -0.3, 0.17, 0.15, 0.1, 0.99, 0.08, 0.6, 0, -0.8, 0.3, 1.3, 1.3], [0.5, 1, -0.3, 0.19, 0.148, 0.1, 0.99, 0.05, 0.6, 0, -0.8, 0.3, 1.3, 1.3], [0.68, 1, -0.3, -0.15, 0.125, 0.08, 0.5, 0.86, 0.86, 0.4, -0.3, 0.3, 1.3, 1.3], [0.86, 1, -0.3, 0.035, 0.165, 0.1, 0.86, 0.5, 0.72, 0.15, -0.66, 0.3, 1.3, 1.3], [1.05, 1, -0.3, -0.16, 0.125, 0.08, 0.46, 0.88, 0.86, 0.4, -0.3, 0.3, 1.3, 1.3], [1.24, 1, -0.29, -0.2, 0.12, 0.06, 0.2, 0.97, 0.92, 0.3, -0.25, 0.25, 1, 1], [1.8, ...HANGS]], elbow: [-0.55, -0.7, -0.45], mouth: [[0.36, 0], [0.5, 0.26], [0.8, 0.14], [1.1, 0]],
};
/** The same another time: both fists beside his head, and for a moment he stands on his toes. */
const BOTH = (x: number): Reach => ({ on: 'chest', at: [-0.27 * x, 0.245, 0.13], fingers: [0.12 * x, 0.98, 0.05], palm: [0.55 * x, 0, -0.83], curl: [0.3, 1.3, 1.3], elbow: [-0.6 * x, -0.8, -0.05], go: [0, 0.46, 0.92, 1.5], arc: [-0.02 * x, 0, 0.24] });
const ARMS: Act = { rows: [rest(0), [0.25, 0, 0, 0, 0.03, 0, 0, 0, 0, 0.6, 0.3], [0.5, 0, -7, 0, -0.04, 0, 0, 0, 0, 0.95, 0.5], [0.9, 0, -5, 0, -0.02, 0, 0, 0, 0, 0.95, 0.4], [1.3, 0, 2, 0, 0.02, 0, 0, 0, 0, 0.6, 0.2], rest(1.8)], right: BOTH(1), left: BOTH(-1), toes: [[0.2, 0], [0.45, 0.036], [0.75, 0.034], [1.05, 0], [2, 0]], mouth: [[0.25, 0], [0.45, 0.28], [0.9, 0.18], [1.2, 0]] };
/** Not bad: a nod to himself. */
const WELL: Act = { rows: [rest(0), [0.28, 0, -4, 0, 0, 0, 0, 0.03, 0, 0.35, 0.4], [0.55, 0, 13, 0, 0.02, 0, 0, 0.03, 0, 0.45, 0.2], [0.8, 0, 1, 0, 0, 0, 0, 0.02, 0, 0.45, 0.25], [1.05, 0, 11, 0, 0.02, 0, 0, 0, 0, 0.4, 0.1], rest(1.5)] };
/** Far off: he laughs at himself, shakes his head, and one hand says so, too. */
const MISS: Act = {
  rows: [rest(0), [0.25, 0, 5, 0, 0, 0, 0, 0, 0, 0.7, 0.2], [0.48, 0, 13, 0.05, 0.02, 0, 0.006, 0.05, 0.36, 0.9, 0.1], [0.82, 0, 17, -0.06, 0.04, 0, -0.006, -0.03, -0.38, 0.95, 0.1], [1.16, 0, 14, 0.04, 0.04, 0, 0.005, 0.03, 0.3, 0.9, 0.2], [1.47, 0, 9, -0.03, 0.03, 0, 0, 0, -0.2, 0.75, 0.3], [1.75, 0, 3, 0, 0, 0, 0, 0, 0.05, 0.5, 0.3], rest(2.3)],
  keys: [[0.72, ...HANGS], [0.9, 1, -0.25, -0.39, 0.09, -0.15, -0.7, 0.7, 0.9, 0.35, -0.05, 0.15, 0.15, 0.18], [1.24, 1, -0.365, -0.19, 0.14, -0.62, 0.16, 0.77, 0.3, 0.95, 0.05, 0.05, 0.1, 0.14], [1.58, 1, -0.37, -0.185, 0.14, -0.64, 0.16, 0.75, 0.28, 0.95, 0.05, 0.05, 0.1, 0.14], [2.2, ...HANGS]], mouth: [[0.22, 0], [0.4, 0.26], [0.54, 0.12], [0.7, 0.3], [0.86, 0.14], [1.02, 0.26], [1.18, 0.1], [1.32, 0.18], [1.6, 0]],
};
/** As close as this, he is glad; farther off than that, he laughs. Metres. */
const NEAR = 30, WIDE = 160;

const mix = (a: Trio, b: Trio, u: number, out: Trio): void => { for (let i = 0; i < 3; i++) out[i] = a[i] + (b[i] - a[i]) * u; };
const V = new THREE.Vector3(), W = new THREE.Vector3(), M = new THREE.Matrix4(), N = new THREE.Matrix4(), X = new THREE.Vector3(), Y = new THREE.Vector3(), Z = new THREE.Vector3(), Q = new THREE.Quaternion(), ONE = new THREE.Vector3(1, 1, 1);
/** Out of his own eyes, the telephone before the lens (metres; +X right, −Z ahead) and how it is turned: he holds it higher then than one would, for a picture ends where the eyes of a real person do not. */
const HIGH = { at: new THREE.Vector3(0.012, -0.05, -0.3), turn: new THREE.Quaternion().setFromEuler(new THREE.Euler(-0.14, -0.03, 0.015)) };

export class Acting {
  /** The telephone is before his eyes, or as good as. */ up = false; /** Made when it is wanted for the first time. */ readonly phone: Phone; private readonly ways: Readonly<Record<Sex, { takes: readonly Key[]; puts: readonly Key[] }>>;
  private phase: 'none' | 'takes' | 'holds' | 'puts' = 'none'; private t = 0; private rate = 1; private times = 0; /** How far it has been turned in the hand from the way it sits in a pocket to the way one reads it. */ private turned = 0; private has = false;
  private act: Act | null = null; private a = 0; private wait = 0; private queue: Act[] = []; /** The recorded movement: not yet, going on, done. */ private said = 0; private readonly right = grasp(); private readonly left = grasp(); private readonly was = grasp(); /** Seconds since the hand was called away from something else. */ private since = 9;
  private readonly gaze: Spot3 = { x: 0, y: 0, z: 0 }; private readonly h: Handling = { right: this.right, left: this.left, head: [0, 0, 0], face: [0, 0, 0], shift: [0, 0, 0], heel: [0, 0] }; private on = false; private readonly hold: Hold = { at: [0, 0, 0], fingers: [0, 0, 0], palm: [0, 0, 0], curl: [0, 0, 0] };
  private readonly eyes: Eyes; /** The hand that holds it before his own eyes, and how much that counts. */ private readonly close = grasp(); private mine = 0;

  constructor(private readonly ctx: GameContext, private readonly player: PlayerSystem, atlas: Atlas) {
    this.eyes = new Eyes(ctx, player); const o = (this.phone = new Phone(atlas)).object; this.ways = { f: ways('f'), m: ways('m') };
    player.lenses.push(this.lens); const r = ctx.renderer, was = r.getRenderTarget(), rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType }), all = new THREE.Group(); all.add(o); o.visible = true; r.setRenderTarget(rt); const done = r.compileAsync(all, ctx.camera, ctx.scene).catch(() => undefined); r.setRenderTarget(was); r.initTexture(o.material.emissiveMap!); void done.then(() => rt.dispose()); // its program is ready before he puts his hand into the pocket
  }

  // ---- what the game says ----------------------------------------------------------------------------------------------------------
  /** He has been set down at the place with this number; `off`: how far he was from the last one with his guess, and the telephone is still before his eyes. */
  arrives(n: number, off: number | null): void { this.queue = []; this.act = null; if (off !== null) { this.lower(); this.react(off); } this.queue.push(LOOKS[n % LOOKS.length]); this.next(off === null ? 0.15 : this.wait); }
  takes(): void { this.drops(); this.times++; this.rate = [1, 1.25, 1.45][Math.min(this.times, 3) - 1]; const p = this.phase, t = this.t; this.begin('takes', p === 'puts' ? (t < PUT.has ? 0.24 : t < 0.8 ? 0.1 : 0) : 0); }
  /** The pictures come so slowly that the map does not wait for the end of the movement: behind it he has the telephone before his eyes already. */
  now(): void { if (this.phase !== 'takes') return; const r = this.right; this.phase = 'holds'; this.t = TAKE.over; this.up = this.has = true; this.turned = 1; this.since = 9; follow(this.ways[this.sex].takes, TAKE.over, r); this.fold(r, 0); }
  /** The map is gone, and he goes on. */ puts(): void { if (this.phase !== 'none') this.lower(); }
  /** The game is over. */ ends(off: number): void { this.queue = []; this.act = null; this.puts(); this.react(off); this.next(this.wait); this.times = 0; }
  away(): void { this.drops(); this.puts(); this.times = 0; }
  /** Nothing of it any more, at once: he is somewhere else. */ drop(): void { this.drops(); this.phase = 'none'; this.has = this.up = false; this.turned = 0; this.off(); this.eyes.off(); this.times = 0; }

  private react(off: number): void { const umbrella = (this.player.figure?.umbrella ?? 0) > 0.04, a = off > WIDE ? MISS : off > NEAR ? WELL : umbrella || this.times % 2 ? FIST : ARMS; this.queue.push(a); this.wait = a === FIST || a === ARMS ? PUT.over - Math.min(0, this.t) : 0.3; }
  /** Out of his own eyes the map is seen to go back into the telephone, so that stays where it is until then. */ private lower(): void { this.begin('puts', this.eyes.first ? -0.21 : 0); this.rate = 1; }
  private begin(p: 'takes' | 'puts', t: number): void { const { was: w, right: r } = this; w.at = [...r.at]; w.fingers = [...r.fingers]; w.palm = [...r.palm]; w.curl = [...r.curl!]; w.w = this.phase === 'none' && !this.on ? 0 : r.w; this.since = this.phase === 'none' && !this.on ? 9 : 0; if (this.phase === 'none') this.mine = this.eyes.first ? 1 : 0; this.phase = p; this.t = t; this.up = false; this.start(); }
  private next(wait: number): void { this.act = this.queue.shift() ?? null; this.a = -wait; this.said = 0; if (this.act) this.start(); }
  private start(): void { if (!this.on) { this.on = true; this.player.use(this.h); } }
  private off(): void { if (this.on) { this.on = false; this.player.use(null); } }
  /** Whatever he was doing with himself ends. */
  private drops(): void { const said = this.said === 1; this.act = null; this.queue = []; this.said = 0; if (said) this.body?.moves.drop(); }
  /** Whose hands these are. */ private get sex(): Sex { return (this.player.figure as unknown as { info?: { gender?: Sex } } | null)?.info?.gender ?? 'm'; }
  private get body(): PlayerAnimator | null { return (this.player.figure as unknown as { animator?: PlayerAnimator } | null)?.animator ?? null; }

  // ---- in every frame --------------------------------------------------------------------------------------------------------------
  update(dt: number): void {
    this.eyes.shows(dt, this.phase === 'puts' && this.t > 0.03); if (!this.on) return; const { h, right: r, left: l, player, ctx } = this, k = player.keys, v = ctx.player.velocity; this.since += dt; if (this.act && (k.moveX || k.moveY || !ctx.player.grounded || Math.hypot(v.x, v.z) > 0.5)) this.drops();
    let care = 0, gaze: Spot3 | null = null; r.w = l.w = 0; const head = h.head!, face = h.face!, shift = h.shift!, heel = h.heel!; head[0] = head[1] = head[2] = face[0] = face[1] = face[2] = shift[0] = shift[1] = heel[0] = heel[1] = 0; h.twist = h.lean = h.side = 0;
    if (this.phase !== 'none') {
      const t0 = this.t, t = (this.t += this.phase === 'holds' ? 0 : dt * this.rate), takes = this.phase !== 'puts', deep = takes ? 0.05 : 0.47; if (t0 < deep && t >= deep) ctx.events.emit('play:sound', { sample: 'cloth', gain: 0.3, rate: takes ? 1.25 : 1.1 }); /* the hand in the pocket */ if (takes) { follow(this.ways[this.sex].takes, t, r); care = ease((t - 0.03) / 0.3); this.up = t >= TAKE.up; this.has = this.has || t >= TAKE.has; if (t >= TAKE.over) this.phase = 'holds'; } else { follow(this.ways[this.sex].puts, t, r); care = 1 - ease((t - 0.06) / 0.4); this.has = this.has && t < PUT.has; if (t >= PUT.over) this.phase = 'none'; }
      this.mine = clamp(this.mine + (this.eyes.first ? dt : -dt) / 0.2, 0, 1); if (this.mine && this.before(this.close)) toward(r, this.close, this.mine * (takes ? ease((t - 0.13) / 0.34) : 1 - ease(t / 0.32)));
      this.turned += ((takes && t > TAKE.has ? 1 : t < 0.12 ? this.turned : 0) - this.turned) * (1 - Math.exp(-(takes ? 13 : 8) * dt * this.rate)); const e = (r.elbow ??= [0, 0, 0]), n = care; e[0] = -0.5 + 0.1 * n; e[1] = -0.2 - 0.6 * n; e[2] = -0.8 + 0.5 * n; const b = ease(this.since / 0.16); if (b < 1) toward(r, this.was, 1 - b);
      const dip = Math.max(0, 1 - Math.abs(t - (takes ? 0.17 : 0.57)) / 0.2); h.twist = -0.07 * dip; h.side = -0.035 * dip; h.lean = 0.05 * care + 0.02 * dip; head[0] = 0.12 * care; if (this.has && (takes || t < 0.16)) { const m = this.phone.object.matrix.elements; this.gaze.x = m[12]; this.gaze.y = m[13]; this.gaze.z = m[14]; gaze = this.gaze; }
    }
    const a = this.act; if (a) {
      const t = (this.a += dt), end = a.rows[a.rows.length - 1][0]; if (t > 0) {
        const g = (c: number): number => glide(a.rows, t, c), own = 1 - care; if (own > 0.4) { gaze = this.aim(g(1) * own, g(2) * own); } h.twist += g(3) * own; h.lean += g(4) * own; h.side += g(5); shift[0] = g(6); head[2] = g(7); head[1] = g(8); face[0] = g(9); face[1] = g(10); face[2] = a.mouth ? glide(a.mouth, t, 1) : 0;
        if (this.phase === 'none') { if (a.right) this.reach(a.right, t, r, 1); else if (a.keys) { follow(a.keys, t, r); r.elbow = a.elbow ?? ELBOW; } } if (a.left && (player.figure?.umbrella ?? 0) < 0.04) this.reach(a.left, t, l, -1);
        const s = a.say; if (s && !this.said && t >= s[1]) { this.said = 1; void player.gesture(s[0]).then(() => { if (this.act === a) this.said = 2; }); } if (s && this.said === 1 && t >= s[2]) { this.said = 2; this.body?.moves.drop(); } const up = a.toes ? glide(a.toes, t, 1) : 0; shift[1] = up; heel[0] = heel[1] = up * 8.5; if (t >= end) this.next(0.1);
      }
    }
    this.fold(r, 0); this.fold(l, 1); h.gaze = gaze ?? undefined; if (!this.act && this.phase === 'none') this.off();
  }
  /** The hand with the telephone right before the lens, wherever that looks: counted from his chest. */
  private before(out: Grasp): boolean { const f = this.player.figure; if (!f?.frame) return false; holding(M.compose(HIGH.at, HIGH.turn, ONE).premultiply(this.ctx.camera.matrixWorld).premultiply(f.frame('chest', N).invert()), READ[this.sex], out); return true; }
  /** The thumb of a hand that closes lies down over its fingers; that of the hand with the telephone lies on the edge of the glass. */
  private readonly thumbs: readonly [Trio, Trio] = [[0, 0, 0], [0, 0, 0]];
  private fold(g: Grasp, side: 0 | 1): void {
    const c = g.curl!, m = ease((c[1] - 0.45) / 0.8), on = side ? 0 : this.turned; if ((m <= 0 && on < 0.002) || !g.w) { g.thumb = undefined; return; } Y.set(...g.fingers).normalize(); Z.set(...g.palm); Z.addScaledVector(Y, -Z.dot(Y)).normalize(); X.crossVectors(Y, Z); if (side) X.negate(); const [a, b, d] = FREE[this.sex], tip = READ[this.sex].tip, t = (g.thumb = this.thumbs[side]); t[0] = g.at[0]; t[1] = g.at[1]; t[2] = g.at[2];
    for (let i = 0; i < 3; i++) { const free = a[i] + (b[i] + d[i] * c[0]) * c[0], v = free + (SHUT[i] - free) * m + (tip[i] - free) * on, e = i ? (i === 1 ? Y : Z) : X; t[0] += e.x * v; t[1] += e.y * v; t[2] += e.z * v; }
  }
  /** A point far away in this direction from his eyes: degrees to the left of straight ahead, and down. */
  private aim(left: number, down: number): Spot3 { const p = this.ctx.player.position, y = this.player.facingYaw - left * D, g = this.gaze; g.x = p.x + Math.sin(y) * 20; g.z = p.z - Math.cos(y) * 20; g.y = p.y + 1.62 - Math.tan(down * D) * 20; return g; }
  /** A hand on its way to a place on his body, there, or on its way back. What is on the head turns with the head. `s`: 1 the right hand, −1 the left one. */
  private reach(q: Reach, t: number, out: Grasp, s: number): void {
    const [a, b, c, d] = q.go, k = ease((t - a) / (b - a)) * (1 - ease((t - c) / (d - c))), n = Math.sin(Math.PI * k), P = this.body?.skeleton; out.w = clamp((t - a) / 0.16, 0, 1) * clamp((d - t) / 0.2, 0, 1); if (!P || out.w <= 0) { out.w = 0; return; }
    const f = X.set(...q.fingers), p = Y.set(...q.palm), o = Z.set(...q.at); if (q.rub && t > q.rub[0] && t < q.rub[1]) { const u = Math.min(1, (t - q.rub[0]) / 0.1, (q.rub[1] - t) / 0.1), w = Math.sin((t - q.rub[0]) * 27) * u; o.addScaledVector(f, 0.011 * w); o.y += 0.012 * u * Math.sin((t - q.rub[0]) * 5); }
    if (q.on === 'head') { Q.fromArray(P.D as unknown as number[], 20); f.applyQuaternion(Q); p.applyQuaternion(Q); o.applyQuaternion(Q); o.x += P.P[15] - P.P[9]; o.y += P.P[16] - P.P[10]; o.z += P.P[17] - P.P[11]; }
    else if (q.on === 'elbow') { const i = this.body!.limbs.arm[s > 0 ? 'left' : 'right'].b * 3; o.x += P.P[i] - P.P[9]; o.y += P.P[i + 1] - P.P[10]; o.z += P.P[i + 2] - P.P[11]; }
    const e = (out.elbow ??= [0, 0, 0]), z = out.curl!; for (let i = 0; i < 3; i++) { const m = i ? 1 : s, at = REST[2 + i] * m, fi = REST[5 + i] * m, pa = REST[8 + i] * m; out.at[i] = at + (o.getComponent(i) - at) * k + q.arc[i] * n; out.fingers[i] = fi + (f.getComponent(i) - fi) * k + (i === 2 ? 0.75 * n : 0); out.palm[i] = pa + (p.getComponent(i) - pa) * k; e[i] = ELBOW[i] * m * (1 - k) * (1 - k) + LOWER[i] * m * 2 * k * (1 - k) + q.elbow[i] * k * k; z[i] = 0.2 + (q.curl[i] - 0.2) * k; }
  }

  /** After his figure and the lens have their places in this frame: the telephone in his hand. */
  private readonly lens = (dt: number): void => {
    const o = this.phone.object, f = this.player.figure; this.eyes.busy = this.phase === 'puts' ? this.t < 0.5 : this.phase !== 'none'; this.eyes.lens(dt); if (!this.has || !f?.hand) { if (o.visible || o.parent) { o.visible = false; o.removeFromParent(); } return; }
    if (o.parent !== this.ctx.scene) this.ctx.scene.add(o); o.visible = true; this.phone.glow(this.phase === 'puts' ? 1 - ease((this.t - 0.16) / 0.12) : ease((this.t - 0.24) / 0.08));
    const u = this.turned, q = this.hold, a = GRIP[this.sex], b = READ[this.sex]; mix(a.at, b.at, u, q.at); mix(a.fingers, b.fingers, u, q.fingers); mix(a.palm, b.palm, u, q.palm); held(f.hand('right', M), q, o.matrix); const t = this.t, in_ = this.phase === 'puts' ? ease((t - 0.46) / 0.12) : this.phase === 'takes' ? 1 - ease((t - 0.15) / 0.12) : 0, e = o.matrix.elements; if (in_ > 0) { const y = this.player.facingYaw; e[13] -= 0.085 * in_; e[12] -= Math.sin(y) * 0.045 * in_; e[14] += Math.cos(y) * 0.045 * in_; }
    o.matrixWorldNeedsUpdate = true;
  };
  /** The telephone on the screen: its middle and its width, pixels; null when it is not to be seen. */
  where(): [number, number, number] | null {
    const o = this.phone.object, c = this.ctx.camera, el = this.ctx.renderer.domElement; if (!o.visible) return null; const d = V.setFromMatrixPosition(o.matrix).distanceTo(W.setFromMatrixPosition(c.matrixWorld)); V.project(c); if (V.z > 1 || Math.abs(V.x) > 1 || Math.abs(V.y) > 1) return null;
    return [((V.x + 1) / 2) * el.clientWidth, ((1 - V.y) / 2) * el.clientHeight, ((HALF.w / Math.max(0.1, d)) * el.clientHeight) / Math.tan((c.fov * D) / 2)];
  }
  dispose(): void { this.drop(); const l = this.player.lenses, i = l.indexOf(this.lens); if (i >= 0) l.splice(i, 1); this.phone.dispose(); }
}
