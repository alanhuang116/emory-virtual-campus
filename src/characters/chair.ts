import { basis, cross, mul, norm, rotate, type Limbs, type Side, type V3 } from './limbs.ts';
import { turn, type Pose } from './pose.ts';
import type { Exact } from './poses.ts';

/**
 * Somebody who drives a wheelchair with their own hands.  The chair is moved by what the hands do: they take hold of the handrims behind the top of the wheels, go with them as
 * far as the arms reach, let go, and come back below the rim for the next push.  Between two pushes the chair only rolls, slower and slower, or faster where it goes downhill.
 * So the rhythm follows from the speed, the slope and the length of the arms, and a hand on a rim never slides, unless it brakes.
 */

/** The chair in its own frame (tools/characters/build_chair.py): origin on the ground midway between the wheels, X left, Z forward. Radius of a wheel and of the middle line of its handrim, how far that is outside of the wheel, lean of the wheels, half the distance of their contact points; pins of the casters (x, z), how far those wheels trail behind the pins. */
export const CHAIR = { wheel: 0.305, rim: 0.262, out: 0.032, camber: (3 * Math.PI) / 180, half: 0.281, pinX: 0.207, pinZ: 0.335, trail: 0.048 } as const;
const HX = CHAIR.half - CHAIR.wheel * Math.sin(CHAIR.camber), HY = CHAIR.wheel * Math.cos(CHAIR.camber), CC = Math.cos(CHAIR.camber), CS = Math.sin(CHAIR.camber);
/** Where somebody sits: height of the cushion under them, metres their hips are in front of the axle, the footrest's surface and where the ankles are above it. */
const SEAT_Y = 0.408, SEAT_Z = 0.02, REST_Y = 0.0925, ANKLE_X = 0.082, ANKLE_Z = 0.452, TIP = -0.105;
const G = 9.81, TAU = Math.PI * 2, SIDES: Side[] = ['left', 'right'], clamp = (x: number, a: number, b: number) => (x < a ? a : x > b ? b : x), mix = (a: number, b: number, k: number) => a + (b - a) * k, soft = (t: number) => t * t * (3 - 2 * t), wrap = (a: number) => a - TAU * Math.round(a / TAU), ease = (t: number) => t * t * t * (t * (6 * t - 15) + 10);
/** What the hands do: lie in the lap, push, come back for the next push, rest on the rims while the chair rolls, brake, turn on the spot. */
export type Doing = 'rest' | 'push' | 'back' | 'roll' | 'brake' | 'spin';

const A = new Float32Array(3), B = new Float32Array(3), C = new Float32Array(3), F = new Float32Array(3), OUT = new Float32Array(3), POLE = new Float32Array(3), Q = new Float32Array(4), X = new Float32Array(3), Y = new Float32Array(3), Z = new Float32Array(3), E = new Float32Array(3);

/** One hand: its angle on the wheel (0: top, forward positive), how fast that changes, how far it is inside the rim's circle and outside of its plane (metres), 0 … 1 in the lap, how firmly it is closed. */
class Hand { th = 0; dth = 0; low = 0; off = 0; lap = 1; hold = 0; /** Where the way back began. */ from = 0; dfrom = 0; lap0 = 1; low0 = 0; off0 = 0; hold0 = 0; to = 0 }

