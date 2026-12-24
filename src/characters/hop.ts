import { type Limbs, type Side, type V3 } from './limbs.ts';
import { turn, type Pose } from './pose.ts';

const clamp = (x: number, a: number, b: number) => (x < a ? a : x > b ? b : x);
const smooth = (a: number, b: number, x: number) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const SIDES: readonly Side[] = ['left', 'right'];

/** What the figure has to know about a jump or a fall. */
export interface Leap {
  /** Seconds until he leaves the ground, 0 when he does not mean to, and how long that takes in all. */ load: number; loads: number;
  /** In the air: seconds until he stands again; upward speed; how far something on his way reaches higher than his stretched feet, metres. */ left: number; vy: number; under: number;
}
/** Bone numbers. */
export interface Trunk { spine: readonly number[]; neck: number; head: number; toes: readonly [number, number] }

/** Where things stand in the list of springs, metres and radians. The pelvis over where it is when he stands; the trunk forward; how far a runner's stride opens beyond its measure. For each arm: forward, out, bend of the elbow, forearm out. For each leg: thigh forward, out, bend of the knee, shank out, toes down, toes out. */
const UP = 0, TRUNK = 1, OPEN = 2, ARM = 3, LEG = 11, N = 23;
/** Going down before a jump out of a stand, and how high the heels take him at its end, metres; the speed he leaves with, m/s (JUMP in src/player/motor.ts); the share of the time that goes down. */
const DIP = 0.1, TOES = 0.062, SPEED = 3.45, DOWN = 0.5;

/**
 * Leaving the ground and coming back to it, made from what bodies do: down into the knees with the arms back, up with the arms, over the toes; in the air the legs come up a little and the arms go out;
 * before he lands the legs reach for the ground, and there hips and knees take the fall up, the more the higher it was. Everything runs on springs that do not swing, so it goes over into any other movement at any
 * moment without a jump in place or in speed. At a run the stride goes on through the air instead (`Gait.fly`), and only a little of all this is added to it.
 */
export class Hop {
  stage: 'rest' | 'load' | 'air' | 'land' = 'rest';
  /** 0: out of a stand, off both feet; 1: at a run, off one of them. */ run = 0;
  private x = new Float32Array(N); private v = new Float32Array(N); private was = new Float32Array(N); private now = new Float32Array(N); private t = 0; private arms = 0; private legs = 0; private deep = 8; private vy = 0; private push = { x: 0, v: 0, on: false }; private jumped = false;
  /** Radians the heels have come up while he pushes off. */ private heel = 0; /** Metres the feet are held higher than they would hang. */ private lift = 0; private liftV = 0;

  /** He sits down or gets on something. */
  stop(): void { this.stage = 'rest'; this.arms = this.legs = this.lift = this.liftV = 0; this.x.fill(0); this.v.fill(0); }

  /** Goes on by dt. `l` still holds the figure as it was shown last. Tells when he has left the ground and when he is back on it. */
  advance(dt: number, air: boolean, s: Leap, speed: number, l: Limbs): 'leap' | 'land' | null {
    if (dt <= 0) return null; const { x, v } = this; let news: 'leap' | 'land' | null = null;
    if (this.stage === 'rest' && !air && s.load <= 0) return null; this.t += dt;
    if (!air && s.load > 0 && this.stage !== 'load') { this.begin(speed, l); this.stage = 'load'; this.t = 0; this.push.on = false; }
    else if (air && this.stage !== 'air') {
      this.jumped = s.vy > 1; if (this.stage !== 'load') this.begin(speed, l); this.read(l, this.now); // the legs go on from where they are
      for (let i = LEG; i < N; i++) { v[i] = this.stage === 'load' ? clamp((this.now[i] - this.was[i]) / dt, -11, 11) : 0; x[i] = this.now[i]; } v[UP] = 0; this.stage = 'air'; this.t = 0; this.legs = 1 - this.run; news = 'leap';
    } else if (!air && this.stage === 'air') { // hips and knees take up what is left of the fall
      const hit = Math.max(0, -this.vy) * (1 - 0.62 * this.run); this.deep = Math.max(8.2, hit / 1.05); v[UP] = -hit; this.stage = 'land'; this.t = 0; news = 'land';
    } else if (this.stage === 'load' && s.load <= 0) { this.stage = 'land'; this.t = 0; this.deep = 10; }
    if (air) this.vy = s.vy; const t = this.t, still = 1 - this.run;
    if (this.stage === 'load') this.load(dt, s, still, l); else if (this.stage === 'air') this.fly(dt, s, t); else this.land(dt, t, speed);
    // --- what his feet have to clear ---
    { const to = air && s.under > 0 ? Math.min(0.36, s.under + 0.03) : 0, om = to > this.lift ? 24 : 13, k = Math.exp(-om * dt), a = this.lift - to, b = (this.liftV + om * a) * dt; this.liftV = (this.liftV - om * b) * k; this.lift = to + (a + b) * k; }
    if (this.stage === 'land' && this.arms <= 0 && this.legs <= 0 && Math.abs(x[UP]) < 0.002 && Math.abs(v[UP]) < 0.02 && Math.abs(x[TRUNK]) < 0.004 && this.lift < 0.003) this.stop();
    return news;
  }

