import type { AssetLoader } from '../../../core/types.ts';
import type { PlayerSystem } from '../../../player/player.ts';
import type { Grasp, Handling, Trio } from '../../contracts.ts';
import { grasp } from '../../hands.ts';
import { rotate } from '../../../characters/limbs.ts';
import type { Gender } from '../../../characters/data.ts';
import { clothOf, GIRTH, HIPS, LAY, PLAIN, RESTS, RIM, type Cloth } from './cloth.ts';

const clamp = (x: number, a: number, b: number): number => (x < a ? a : x > b ? b : x), soft = (x: number): number => { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); }, bump = (x: number): number => (x <= 0 || x >= 1 ? 0 : Math.sin(x * Math.PI));
const set = (t: Trio, x: number, y: number, z: number): void => { t[0] = x; t[1] = y; t[2] = z; }, add = (t: Trio, x: number, y: number, z: number, k: number): void => { t[0] += x * k; t[1] += y * k; t[2] += z * k; };
type Limb = Record<'left' | 'right', { a: number; b: number; c: number }>;
/** What is read of the figure: where its joints are, in metres of somebody of ordinary size, left, up and forward of its feet, and what it wears. A figure without them bends all the same. */
interface Joints { info?: { gender: Gender }; worn?: { id: string }; /** On the screen is the finest mesh there is of it. */ fine?: boolean; animator?: { anim: { bones: readonly string[] }; skeleton: { P: ArrayLike<number>; D: ArrayLike<number>; J: ArrayLike<number> }; limbs: { leg: Limb; arm: Limb; armLength: number } } }
type Live = Handling & { left: Grasp; right: Grasp; lean: number; twist: number; side: number; w: number; head: Trio; shift: Trio; feet: [number, number, number, number]; step: [number, number]; face: Trio };
/** Seconds: down into the crouch and up again; each hand before the belly and back to its swing; onto the knees and off them; the hands to the hips. */
const SINKS = 0.95, RISES = 0.7, LIFTS = 0.5, LOWERS = 0.45, BENDS = 0.85, STRAIGHT = 1, AKIMBO = 0.62;
const SIDES = ['left', 'right'] as const, V: Trio = [0, 0, 0];
/** A thigh: up along it, inwards, and away from the bone. */ const UP: Trio = [0, 0, 0], IN: Trio = [0, 0, 0], OFF: Trio = [0, 0, 0];
/** The hand on it: its ten numbers (cloth.ts), and from them where the fingers point and where the palm looks. */ const AT = new Float32Array(LAY), FINGERS: Trio = [0, 0, 0], PALM: Trio = [0, 0, 0];
const one = (t: Trio): void => { const l = 1 / Math.hypot(t[0], t[1], t[2]); t[0] *= l; t[1] *= l; t[2] *= l; };
/** How the hand of one side lies on the thigh `r` metres above the knee. */
function lies(c: Cloth, side: number, r: number): void {
  const x = clamp((r - RESTS[0]) / (RESTS[1] - RESTS[0]), 0, 2), j = x < 1 ? 0 : 1, o = (side * 3 + j) * LAY; for (let i = 0; i < LAY; i++) AT[i] = c[o + i] + (c[o + LAY + i] - c[o + i]) * (x - j);
  for (let k = 0; k < 3; k++) { FINGERS[k] = UP[k] * AT[1] + IN[k] * AT[2] + OFF[k] * AT[3]; PALM[k] = UP[k] * AT[4] + IN[k] * AT[5] + OFF[k] * AT[6]; }
  one(FINGERS); const slant = FINGERS[0] * PALM[0] + FINGERS[1] * PALM[1] + FINGERS[2] * PALM[2]; for (let k = 0; k < 3; k++) PALM[k] -= FINGERS[k] * slant; one(PALM);
}
/** Something beside the hips, which turn and tilt under him as he stands: upwards, forward and to that side → V. */
function beside(D: ArrayLike<number> | undefined, up: number, on: number, out: number): void { set(V, out, up, on); if (D) rotate(D, 0, V, V); }