export class Chair implements Exact {
  /** Metres per second forward and radians per second to the left; angles of the wheels and of the casters (left, right). */ v = 0; w = 0; readonly roll = new Float64Array(2); readonly swivel = new Float64Array(2); doing: Doing = 'rest';
  readonly nod = new Float32Array(3); keen = 0.85; readonly hands = [new Hand(), new Hand()] as const; /** Seconds since this began, and how long it takes. */ t = 0; span = 1;
  /** 0 … 1: how much of the back is held for pushing, and the lean of the shoulders with the speed it changes at. */ private work = 0; private lean = -0.09; private dlean = 0; private reachOut = 0; private bow = 0;
  private pushes = 0; private stretch = 4; private v0 = 0; private v1 = 0; private c0 = -0.45; private c1 = 0.95; readonly far: [number, number] = [0.8, 0.95]; private effort = 0; private still = 0; private spun = 0; private spinBy = 0; private spinTo = 0; private seed: number; /** 0 … 1: how free the arms are for something else. */ free = 0; private lapY = 0; private lapZ = 0; private k = 1; private l: Limbs | null = null; private sag = 0;
  /** Which place it has in the table of things; how it stands: rise per metre to the left and ahead, sine of the climb, and whether that has been looked up yet. */ slot = 0; side = 0; up = 0; climb = 0; laid = false; /** Seconds until they take a rest, and for how long they have not been able to go on. */ tired = 60; stuck = 0; /** Where they turned back last. */ endX = 1e9; endZ = 1e9; /** Metres right of the middle of the way on which they pass somebody who stands there; NaN: nobody does. */ past = NaN; /** Will look at the phone in this rest. */ phone = false;
  constructor(seed = 0.5) { this.seed = seed; this.stretch = 3 + Math.floor(seed * 4); }
  /** In the middle of the way already: rolling, with the hands on the rims. */
  start(v: number): void { this.v = v * 0.95; this.work = 1; this.lean = 0.04; this.free = 0; for (const h of this.hands) { h.th = 0.1; h.lap = 0; h.hold = 0.3; } this.doing = 'roll'; for (let i = 0; i < 2; i++) this.roll[i] = this.rnd() * TAU; }
  /** Somebody takes this chair: how far their arms reach forward on the rims, with the back upright and bent. Uses up `p`. */
  fit(l: Limbs, p: Pose, k: number): void {
    this.l = l; this.k = k; const { lean, work, reachOut } = this, h = this.hands[0], { th, low, off, hold } = h, a = l.arm.left.a * 3, P = l.sk.P, keep = p.q.slice(40, 44), other = p.q.slice(80, 84); this.work = this.reachOut = 1; h.low = h.off = 0; h.hold = 1;
    for (let n = 0; n < 2; n++) {
      this.lean = n ? 0.24 : 0.115; p.q.set(keep, 40); p.q.set(other, 80); this.body(p); l.sk.solve(p); let far = 0.4;
      for (h.th = 0.4; h.th < 1.25; h.th += 0.02) { this.onRim(0); l.wrist('left', A, F, OUT, E); let d = 0; for (let j = 0; j < 3; j++) d += (E[j] - P[a + j]) ** 2; if (Math.sqrt(d) > l.armLength * 0.962) break; far = h.th; } this.far[n] = far;
    }
    Object.assign(h, { th, low, off, hold }); Object.assign(this, { lean, work, reachOut });
  }
  private rnd(): number { const x = Math.sin(this.seed * 91.7 + this.pushes * 12.9898 + this.t * 3.1) * 43758.5453; return x - Math.floor(x); }