  private begin(speed: number, l: Limbs): void { this.run = smooth(0.9, 2.4, speed); if (this.arms <= 0) { this.read(l, this.now); for (let i = ARM; i < N; i++) { this.x[i] = this.now[i]; this.v[i] = 0; } } }
  private to(i: number, to: number, om: number, dt: number): void { const { x, v } = this, a = x[i] - to, k = Math.exp(-om * dt), b = (v[i] + om * a) * dt; v[i] = (v[i] - om * b) * k; x[i] = to + (a + b) * k; }
  private arm(i: number, swing: number, out: number, bend: number, fore: number, om: number, dt: number): void { const k = ARM + i * 4; this.to(k, swing, om, dt); this.to(k + 1, out, om, dt); this.to(k + 2, bend, om, dt); this.to(k + 3, fore, om, dt); }
  private leg(i: number, thigh: number, knee: number, toes: number, om: number, dt: number): void { const k = LEG + i * 6; this.to(k, thigh, om, dt); this.to(k + 1, 0.05, om, dt); this.to(k + 2, knee, om, dt); this.to(k + 3, 0.02, om, dt); this.to(k + 4, toes, om, dt); this.to(k + 5, 0.13, om, dt); }

  /** Down into the knees, the arms go back; then up with the arms, over the toes. The hips arrive with the speed he leaves the ground with. */
  private load(dt: number, s: Leap, still: number, l: Limbs): void {
    const { x, v, push } = this, T = Math.max(s.loads, 1e-3), q = clamp(1 - s.load / T, 0, 1), up = q >= DOWN; this.was.set(this.now); this.read(l, this.now);
    this.heel = 0; if (!up) this.to(UP, -DIP * still, 5.4 / (T * DOWN), dt); else {
      if (!push.on) { push.on = true; push.x = x[UP]; push.v = v[UP]; } const u = (q - DOWN) / (1 - DOWN), h = T * (1 - DOWN), a = u * u, b = a * u, V = SPEED * still, to = TOES * still;
      this.heel = 0.62 * still * smooth(0.2, 1, u); x[UP] = push.x * (2 * b - 3 * a + 1) + h * push.v * (b - 2 * a + u) + to * (3 * a - 2 * b) + h * V * (b - a); v[UP] = V * u;
    }
    this.to(TRUNK, (up ? 0.04 : 0.36) * still, 26, dt); for (let i = 0; i < 2; i++) if (up) this.arm(i, 0.7, 0.3, 1.5, 0.1, 22, dt); else this.arm(i, -0.7, 0.22, 0.5, 0.1, 26, dt); this.arms = Math.min(still, this.arms + dt / 0.05);
  }

