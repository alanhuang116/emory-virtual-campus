import type { ModelMeta } from './data.ts';
import { clamp, cos, cosOf, sin } from './num.ts';
import { euler, Limb, mul, Rig, type Mat } from './rig.ts';

export interface BirdMeta extends ModelMeta { /** pitch of the resting body, and how much further the neck is raised, degrees */ stand: [number, number]; semi: number; toe: number; /** from its joint to its end */ tail: number; /** width of the resting tail, 1 = open fan */ folded: number; belly: number; /** how far the closed tail is raised to touch the wing tips on it, radians */ lay: number }

/** Channels of a bird. Metres and radians in its own frame: X left, Y up, Z ahead; only the yaw of the world is outside of it. */
export const B = {
  X: 0, Y: 1, Z: 2, P: 3, W: 4, R: 5, /** neck: pitch, yaw, and how far the head is pushed ahead and up */ NP: 6, NW: 7, NZ: 8, NY: 9, /** where the head points, whatever the body does */ HP: 10, HW: 11, HR: 12,
  /** tail: pitch (+ lowers its end) and yaw to the body, width */ TP: 13, TW: 14, TS: 15, /** feet: place, pitch, yaw */ LF: 16, RF: 21, /** 1 = legs out, 0 = drawn into the feathers */ LEGS: 26,
  /** wings: flap, sweep back, leading edge up at the shoulder; bend up and sweep back at elbow and wrist; twist of the hand */ WL: 27, WR: 35, /** length of the wing, less when folded */ SPAN: 43, /** length of the worm */ PROP: 44, PUFF: 45,
} as const;
export const BIRD_CHANNELS = 46;

/** o = Rz(flap) · Ry(sweep) · Rx(−twist), mirrored for the right side (m = −1). */
function turn(o: Mat, flap: number, sweep: number, twist: number, m: number): void {
  const s1 = sin(flap), s2 = sin(sweep), st = twist ? sin(twist) : 0, ca = cosOf(flap, s1), sa = s1 * m, cs = cosOf(sweep, s2), ss = s2 * m, ct = twist ? cosOf(twist, st) : 1, x = ca * ss, y = sa * ss;
  o[0] = ca * cs; o[3] = sa * cs; o[6] = -ss; o[1] = -sa * ct - x * st; o[4] = ca * ct - y * st; o[7] = -cs * st; o[2] = -sa * st + x * ct; o[5] = ca * st + y * ct; o[8] = cs * ct;
}
const E = new Float64Array(9);

export class BirdRig extends Rig {
  private limbs: Limb[]; /** height of the body above the ground when the bird stands at ease */ readonly tall: number; /** length of the stretched leg */ readonly leg: number; /** distance of the feet from the middle line */ readonly track: number; readonly pitch: number; readonly neck: number;
  /** body pitch and height with which the bill touches the ground, found once by trying */ peckP = -0.4; peckY = 0.03;
  constructor(readonly m: BirdMeta) {
    super(m); const j = this.j; this.limbs = [new Limb(j, 4, 5, 6), new Limb(j, 7, 8, 9)]; this.leg = this.limbs[0].a + this.limbs[0].b; this.track = j[12]; this.pitch = (m.stand[0] * Math.PI) / 180; this.neck = (m.stand[1] * Math.PI) / 180; this.tall = this.leg * 0.8 - (j[13] * cos(this.pitch) + j[14] * sin(this.pitch)); this.reachGround();
  }
  /** How low the breast has to go so that the bill meets the ground between the toes. */
  private reachGround(): void {
    const q = new Float32Array(BIRD_CHANNELS); this.rest(q); let best = 9; for (let p = 0.35; p > -1.0; p -= 0.03) for (let h = 0.62; h < 1.0; h += 0.06) { q[B.Y] = this.tall * h; q[B.P] = p; q[B.NP] = p - 0.55; q[B.HP] = Math.max(-1.45, p - 0.95); this.solve(q); const y = this.P[49], z = this.P[50], e = Math.abs(y) + Math.max(0, 0.02 - z) + Math.max(0, this.strain - 0.985) * 3 + Math.abs(p + 0.25) * 0.004 + Math.abs(h - 0.86) * 0.01; if (e < best) { best = e; this.peckP = p; this.peckY = this.tall * h; } }
  }
  /** Body and tail pitch as `keep` left them. */ okP = 0; okT = 0;
  /** A bird on level ground holds its tail clear of it: first the tail is raised against the back, then the body leans forward. Y: height of the body above the ground. */
  keep(P: number, Y: number, T: number): void {
    const j = this.j, L = this.m.tail; for (let i = 0; i < 6; i++) { const a = Math.asin(clamp((Y + j[10] * cos(P) + j[11] * sin(P) - 0.006) / L, -1, 1)); if (P + T <= a) break; T = Math.min(T, Math.max(-0.3, a - P)); const over = P + T - a; if (over < 1e-3) break; P -= over * 0.6; } this.okP = P; this.okT = T;
  }
  /** Standing at ease on the ground. */
  rest(q: Float32Array): Float32Array { q.fill(0); this.keep(this.pitch, this.tall, -this.m.lay); q[B.Y] = this.tall; q[B.P] = this.okP; q[B.NP] = this.pitch + this.neck; q[B.TS] = this.m.folded; q[B.TP] = this.okT; q[B.LEGS] = 1; q[B.SPAN] = 1; for (const [f, s] of [[B.LF, 1], [B.RF, -1]]) { q[f] = this.track * s; q[f + 2] = 0.004; q[f + 4] = 0.12; } return q; }
  /** Tip of the bill after `solve`. */
  bill(o: Float64Array): Float64Array { return this.joint(16, o); }