  // ---- how it moves -----------------------------------------------------------------------------------------------------------------------------
  /** `want`: metres per second, `bend`: radians per second to the left, `slope`: sine of the climb ahead, `spin`: radians to turn on the spot (only while it stands). Afterwards v, w, roll and swivel are those of the new moment. */
  step(dt: number, want: number, bend: number, slope: number, spin = 0): void {
    const [L, R] = this.hands, loss = (0.105 + 0.014 * this.v * this.v) * Math.sign(this.v), pull = G * slope; let a = -loss - pull, turnIn = 1.7; this.t += dt; this.dt = dt; this.hold = 0; const uphill = clamp(slope / 0.06, 0, 1);
    switch (this.doing) {
      case 'rest': if (Math.abs(spin) > 0.3) this.begin(spin); else if (want > 0.12) { this.effort = 1; this.plan(want, slope); this.back(0.55); } else { this.v = this.w = 0; a = 0; for (const h of this.hands) h.lap = Math.min(1, h.lap + dt * 1.6 * (0.3 + this.still)); this.still = Math.min(1, this.still + dt * 0.7); } break;
      case 'push': {
        const p = clamp((Math.max(L.th, R.th) - this.c0) / (this.c1 - this.c0), 0, 1), mean = (this.v1 * this.v1 - this.v0 * this.v0) / (2 * (this.c1 - this.c0) * CHAIR.wheel); a = mean * (0.42 + 0.58 * 1.5708 * Math.sin(Math.PI * clamp(p * 0.94 + 0.05, 0, 1))); turnIn = 3.2; if (this.v + a * dt < 0.12) a = (0.12 - this.v) / dt;
        if (p >= 1) { this.pushes++; const fast = this.v > want + 0.02 && uphill < 0.2; if (want <= 0.05) this.go('brake'); else if (fast && (this.pushes >= this.stretch || slope < -0.018 || this.v > want + 0.14)) { this.pushes = 0; this.stretch = 3 + Math.floor(this.rnd() * 4); this.ease(0.55, 0.10); this.after = 'roll'; } else { this.plan(want, slope); this.back(this.pause(slope)); } } break;
      }
      case 'back': { if (this.t >= this.span) { if (this.after === 'push' && want > 0.05 && this.v > want + 0.09) this.go('roll'); else if (this.after === 'push' && want > 0.05) { this.plan(want, slope); this.go('push'); } else if (want <= 0.05 && this.after !== 'spin') this.go('brake'); else this.go(this.after); } break; }
      case 'roll': if (want <= 0.05) { this.go('brake'); break; } if (this.v < want - 0.17 || (a < -0.32 && this.v < want + 0.05)) { this.plan(want, slope); this.back(0.5); } else if (this.v > want + 0.16) { a = Math.min(a, (want + 0.1 - this.v) * 1.6); this.hold = 1; } break;
      case 'brake': { const stop = want <= 0.05, aim = stop ? 0 : want; a = Math.min(a, clamp((aim - this.v) * 3 - 0.3, -0.85, 0)); turnIn = 2.6; if (stop) { if (this.v + a * dt <= 0.01) { a = -this.v / dt; this.w *= 1 - Math.min(1, dt * 9); this.still = 0; this.go('rest'); } } else if (this.v < want + 0.04) { this.plan(want, slope); if (this.v < want - 0.1) this.back(0.42); else this.go('roll'); } break; }
      case 'spin': { a = 0; this.v = 0; const p = clamp(this.t / this.span, 0, 1), now = ease(p) * this.spinBy, d = now - this.spun; this.spun = now; this.w = d / dt; bend = this.w; if (p >= 1) { this.spinTo -= this.spinBy; this.w = 0; if (Math.abs(this.spinTo) > 0.2) this.begin(this.spinTo); else { this.still = 0; if (want > 0.12) { this.plan(want, slope); this.back(0.42); } else this.go('rest'); } } break; }
    }
    if (this.doing !== 'spin') { this.v = Math.max(0, this.v + a * dt); this.w += clamp(bend - this.w, -turnIn * dt, turnIn * dt) * (this.v > 0.02 ? 1 : 0); if (this.v === 0) this.w *= Math.exp(-14 * dt); }
    // wheels and casters
    const on = this.doing === 'push' || this.doing === 'spin'; for (let i = 0; i < 2; i++) { const u = (i ? this.v + this.w * CHAIR.half : this.v - this.w * CHAIR.half) / CHAIR.wheel; this.roll[i] = (this.roll[i] + u * dt) % TAU; const h = this.hands[i]; if (on) { h.th += u * dt; h.dth = u; } const sg = i ? -1 : 1, cx = this.w * CHAIR.pinZ, cz = this.v - this.w * sg * CHAIR.pinX, s = Math.hypot(cx, cz); if (s > 0.01) this.swivel[i] = wrap(this.swivel[i] - this.w * dt + wrap(Math.atan2(cx, cz) - this.swivel[i]) * (1 - Math.exp((-s * dt) / CHAIR.trail))); }
    this.move(dt, slope);
  }
  private after: Doing = 'push'; private dt = 0; /** 1: while it rolls the hands hold it back. */ private hold = 0;
  /** The new thing begins with this very step. */
  private go(d: Doing): void { this.doing = d; this.t = this.dt; }
  /** What the next push has to do: where the hands take hold, where they let go, and how fast the chair is then. */
  private plan(want: number, slope: number): void {
    const more = clamp(want - this.v, 0, 1), hard = clamp(more * 1.3 + slope * 9, 0, 1); this.effort = hard; this.v0 = this.v; this.c0 = mix(-0.30, -0.44, hard) + (this.rnd() - 0.5) * 0.06; this.c1 = Math.min(mix(this.far[0], this.far[1], hard), mix(0.86, 1.0, hard)) - this.rnd() * 0.05;
    const s = (this.c1 - this.c0) * CHAIR.wheel, most = 1.15 + 0.9 * clamp(slope / 0.08, 0, 1) - 0.11 - G * slope, top = want + (slope > 0.03 ? 0.1 : 0.09), v1 = Math.sqrt(Math.max(0, this.v * this.v + 2 * Math.max(0.12, most * mix(0.62, 1, clamp(this.v / 0.6, 0, 1))) * s)); this.v1 = Math.max(Math.min(top, v1), this.v + 0.03, 0.25);
  }
  /** Seconds until the next push: quicker uphill, where the chair would roll back. */
  private pause(slope: number): number { return clamp(mix(0.60, 0.36, clamp(slope / 0.07, 0, 1)) - 0.10 * this.effort + (this.rnd() - 0.5) * 0.06, 0.34, 0.7); }
  /** The hands go back to where the next push begins, or, with `to`, to that place on the rims. */
  private back(seconds: number): void { this.after = 'push'; this.ready(seconds, this.c0, this.c0); }
  private ease(seconds: number, to: number): void { this.ready(seconds, to, to); }
  private ready(seconds: number, left: number, right: number): void { this.go('back'); this.span = seconds; this.hands.forEach((h, i) => { h.from = h.th; h.dfrom = h.lap > 0.5 ? 0 : h.dth; h.lap0 = h.lap; h.low0 = h.low; h.off0 = h.off; h.hold0 = h.hold; h.to = i ? right : left; }); }
  /** Turn on the spot: one hand pushes, the other one pulls, not more than the arms reach at once. */
  private begin(by: number): void {
    this.spinTo = by; this.spinBy = clamp(by, -1.35, 1.35); this.spun = 0; const half = (Math.abs(this.spinBy) * CHAIR.half) / CHAIR.wheel / 2, mid = 0.22, sg = Math.sign(by), l = mid + sg * half, r = mid - sg * half;   // to the left: the left hand pulls, from the front to the back
    if (Math.abs(this.hands[0].th - l) + Math.abs(this.hands[1].th - r) + this.hands[0].lap * 3 > 0.1) { this.ready(this.hands[0].lap > 0.5 ? 0.55 : 0.42, l, r); this.after = 'spin'; this.next = 0.55 + 0.5 * Math.abs(this.spinBy); } else { this.go('spin'); this.span = 0.55 + 0.5 * Math.abs(this.spinBy); }
  }
  private next = 1;
  /** Hands that are not on a turning wheel, the back, the shoulders. */
  private move(dt: number, slope: number): void {
    const d = this.doing, t = clamp(this.t / this.span, 0, 1), on = d === 'push' || d === 'spin'; if (d === 'spin' && this.span !== this.next && this.t <= dt * 1.5) this.span = this.next;
    for (let i = 0; i < 2; i++) {
      const h = this.hands[i], u = (i ? this.v + this.w * CHAIR.half : this.v - this.w * CHAIR.half) / CHAIR.wheel; if (on) { h.low = 0; h.off = 0; h.lap = 0; h.hold = Math.min(1, h.hold + dt * 9); continue; }
      if (d === 'back') {
        const T = this.span, meet = this.after === 'push' ? u : 0, h00 = (1 + 2 * t) * (1 - t) ** 2, h10 = t * (1 - t) ** 2, h01 = t * t * (3 - 2 * t), h11 = t * t * (t - 1), was = h.th; h.th = h00 * h.from + h10 * h.dfrom * T + h01 * h.to + h11 * meet * T; h.dth = (h.th - was) / dt;
        const far = clamp((h.from - h.to) / 1.2, 0, 1), arc = Math.sin(Math.PI * t) ** 2, q = soft(t), high = clamp(slope / 0.05, 0, 1); h.low = h.low0 * (1 - q) + arc * mix(0.092, 0.012, high) * far * (1 - h.lap0); h.off = h.off0 * (1 - q) + arc * 0.026 * mix(0.45, 1, far); h.lap = h.lap0 * (1 - soft(clamp(t * 1.15, 0, 1))); h.hold = h.hold0 * (1 - soft(clamp(t * 3, 0, 1))) + (this.after === 'push' ? 0.7 * soft(clamp((t - 0.8) * 5, 0, 1)) : 0); continue;
      }
      const aim = d === 'brake' ? 0.20 : 0.10, quick = 1 - Math.exp(-dt * 7); h.dth = 0; if (d !== 'rest') { h.th += (aim - h.th) * quick; h.low *= 1 - quick; h.off += ((d === 'roll' ? 0.003 : 0) - h.off) * quick; h.lap *= 1 - quick; } h.hold += ((d === 'brake' ? 0.85 : 0.25 + 0.35 * this.hold) - h.hold) * quick;
    }
    const busy = d === 'rest' ? 0 : 1; this.work += (busy - this.work) * (1 - Math.exp(-dt * (busy ? 4.5 : 1.8))); this.free += ((d === 'rest' && this.still > 0.3 ? 1 : 0) - this.free) * (1 - Math.exp(-dt * 5));
    // the shoulders go forward with the push and come back with the hands; more so at the start and uphill
    const E1 = this.effort, up = clamp(slope * 4.5, -0.08, 0.32), aim = d === 'push' ? 0.10 + 0.09 * E1 + up + (0.035 + 0.06 * E1) : d === 'back' && this.after === 'push' ? 0.085 + 0.08 * E1 + up - (0.025 + 0.03 * E1) : d === 'brake' ? -0.05 : d === 'spin' ? 0.10 : 0.02 + up * 0.6, f = d === 'push' ? 9 : 7.5; const acc = (aim - this.lean) * f * f - 2 * f * this.dlean; this.dlean += acc * dt; this.lean += this.dlean * dt;
    const fwd = clamp((this.hands[0].th + this.hands[1].th) / 2 / 0.95, -0.6, 1) * (1 - this.hands[0].lap); this.reachOut += (fwd - this.reachOut) * (1 - Math.exp(-dt * 16)); this.bow += (clamp(this.w * 0.12, -0.12, 0.12) - this.bow) * (1 - Math.exp(-dt * 4)); this.nod[0] = clamp(this.w * 0.35, -0.5, 0.5); this.nod[1] = 0.02 + 0.04 * this.work;
  }