  /** `mid`: 1 as long as there is time, 0 when the legs have to reach for the ground. */
  private fly(dt: number, s: Leap, t: number): void {
    const still = 1 - this.run, mid = smooth(0.11, 0.33, s.left), far = smooth(0.8, 1.25, t + s.left) * smooth(0.1, 0.3, s.left), off = this.jumped && t < 0.13, mix = (a: number, b: number): number => a + (b - a) * far;
    this.to(UP, 0, 13, dt); this.to(TRUNK, (off ? 0.02 : 0.15 - 0.07 * mid) * still + 0.12 * far, 11, dt); this.to(OPEN, this.run * smooth(0.03, 0.14, t) * smooth(0.1, 0.3, s.left), 17, dt);
    for (let i = 0; i < 2; i++) {
      const k = i ? 0.9 : 1; if (off) { this.arm(i, 0.78 * k, 0.42, 1.55, 0.14, 15, dt); this.leg(i, 0.12, 0.4, 0.55, 15, dt); continue; }
      this.arm(i, mix((this.jumped ? 0.12 + 0.16 * mid : 0.3) * k, 0.35), mix(0.4 + 0.16 * mid * k, 1.05 * k), mix(0.78 + 0.3 * mid * k, 0.5), mix(0.22 + 0.14 * mid, 0.95), 11, dt);
      this.leg(i, 0.15 + (i ? 0.24 : 0.42) * mid, 0.26 + (i ? 0.72 : 0.95) * mid, 0.1 + 0.25 * mid, mid < 0.6 ? 21 : 14, dt);
    }
    this.arms = Math.min(still, this.arms + dt / 0.05); this.legs = still;
  }

  private land(dt: number, t: number, speed: number): void {
    const { x } = this; this.to(UP, 0, this.deep, dt); const down = Math.max(0, -x[UP]), first = t < 0.14; this.to(TRUNK, Math.min(0.66, 2.3 * down), 16, dt); this.to(OPEN, 0, 17, dt);
    for (let i = 0; i < 2; i++) { this.arm(i, first ? -0.12 : 0.02 + 1.1 * down, first ? 0.34 : 0.13 + 0.9 * down, first ? 0.6 : 0.32 + 0.8 * down, 0.08, first ? 11 : 8, dt); this.leg(i, 0.02, 0.06, 0, 16, dt); }
    if (t > (speed > 0.6 ? 0.06 : 0.3)) this.arms = Math.max(0, this.arms - dt / 0.38); this.legs = Math.max(0, this.legs - dt / 0.17);
  }

  /** The angles of arms and legs as the solved figure has them. */
  private read(l: Limbs, o: Float32Array): void {
    const { P, D } = l.sk; for (let i = 0; i < 2; i++) {
      const s = i ? -1 : 1; for (const [m, k] of [[l.arm[SIDES[i]], ARM + i * 4], [l.leg[SIDES[i]], LEG + i * 6]] as const) {
        const a = m.a * 3, b = m.b * 3, c = m.c * 3; let q = P[b] - P[a], r = P[b + 1] - P[a + 1], w = P[b + 2] - P[a + 2]; const f = Math.atan2(w, -r); o[k] = f; o[k + 1] = Math.asin(clamp((s * q) / Math.hypot(q, r, w), -1, 1)); q = P[c] - P[b]; r = P[c + 1] - P[b + 1]; w = P[c + 2] - P[b + 2];
        const g = Math.atan2(w, -r); o[k + 2] = k < LEG ? turnOf(g - f) : turnOf(f - g); o[k + 3] = Math.asin(clamp((s * q) / Math.hypot(q, r, w), -1, 1));
      }
      const d = l.leg[SIDES[i]].c * 4, x = D[d], y = D[d + 1], z = D[d + 2], w = D[d + 3], fx = 2 * (x * z + y * w), fy = 2 * (y * z - x * w), fz = 1 - 2 * (x * x + y * y); o[LEG + i * 6 + 4] = Math.asin(clamp(-fy, -1, 1)); o[LEG + i * 6 + 5] = Math.atan2(s * fx, fz);
    }
  }