/**
 * What his body does in the chase that it does nowhere else. Stealing up: knees and hips give, the back is bent, the hands are held before the belly, the head stays up; every foot is set down where the walk has it, only from lower down.
 * And afterwards, out of breath: he bends down, props both hands on his thighs over the knees, his back rises and falls with every breath, he looks up to where the squirrel sits, straightens, and puts his hands on his hips.
 */
export class Body {
  /** One object that the figure reads in every frame. */
  readonly plan: Live = { left: grasp('chest'), right: grasp('chest'), w: 1, lean: 0, twist: 0, side: 0, head: [0, 0, 0], shift: [0, 0, 0], feet: [0, 0, 0, 0], step: [0, 0], face: [0, 0, 0], gaze: null };
  /** 0 … 1 each: bent down; hands on the knees; hands on the hips. */ low = 0; knees = 0; hips = 0; /** Seconds since he began to breathe hard, and how hard he still does. */ private breath = 0; private spent = 0; private on = false; private u = 0; private v = 0; private x = 0; private smile = 0; private sway = 0;
  /** Before the belly: the palm to the side of the breastbone, under it, before it; how far the fingers point inwards; where the elbow points. */ readonly front = [0.13, -0.2, 0.29, 0.3, 0.28, -0.9, -0.3];
  /** How his hands lie on what he wears: as it is taken now, and as it is known. */ private lays: Cloth = PLAIN.slice(); private cloth: Cloth = PLAIN; private worn = ''; private fine = false; /** Metres from each knee up the thigh to the middle of the palm. */ private readonly high = [0, 0];
  /** The left hand and the right one on their way before the belly, 0 … 1; where they are sent; how long they have waited to go there. Is he to be bent down? And how far the left foot is before the right one, metres. */ private readonly held = [0, 0]; private readonly sent = [0, 0]; private readonly waits = [0, 0]; private bends = false; private stride = 0;
  constructor(private player: PlayerSystem, private assets: AssetLoader) {}

  /** Once a frame. `low`: 0 … 1, how far down he steals up; `rests`: his hands belong on his knees; `stands`: on his hips; `glad`: 0 … 1 of a smile. */
  update(dt: number, low: number, rests: boolean, stands: boolean, glad: number): void {
    if (!this.on && !this.player.handsFree) return; /* in the rain he folds his umbrella first */ this.u = this.u < low ? Math.min(low, this.u + dt / SINKS) : Math.max(low, this.u - dt / RISES); this.v = clamp(this.v + (rests ? dt / BENDS : -dt / STRAIGHT), 0, 1); this.x = clamp(this.x + (stands ? dt / AKIMBO : -dt / 0.45), 0, 1); this.low = soft(this.u); this.knees = soft(this.v); this.hips = soft(this.x); this.smile += (glad - this.smile) * (1 - Math.exp(-3.5 * dt)); this.sway += dt; this.bends = low > 0;
    const any = this.low + this.held[0] + this.held[1] + this.knees + this.hips + this.smile > 0.002, { his } = this; if (any ? !this.on || !his : this.on && his === this.plan) this.player.use(any ? this.plan : null); this.on = any; if (any) this.pose(dt, rests);
  }
  /** What the figure reads now: something else may have taken his hands while these movements were dying away, and must keep them; and one that has come to its end may have let go of them too late, when they were his here already. */
  private get his(): Handling | null { return (this.player as unknown as { plan: Handling | null }).plan; }
  /** He is out of breath. */
  puffs(): void { this.breath = 0; this.spent = 1; }
  /** How far his eyes have come down, metres: for whoever looks out of them. */
  get sunk(): number { return this.low * 0.24 + this.knees * 0.42; }
  /** 0 … 1 … 0 with every breath, for the lens. */
  get heave(): number { return this.spent * Math.sin(this.breath * 2 * Math.PI); }
  /** Lets go of him at once. */
  drop(): void { this.u = this.v = this.x = this.low = this.knees = this.hips = this.smile = this.spent = 0; this.held.fill(0); this.sent.fill(0); this.waits.fill(0); if (this.on) { this.on = false; if (this.his === this.plan) this.player.use(null); } }