  // ---- how the body looks -------------------------------------------------------------------------------------------------------------------------
  /** Hips on the cushion, the back between the resting one of the clip and one that pushes. */
  private trunk(p: Pose): void {
    const w = soft(clamp(this.work, 0, 1)), k = this.k, q = p.q; for (let i = 0; i < 24; i++) T[i] = q[i]; const fem = this.l!.g === 'f', y0 = SEAT_Y / k + (fem ? 0.154 : 0.132), z0 = SEAT_Z / k; p.root[0] = p.root[0] * 0.5; p.root[1] = y0; p.root[2] = z0;
    for (let i = 0; i < 24; i++) q[i] = i % 4 === 3 ? 1 : 0; const L = this.lean, hip = -0.13 + 0.25 * Math.max(0, L), r = (L - hip) / 3, b = this.bow; turn(p, 0, hip, 0, 0); turn(p, 1, r * 0.8, 0, b * 0.3); turn(p, 2, r * 1.1, 0, b * 0.4); turn(p, 3, r * 1.1, 0, b * 0.3); turn(p, 4, -L * 0.35, 0, -b * 0.5); turn(p, 5, -L * 0.35, 0, -b * 0.5);
    for (let o = 0; o < 24; o += 4) { let s = 0; for (let i = 0; i < 4; i++) s += q[o + i] * T[o + i]; const m = s < 0 ? -(1 - w) : 1 - w; let l = 0; for (let i = 0; i < 4; i++) { q[o + i] = q[o + i] * w + T[o + i] * m; l += q[o + i] ** 2; } l = 1 / Math.sqrt(l); for (let i = 0; i < 4; i++) q[o + i] *= l; }
  }
  body(p: Pose): void { this.trunk(p); const s = this.reachOut * soft(clamp(this.work, 0, 1)) * 0.17; turn(p, 10, 0, -s, 0); turn(p, 20, 0, s, 0); }