  solve(q: ArrayLike<number>): void {
    const { R, P, S, j } = this, puff = 1 + q[B.PUFF]; this.strain = 0; P[0] = q[B.X]; P[1] = q[B.Y]; P[2] = q[B.Z]; euler(R, 0, q[B.P], q[B.W], q[B.R]); S[0] = S[1] = puff; S[2] = 1 + q[B.PUFF] * 0.3;
    // neck and head
    const pz = q[B.NZ], py = q[B.NY]; this.hang(1, 0); P[4] += py * 0.4; P[5] += pz * 0.4; euler(R, 9, q[B.NP], q[B.NW], q[B.R] * 0.5); this.hang(2, 1); P[7] += py * 0.6; P[8] += pz * 0.6; euler(R, 18, q[B.HP], q[B.HW], q[B.HR]); S[3] = S[4] = 1 + q[B.PUFF] * 0.8;
    // tail
    this.hang(3, 0); euler(E, 0, q[B.TP], q[B.TW], 0); mul(R, 27, R, 0, E, 0); S[9] = q[B.TS];
    // legs: the visible joint is the heel, it points back
    const show = q[B.LEGS]; for (let s = 0; s < 2; s++) { const t = 4 + s * 3, f = s ? B.RF : B.LF, k = t * 3; this.hang(t, 0); if (show > 0.02) { this.reach(this.limbs[s], t, q[f], q[f + 1], q[f + 2], (s ? -0.12 : 0.12), 0.1, -1, this.leg * 0.26); euler(R, (t + 2) * 9, q[f + 3], q[f + 4] * (s ? -1 : 1), 0); } const v = show > 0.02 ? show : 0.001; for (let c = 0; c < 9; c++) S[k + c] = v; }
    // wings
    const span = q[B.SPAN]; for (let s = 0; s < 2; s++) {
      const a = 10 + s * 3, w = s ? B.WR : B.WL, m = s ? -1 : 1, r0 = a * 3; for (let c = 0; c < 3; c++) P[r0 + c] = P[c] + R[c * 3] * j[r0] * puff + R[c * 3 + 1] * j[r0 + 1] * puff + R[c * 3 + 2] * j[r0 + 2]; S[r0] = span * puff; S[r0 + 1] = puff; S[r0 + 2] = 1; S[r0 + 3] = S[r0 + 6] = span;
      turn(E, q[w], q[w + 1], q[w + 2], m); mul(R, a * 9, R, 0, E, 0); this.arm(a + 1, a, span); turn(E, q[w + 3], q[w + 4], 0, m); mul(R, (a + 1) * 9, R, a * 9, E, 0); this.arm(a + 2, a + 1, span); turn(E, q[w + 5], q[w + 6], q[w + 7], m); mul(R, (a + 2) * 9, R, (a + 1) * 9, E, 0);
    }
    // the worm hangs down from the bill
    this.hang(16, 2); const l = q[B.PROP]; euler(R, 144, 0, q[B.HW], 0); S[48] = S[50] = l > 0.01 ? 1 : 0.001; S[49] = Math.max(l, 0.001);
  }
  private arm(c: number, p: number, span: number): void { const { R, P, j } = this, x = (j[c * 3] - j[p * 3]) * span, y = j[c * 3 + 1] - j[p * 3 + 1], z = j[c * 3 + 2] - j[p * 3 + 2], r = p * 9; for (let k = 0; k < 3; k++) P[c * 3 + k] = P[p * 3 + k] + R[r + k * 3] * x + R[r + k * 3 + 1] * y + R[r + k * 3 + 2] * z; }
}

/**
 * One wingbeat. ph counts beats, 0 = wings at the top. On the way down the wing is long and its leading edge dips, on the way up wrist and elbow
 * fold, which is what tells a bird from a toy. amp: half the stroke (rad), mid: its middle, flex: how far the wing folds on the way up, fold: 0 open … 1 laid back along the body.
 */
export function beat(q: Float32Array, ph: number, amp: number, mid: number, flex: number, fold: number, sweep: number, lean: number): void {
  const a = ph * Math.PI * 2, c = cos(a), s = sin(a), k = Math.min(1, amp * 1.6), dn = Math.max(0, s) * k, up = Math.max(0, -s) * k, o = 1 - fold; q[B.SPAN] = 1 - 0.55 * fold;
  for (let i = 0; i < 2; i++) {
    const w = i ? B.WR : B.WL, l = i ? -lean : lean; q[w] = (mid + amp * c + l) * o - 0.32 * fold; q[w + 1] = (sweep + 0.16 * c * k + 0.22 * flex * up) * o + 1.18 * fold; q[w + 2] = (0.07 - 0.16 * dn + 0.13 * up) * o - 0.95 * fold;
    q[w + 3] = (0.10 * dn - 0.16 * flex * up) * o; q[w + 4] = (-0.10 - 0.55 * flex * up) * o - 0.1 * fold; q[w + 5] = (0.10 + 0.24 * dn - 0.55 * flex * up) * o; q[w + 6] = (0.10 + sweep * 0.8 + 1.05 * flex * up) * o + 0.42 * fold; q[w + 7] = (-0.24 * dn + 0.30 * up) * o;
  }
}