  /** 0 … 1: how far hand `i` is up before the belly. It sets out when its arm swings forward anyway, and comes down in the same moment of a stride: fetched from behind him it would go straight through his hip. */
  private lifts(i: number, dt: number, swings: boolean): number { const to = this.bends && this.u > 0.06 ? 1 : 0; if (this.sent[i] === to) this.waits[i] = 0; else if ((this.waits[i] += dt) > 0.8 || swings) { this.sent[i] = to; this.waits[i] = 0; } return soft((this.held[i] = clamp(this.held[i] + (this.sent[i] ? dt / LIFTS : -dt / LOWERS), 0, 1))); }

  private pose(dt: number, rests: boolean): void {
    const p = this.plan, { low: L, knees: K, hips: H } = this, who = this.player.figure as unknown as Joints | null, J = who?.animator, P = J?.skeleton.P, leg = J?.limbs.leg, arm = J?.limbs.arm, long = J?.limbs.armLength ?? 0.557, short = clamp(0.557 - long, 0, 0.1), at = (b: number, c: number, or: number): number => (P && P[b * 3 + 1] ? P[b * 3 + c] : or);
    const id = who?.worn?.id ?? '', fine = !!who?.fine; if (J && id && (id !== this.worn || fine !== this.fine)) { this.worn = id; this.fine = fine; clothOf(this.assets, id, fine, who?.info?.gender ?? 'm', J.anim.bones, J.skeleton.J).then((c) => { if (this.worn === id && this.fine === fine) this.cloth = c; }, () => undefined); }
    { const c = this.lays, to = this.cloth, q = K + H < 0.01 ? 1 : 1 - Math.exp(-5 * dt); for (let i = 0; i < c.length; i++) c[i] += (to[i] - c[i]) * q; }
    this.spent = Math.max(0, this.spent - dt * (rests ? 0.05 : 0.22)); this.breath += dt * (0.52 + 0.26 * this.spent); const air = Math.sin(this.breath * 2 * Math.PI) * this.spent, out = Math.max(0, -Math.cos(this.breath * 2 * Math.PI)) * this.spent;
    // the back: bent forward for stealing up; far down over the knees, where every breath lifts it, and farther if the arms are shorter
    p.lean = 0.46 * L + (0.98 + 0.9 * short - 0.05 * air) * K + 0.03 * air * (1 - K); p.twist = 0; p.side = 0;
    // The head stays up in the crouch. On the knees it hangs for the first breath, then he looks up.
    const hangs = K * soft(1.35 - this.breath * 1.1); set(p.head, -0.34 * L + (0.42 * hangs - 0.5 * (1 - hangs)) * K - 0.04 * air * K, 0, 0);
    set(p.shift, 0, -0.125 * L - (0.085 + 0.25 * short - 0.008 * air) * K, -0.115 * K - 0.02 * L); const a = clamp((this.v - 0.08) / 0.42, 0, 1), b = clamp((this.v - 0.42) / 0.42, 0, 1), f = p.feet; f[0] = 0.055 * soft(a); f[1] = 0.03 * soft(a); f[2] = -0.055 * soft(b); f[3] = -0.03 * soft(b); p.step[0] = 0.045 * bump(a); p.step[1] = 0.045 * bump(b);
    set(p.face, Math.max(this.smile, 0.12 * K), 0.1 * K + 0.25 * this.smile, 0.34 * out * Math.max(K, 0.4) + 0.06 * this.smile);
    // Three places for each hand, every one as strong as he is at it: from one to the next it glides, and is never let go in between. It counts from the chest, so that it goes with him in every step.
    const cx = at(3, 0, 0), cy = at(3, 1, 1.25), cz = at(3, 2, 0), up = soft((this.v - 0.35) / 0.62), off = 1 - up, stout = clamp(((this.lays[GIRTH] + this.lays[GIRTH + 1]) / 2 - 0.175) / 0.06, 0, 1), stride = leg ? at(leg.left.c, 2, 0) - at(leg.right.c, 2, 0) : 0, gains = (stride - this.stride) / Math.max(dt, 1e-3), quiet = Math.abs(gains) < 0.3 && Math.abs(stride) < 0.15; this.stride = stride;
    for (const s of SIDES) {
      const g = p[s], e = s === 'left' ? 1 : -1, l = leg?.[s], el = (g.elbow ??= [0, 0, 0]), c = (g.curl ??= [0, 0, 0]), i = e > 0 ? 0 : 1, rear = e * stride /* the arm swings against its leg */, lift = this.lifts(i, dt, quiet || (e * gains < -0.15 && rear > -0.3 && rear < (this.bends ? 0.6 : 0.12))), belly = 0.9 * lift * (1 - K), thigh = soft((this.v + 0.02) / 0.36) * (1 - H), side = H, all = belly + thigh + side; g.from = 'chest'; g.w = 1 - (1 - belly) * (1 - thigh) * (1 - side); if (thigh <= 0) this.high[i] = 0; if (all < 1e-4) continue;
      set(g.at, 0, 0, 0); set(g.fingers, 0, 0, 0); set(g.palm, 0, 0, 0); set(el, 0, 0, 0); set(c, 0, 0, 0);
      if (belly > 0) { // before the belly, loose, and wider apart the stouter he is; each goes back a little when the leg on its side comes forward. On the way there it goes round the hip
        const k = belly / all, q = this.front, o = clamp(rear * 0.13, -0.05, 0.05), way = (0.25 + 0.1 * stout) * (1 - lift); add(g.at, e * (q[0] + 0.06 * stout + way + 0.008 * Math.sin(this.sway * 1.3 + e)), q[1] + 0.01 * Math.sin(this.sway * 1.7 + e * 2), q[2] + 0.04 * stout - o, k); add(g.fingers, -e * q[3], 0.12, 0.9, k); add(g.palm, -e * 0.62, -0.74, 0.1, k); add(el, e * (q[4] + 0.5 * stout), q[5] + 0.1 * stout, q[6], k); add(c, 0.24, 0.34, 0.46, k);
      }
      if (thigh > 0) { // The palm lies on the thigh over the knee, where the figure itself has it: the fingers down along it, the thumb round its inner side. As near to the knee as the arm gets, and once it is there it stays there, whatever the breath does with the shoulders. On the way there and back it swings round the outside of him, clear of the leg: the straight way from his side is through the hip.
        const k = thigh / all, kx = l ? at(l.b, 0, 0.1 * e) : 0.1 * e, ky = l ? at(l.b, 1, 0.5) : 0.5, kz = l ? at(l.b, 2, 0.12) : 0.12, dx = (l ? at(l.a, 0, 0.09 * e) : 0.09 * e) - kx, dy = (l ? at(l.a, 1, 0.85) : 0.85) - ky, dz = (l ? at(l.a, 2, -0.1) : -0.1) - kz, n = 1 / Math.hypot(dx, dy, dz), m = 1 / Math.sqrt(1 - dz * dz * n * n);
        set(UP, dx * n, dy * n, dz * n); set(OFF, -UP[0] * UP[2] * m, -UP[1] * UP[2] * m, (1 - UP[2] * UP[2]) * m); set(IN, (OFF[1] * UP[2] - OFF[2] * UP[1]) * e, (OFF[2] * UP[0] - OFF[0] * UP[2]) * e, (OFF[0] * UP[1] - OFF[1] * UP[0]) * e);
        const o = arm ? arm[s].a : 0, sx = (arm ? at(o, 0, 0.17 * e) : 0.17 * e) - kx, sy = (arm ? at(o, 1, 1.2) : 1.2) - 0.019 * air * K - ky, sz = (arm ? at(o, 2, 0.15) : 0.15) + 0.019 * air * K - kz, far = 0.965 * long, was = this.high[i]; let r = was || RESTS[1];
        for (let j = 0; j < 3; j++) { lies(this.lays, i, r); const x = OFF[0] * AT[0] - 0.081 * FINGERS[0] - 0.028 * PALM[0] - sx, y = OFF[1] * AT[0] - 0.081 * FINGERS[1] - 0.028 * PALM[1] - sy, z = OFF[2] * AT[0] - 0.081 * FINGERS[2] - 0.028 * PALM[2] - sz, u = x * UP[0] + y * UP[1] + z * UP[2], v = u * u - x * x - y * y - z * z + far * far; r = clamp(v > 0 ? -u - Math.sqrt(v) : -u, RESTS[0], RESTS[2]); }
        r = this.high[i] = was ? was + (r - was) * (1 - Math.exp(-(1.5 + 30 * off) * dt)) : r; lies(this.lays, i, r); r += 0.03 * off; const h = AT[0] + 0.05 * off, w = -(0.11 + 0.07 * stout) * off, tx = UP[0] * r + OFF[0] * h + IN[0] * w, ty = UP[1] * r + OFF[1] * h + IN[1] * w, tz = UP[2] * r + OFF[2] * h + IN[2] * w, wx = tx - 0.081 * FINGERS[0] - 0.028 * PALM[0] - sx, wy = ty - 0.081 * FINGERS[1] - 0.028 * PALM[1] - sy, wz = tz - 0.081 * FINGERS[2] - 0.028 * PALM[2] - sz, d = Math.hypot(wx, wy, wz) / far, soon = 1 - 0.1 * off, short = d > soon ? 1 - (off > 0.001 ? soon + (1 - soon) * (1 - Math.exp((soon - d) / (1 - soon))) : 1) / d : 0; /* while he still stands upright his knees are out of reach: he reaches for them as far as an arm goes, and its elbow is never pulled quite straight, or it would snap back when they come nearer */
        add(g.at, kx + tx - wx * short - cx, ky + ty - wy * short - cy, kz + tz - wz * short - cz, k); add(g.fingers, FINGERS[0], FINGERS[1], FINGERS[2], k); add(g.palm, PALM[0], PALM[1], PALM[2], k); add(el, e * (0.9 - 0.05 * up), 0.12 - 0.07 * up, -0.12 - 0.1 * up + 0.3 * stout, k); add(c, AT[7], AT[8], AT[9], k);
      }
      if (side > 0) { // on the hips, the fingers to the front, the elbow out
        const k = side / all, way = 4 * k * (1 - k), D = J?.skeleton.D, y = this.lays, o = HIPS + (e > 0 ? 0 : LAY); beside(D, RIM[0], RIM[1], e * y[o]); add(g.at, at(0, 0, 0) + V[0] - cx, at(0, 1, 0.95) + V[1] - cy, at(0, 2, 0) + V[2] - cz, k); g.at[0] += e * 0.08 * way; g.at[2] += 0.03 * way; /* and round the hip bone */ beside(D, y[o + 1], y[o + 2], e * y[o + 3]); add(g.fingers, V[0], V[1], V[2], k); beside(D, y[o + 4], y[o + 5], e * y[o + 6]); add(g.palm, V[0], V[1], V[2], k); add(el, e * 0.95, 0.05, -0.42, k); add(c, y[o + 7], y[o + 8], y[o + 9], k);
      }
    }
  }
}