  /** The place on a rim, `low` metres inside of its circle and `off` outside of its plane → A; the wheel's outward axis → B, the direction in which the rim runs → C. */
  private grasp(i: number, th: number, low: number, off: number): void { const sg = i ? -1 : 1, r = CHAIR.rim - low, c = Math.cos(th), s = Math.sin(th), o = CHAIR.out + off; A[0] = sg * (HX + o * CC - r * c * CS); A[1] = HY + o * CS + r * c * CC; A[2] = r * s; B[0] = sg * CC; B[1] = CS; B[2] = 0; C[0] = sg * s * CS; C[1] = -s * CC; C[2] = c; }
  /** Where the palm of a hand on the wheel is (→ A, in units of the body), where its fingers point (→ F) and to which side it faces (→ OUT): the fingers down along the outside of the wheel, and a little forward. */
  private onRim(i: number): void {
    const h = this.hands[i], k = this.k, sg = i ? -1 : 1, a = mix(0.28, 0.62, h.hold) + (h.th < 0 ? 0.30 : 0.08) * h.th, loose = 1 - h.hold; this.grasp(i, h.th, h.low, h.off);
    F[0] = -B[0] * 0.20; F[1] = -Math.cos(a); F[2] = Math.sin(a); norm(F); OUT[0] = -B[0] * 0.92; OUT[1] = -0.42 + 0.10 * loose; OUT[2] = -0.12; norm(OUT); for (let j = 0; j < 3; j++) A[j] = (A[j] + OUT[j] * 0.015) / k; A[0] += (sg * 0.004 * loose) / k;
  }
  arms(p: Pose, l: Limbs): void {
    const { P, J } = l.sk, k = this.k; if (this.l !== l) { this.l = l; }
    for (const side of SIDES) {   // feet on the footrest
      const f = l.leg[side], sg = side === 'left' ? 1 : -1, c = f.c * 3, t = f.last * 3, s = Math.sin(TIP), q = Math.cos(TIP), by = J[t + 1] + 0.012, ey = J[c + 1] - J[t + 1], o = sg * 0.07; void by; A[0] = (sg * ANKLE_X) / k; A[1] = (REST_Y + 0.0045) / k + J[c + 1] * q - 0.0 * ey * s; A[2] = ANKLE_Z / k; POLE[0] = sg * 0.16; POLE[1] = 0.6; POLE[2] = 1; l.step(p, side, A[0], A[1], A[2], 1, POLE, 1); const so = Math.sin(o), co = Math.cos(o); X[0] = co; X[1] = 0; X[2] = -so; Y[0] = s * so; Y[1] = q; Y[2] = s * co; Z[0] = q * so; Z[1] = -s; Z[2] = q * co; l.orient(p, f.c, basis(X, Y, Z, Q)); l.sk.solve(p, f.c, f.last);
    }
    this.sag = 0; for (let i = 0; i < 2; i++) {
      const side = SIDES[i], sg = i ? -1 : 1, h = this.hands[i]; let w = 1; if (h.lap >= 1) w = 1 - this.free * this.away[i]; if (w <= 0.001) continue;
      this.onRim(i); const lap = soft(h.lap);
      if (lap > 0) {   // in the lap: palms on the thighs
        const g = l.leg[side], hip = g.a * 3, knee = g.b * 3, m = 0.50; E[0] = mix(P[hip], P[knee], m) - sg * 0.004; E[1] = mix(P[hip + 1], P[knee + 1], m) + 0.098; E[2] = mix(P[hip + 2], P[knee + 2], m); const up = Math.sin(Math.PI * lap) * 0.05; for (let j = 0; j < 3; j++) A[j] = mix(A[j], E[j], lap); A[1] += up; F[0] = mix(F[0], -sg * 0.36, lap); F[1] = mix(F[1], -0.10, lap); F[2] = mix(F[2], 1, lap); OUT[0] = mix(OUT[0], -sg * 0.10, lap); OUT[1] = mix(OUT[1], -1, lap); OUT[2] = mix(OUT[2], -0.1, lap);
      }
      {   // an arm is never quite straight: near its full length the hand gives way, by three millimetres where it lets go of the rim
        const g = l.arm[side].a * 3, L = l.armLength; l.wrist(side, A, F, OUT, E); let d = 0; for (let j = 0; j < 3; j++) { E[j] -= P[g + j]; d += E[j] ** 2; } d = Math.sqrt(d);
        if (d > 0.94 * L) { const m = (L * (0.94 + 0.04 * (1 - Math.exp((0.94 - d / L) / 0.04))) - d) / d; for (let j = 0; j < 3; j++) A[j] += E[j] * m; }
      }
      POLE[0] = sg * mix(0.62, 0.8, lap); POLE[1] = mix(-0.30, -0.5, lap); POLE[2] = -1; const gap = l.place(p, side, A, F, OUT, w, POLE, 0.9); this.sag = Math.max(this.sag, gap); const c = mix(0.30 + 0.32 * h.hold, 0.16, lap); l.grip(p, side, mix(0.25 + 0.2 * h.hold, 0.18, lap), c, c * 1.12, w); l.sk.solve(p, l.arm[side].c, l.arm[side].last);
    }
  }
  /** Metres an arm lacked in the last pose. */ get lack(): number { return this.sag; }
  /** 0 … 1 for each hand: something else moves it while it rests (a phone, a gesture). */ readonly away: [number, number] = [0, 0];