  /** Writes it into a pose. `front`: the leg that leads through the air, 0 left, 1 right. Afterwards the skeleton has to be solved again. */
  pose(p: Pose, l: Limbs, b: Trunk, front: number): void {
    if (this.stage === 'rest') return; const { x } = this, { sk } = l, up = x[UP], tr = x[TRUNK], open = x[OPEN];
    p.root[1] += up; p.root[2] -= 0.55 * Math.max(0, -up); // the seat goes back as he bends
    if (this.heel > 0.002 && this.stage === 'load') { const { heel } = this; for (let i = 0; i < 2; i++) { turn(p, l.leg[SIDES[i]].c, heel, 0); turn(p, b.toes[i], -heel, 0); } }
    if (Math.abs(tr) > 0.001) { turn(p, 0, tr * 0.45, 0); for (const s of SIDES) turn(p, l.leg[s].a, -tr * 0.45, 0); for (const s of b.spine) turn(p, s, (tr * 0.55) / b.spine.length, 0); turn(p, b.neck, -tr * 0.35, 0); turn(p, b.head, -tr * 0.3, 0); }
    if (open > 0.002) { // at a run: the front knee higher, the trunk more upright, the arms wider
      const lead = l.leg[SIDES[front]], other = l.leg[SIDES[1 - front]]; turn(p, lead.a, -0.32 * open, 0); turn(p, lead.b, 0.24 * open, 0); turn(p, other.a, 0.08 * open, 0); for (const s of b.spine) turn(p, s, -0.03 * open, 0); turn(p, l.arm.left.a, 0, 0, 0.3 * open); turn(p, l.arm.right.a, 0, 0, -0.3 * open);
    }
    sk.solve(p); const { P, J } = sk;
    if (this.legs > 0.002) for (let i = 0; i < 2; i++) {
      const m = l.leg[SIDES[i]], k = LEG + i * 6, s = i ? -1 : 1, a = m.a * 3, w = this.legs; way(x[k], x[k + 1], s, U); way(x[k] - x[k + 2], x[k + 3], s, W); const u = span(J, m.a, m.b), n = span(J, m.b, m.c); knee(U, 0.25);
      l.step(p, SIDES[i], P[a] + u * U[0] + n * W[0], P[a + 1] + u * U[1] + n * W[1], P[a + 2] + u * U[2] + n * W[2], w, POLE, w);
      const hp = x[k + 4] / 2, hy = (s * x[k + 5]) / 2; Q[0] = Math.cos(hy) * Math.sin(hp); Q[1] = Math.sin(hy) * Math.cos(hp); Q[2] = -Math.sin(hy) * Math.sin(hp); Q[3] = Math.cos(hy) * Math.cos(hp); l.orient(p, m.c, Q, w); sk.solve(p, m.c, m.last);
    }
    if (this.arms > 0.002) for (let i = 0; i < 2; i++) {
      const m = l.arm[SIDES[i]], k = ARM + i * 4, s = i ? -1 : 1, a = m.a * 3, w = this.arms; way(x[k], x[k + 1], s, U); way(x[k] + x[k + 2], x[k + 3], s, W); const u = span(J, m.a, m.b), n = span(J, m.b, m.c); knee(U, -0.25);
      l.reach(p, SIDES[i], P[a] + u * U[0] + n * W[0], P[a + 1] + u * U[1] + n * W[1], P[a + 2] + u * U[2] + n * W[2], w, POLE, w);
    }
    if (this.lift > 0.004) for (let i = 0; i < 2; i++) { // over what is in his way: the feet no lower than that
      const m = l.leg[SIDES[i]], a = m.c * 3, low = P[a + 1] - J[a + 1] - Math.max(0, -this.toe(sk.D, m.c)) * 0.16, e = this.lift - low, up = 0.03 * Math.log(1 + Math.exp(e / 0.03)); if (up > 0.002) l.step(p, SIDES[i], P[a], P[a + 1] + up, P[a + 2] + 0.35 * up, 1, FRONT, 0.6);
    }
  }
  /** How far the toes of a foot point up, as the sine of the angle. */
  private toe(D: Float32Array, b: number): number { const o = b * 4; return 2 * (D[o + 1] * D[o + 2] - D[o] * D[o + 3]); }
}
const U = new Float32Array(3), W = new Float32Array(3), Q = new Float32Array(4), POLE = new Float32Array(3), FRONT: V3 = [0, 0.35, 1];
/** Where the knee (k > 0) or the elbow (k < 0) of a limb points whose upper half goes this way: along it, and, because that says nothing about a straight one, to the front or the back. */
function knee(u: Float32Array, k: number): void { POLE[0] = u[0]; POLE[1] = u[1] + k * u[2]; POLE[2] = u[2] - k * u[1]; }
const turnOf = (a: number): number => Math.atan2(Math.sin(a), Math.cos(a));
const span = (J: Float32Array, a: number, b: number): number => Math.hypot(J[a * 3] - J[b * 3], J[a * 3 + 1] - J[b * 3 + 1], J[a * 3 + 2] - J[b * 3 + 2]);
/** The direction of a limb that hangs down when both are 0: forward, and out to its side (s: 1 left, −1 right). */
function way(forward: number, out: number, s: number, o: Float32Array): void { const c = Math.cos(out); o[0] = s * Math.sin(out); o[1] = -c * Math.cos(forward); o[2] = c * Math.sin(forward); }