  /** The five parts as the shader wants them: a turn (x, y, z, w) and a place each: frame, left and right wheel, left and right caster. `up`: normal of the ground seen from the chair (left and ahead). */
  parts(x: number, y: number, z: number, yaw: number, nx: number, nz: number, out: (part: number, q: Float32Array, x: number, y: number, z: number) => void): void {
    const ny = Math.sqrt(Math.max(0, 1 - nx * nx - nz * nz)), f = 1 / Math.sqrt(2 + 2 * ny); T4[0] = nz * f; T4[1] = 0; T4[2] = -nx * f; T4[3] = (1 + ny) * f; Y4[0] = 0; Y4[1] = Math.sin(yaw / 2); Y4[2] = 0; Y4[3] = Math.cos(yaw / 2); mul(Y4, 0, T4, 0, W4, 0); out(0, W4, x, y, z);
    for (let i = 0; i < 2; i++) { const sg = i ? -1 : 1, h = this.roll[i] / 2, c = (sg * CHAIR.camber) / 2; X4[0] = Math.sin(h); X4[1] = X4[2] = 0; X4[3] = Math.cos(h); T4[0] = T4[1] = 0; T4[2] = Math.sin(c); T4[3] = Math.cos(c); mul(T4, 0, X4, 0, Y4, 0); if (i) { X4[0] = 0; X4[1] = 1; X4[2] = 0; X4[3] = 0; T4.set(Y4); mul(T4, 0, X4, 0, Y4, 0); } mul(W4, 0, Y4, 0, Q4, 0); V3a[0] = sg * HX; V3a[1] = HY; V3a[2] = 0; rotate(W4, 0, V3a, V3a); const [qx, qy, qz, qw] = Q4; out(1 + i, Q4, x + V3a[0] - RISE * 2 * (qx * qy - qz * qw), y + V3a[1] - RISE * (1 - 2 * (qx * qx + qz * qz)), z + V3a[2] - RISE * 2 * (qy * qz + qx * qw)); }
    for (let i = 0; i < 2; i++) { const sg = i ? -1 : 1, h = this.swivel[i] / 2; Y4[0] = 0; Y4[1] = Math.sin(h); Y4[2] = 0; Y4[3] = Math.cos(h); mul(W4, 0, Y4, 0, Q4, 0); V3a[0] = sg * CHAIR.pinX; V3a[1] = 0; V3a[2] = CHAIR.pinZ; rotate(W4, 0, V3a, V3a); out(3 + i, Q4, x + V3a[0], y + V3a[1], z + V3a[2]); }
  }
  /** Where the backpack hangs that belongs to somebody in this chair: behind the back, on the handles; after `parts`. */
  hang(x: number, y: number, z: number, out: (part: number, q: Float32Array, x: number, y: number, z: number) => void): void { X4[0] = Math.sin(HANG / 2); X4[1] = X4[2] = 0; X4[3] = Math.cos(HANG / 2); mul(W4, 0, X4, 0, Q4, 0); V3a[0] = 0; V3a[1] = 0.40; V3a[2] = -0.245; rotate(W4, 0, V3a, V3a); out(5, Q4, x + V3a[0], y + V3a[1], z + V3a[2]); }
}
/** The wheel is written down so much higher than its middle (build_chair.py), because every mesh is packed in one box that ends 5 cm below its origin. */
const RISE = 0.31, HANG = -0.14, T = new Float32Array(24), T4 = new Float32Array(4), Y4 = new Float32Array(4), W4 = new Float32Array(4), X4 = new Float32Array(4), Q4 = new Float32Array(4), V3a = new Float32Array(3); void cross; export type { V3 };
