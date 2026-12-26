import { BONE_COUNT, type AnimSet, type Clip, type Gender } from './data.ts';
import { rotate } from './limbs.ts';
import { blend, mulLeft, Pose, sample, Skeleton } from './pose.ts';

const clamp = (x: number, a: number, b: number) => (x < a ? a : x > b ? b : x);
const smooth = (a: number, b: number, x: number) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };

/** One stride of measured people for each of these speeds (tools/characters/gait.py). Walking and running are two different movements: inside each of them the cycles are mixed by speed, from one to the other he changes over. */
const WALK = ['stroll', 'walk', 'brisk', 'quick'], RUN = ['trot', 'jog', 'run', 'sprint'];
/** Walking becomes running, and running walking again, m/s: far enough apart that nobody hovers between them. */
const UP = 2.35, BACK = 2.1;
/** Where in the stride the swinging foot passes the one he stands on: there he begins, and there he comes to a stand. */
const PASS = 0.26;

interface Cycle { clip: Clip; speed: number; stride: number; /** Where heel and ball of the left and the right foot touch down: x, z each; and where its hip is then: height, z. */ land: Float32Array; hip: Float32Array }

/**
 * Takes one movement over into another without a jump in place or in speed: what differs at that moment fades like a spring that does not swing.
 * Turns are kept as the vector part of a quaternion over its real part, twice.
 */
class Carry {
  private x = new Float32Array(BONE_COUNT * 3 + 3); private v = new Float32Array(BONE_COUNT * 3 + 3); private t = 9;
  private static between(a: Pose, b: Pose, o: Float32Array): void {
    for (let i = 0, j = 0, k = 0; i < BONE_COUNT; i++, j += 4, k += 3) {   // a · b⁻¹
      const x = a.q[j], y = a.q[j + 1], z = a.q[j + 2], w = a.q[j + 3], p = -b.q[j], q = -b.q[j + 1], r = -b.q[j + 2], s = b.q[j + 3], c = w * s - x * p - y * q - z * r, m = 2 / (Math.abs(c) < 0.2 ? (c < 0 ? -0.2 : 0.2) : c); o[k] = (w * p + x * s + y * r - z * q) * m; o[k + 1] = (w * q - x * r + y * s + z * p) * m; o[k + 2] = (w * r + x * q - y * p + z * s) * m;
    }
    for (let k = 0; k < 3; k++) o[BONE_COUNT * 3 + k] = a.root[k] - b.root[k];
  }
  /** What was shown last and h seconds before, and what the new movement would have shown then. */
  begin(a0: Pose, a1: Pose, b0: Pose, b1: Pose, h: number): void { Carry.between(a1, b1, this.x); Carry.between(a0, b0, this.v); for (let i = 0; i < this.x.length; i++) this.v[i] = clamp((this.x[i] - this.v[i]) / h, -12, 12); this.t = 0; }
  end(): void { this.t = 9; }
  apply(p: Pose, dt: number): void {
    if (this.t > 0.5) return; this.t += dt; const K = 17, e = Math.exp(-K * this.t), a = (1 + K * this.t) * e, b = this.t * e, { x, v } = this;
    for (let i = 0, k = 0; i < BONE_COUNT; i++, k += 3) { const X = (x[k] * a + v[k] * b) / 2, Y = (x[k + 1] * a + v[k + 1] * b) / 2, Z = (x[k + 2] * a + v[k + 2] * b) / 2, s = X * X + Y * Y + Z * Z; if (s < 1e-7) continue; const w = 1 / Math.sqrt(1 + s); mulLeft(p.q, i * 4, X * w, Y * w, Z * w, w); }
    for (let k = 0, o = BONE_COUNT * 3; k < 3; k++) p.root[k] += x[o + k] * a + v[o + k] * b;
  }
}

/** Where in a cycle heel and ball of both feet touch down: left x, z, x, z, right x, z, x, z, from under the body (→ land), and where its hip is then: height, z (→ hip). */
export function touchdown(anim: AnimSet, sk: Skeleton, clip: Clip, p: Pose, land: Float32Array, hip: Float32Array): void {
  const v = new Float32Array(3), q = new Float32Array(3), J = sk.J;
  for (let i = 0; i < 2; i++) { sample(anim, clip, i / 2, p); sk.solve(p); const h = anim.bone((i ? 'R ' : 'L ') + 'Thigh') * 3; hip[i * 2] = sk.P[h + 1]; hip[i * 2 + 1] = sk.P[h + 2]; const s = i ? 'R ' : 'L ', f = anim.bone(s + 'Foot'), t = anim.bone(s + 'Toe'); for (const [b, z, o] of [[f, -0.05, 0], [t, 0.03, 2]]) { v[0] = 0; v[1] = -J[b * 3 + 1]; v[2] = z; rotate(sk.D, b * 4, v, q); land[i * 4 + o] = sk.P[b * 3] + q[0]; land[i * 4 + o + 1] = sk.P[b * 3 + 2] + q[2]; } }
}

/** The stride of the visitor's own figure: which cycle, where in it, how far to the next footfall, and how he comes to a stand. */
export class Gait {
  /** 0 … 1: the left heel lands at 0, the right one at 0.5. */ phase = PASS; /** Strides per second; negative while he walks backwards. */ rate = 0; /** How much of the pose is a gait, 0 … 1. */ w = 0; /** Metres per stride, and the share of it a foot stays on the ground. */ stride = 1; down = 0.6;
  /** Phase still to go until the feet are side by side, while he comes to a stand; −1 otherwise. */ rest = -1; /** He is on his way (or still ends his last step). */ on = false; running = false;
  /** Where heel and ball touch down, left x, z, x, z, right x, z, x, z, from under the body. */ readonly land = new Float32Array(8); /** Height and z of the hip joint when its foot touches down, left, right. */ readonly hip = new Float32Array(4); /** Heels of somebody who stands: left x, z, right x, z. */ readonly stand = new Float32Array(4);
  private pull = 1; private planted = 1; private walks: Cycle[]; private runs: Cycle[]; private carry = new Carry(); private k = 0; private m = 0; private tmp = new Pose(); private last = new Pose(); private before = new Pose(); private c0 = new Pose(); private c1 = new Pose(); private h = 0; private seen = 0; private fresh = false; /** The share of his speed that the hill or the stairs leave him; while he stops, that of the moment before. */ private ease = 1;

  /** `long`: in a long dress or coat nobody lifts his knees as high as a sprinter: shorter steps, and more of them. */
  constructor(private anim: AnimSet, g: Gender, long = false) {
    const sk = new Skeleton(anim, g), p = new Pose(), v = new Float32Array(3), q = new Float32Array(3), J = sk.J;
    const cycle = (n: string): Cycle => {
      const clip = anim.clip(g, n), land = new Float32Array(8), hip = new Float32Array(4); touchdown(anim, sk, clip, p, land, hip);
      return { clip, speed: clip.speed, stride: clip.speed * clip.duration, land, hip };
    };
    this.walks = WALK.map(cycle); this.runs = RUN.map(cycle); if (long) { const [trot, jog, run, sprint] = this.runs; this.runs = [trot, jog, { ...run, speed: sprint.speed }]; } sample(anim, anim.clip(g, 'idle'), 0, p); sk.solve(p); for (let i = 0; i < 2; i++) { const b = anim.bone(i ? 'R Foot' : 'L Foot'); v[0] = 0; v[1] = -J[b * 3 + 1]; v[2] = -0.05; rotate(sk.D, b * 4, v, q); this.stand[i * 2] = sk.P[b * 3] + q[0]; this.stand[i * 2 + 1] = sk.P[b * 3 + 2] + q[2]; }
  }

  /** Somebody goes on with a stride that has been shown by other means until now: where in it they are, and whether they run. */
  join(phase: number, running: boolean, on: boolean): void { this.phase = phase - Math.floor(phase); this.running = running; this.on = on; this.w = on ? 1 : 0; this.rate = 0; this.rest = this.due = -1; this.ease = 1; this.fresh = false; this.seen = 0; this.carry.end(); }

  /** The two cycles nearest to a speed, and the stride they give. */
  private pick(v: number): void {
    const f = this.running ? this.runs : this.walks, n = f.length - 1; let k = 0; while (k < n - 1 && v > f[k + 1].speed) k++; const a = f[k], b = f[k + 1], m = clamp((v - a.speed) / (b.speed - a.speed), 0, 1), end = v < a.speed ? a.speed : v > b.speed ? b.speed : v;
    this.k = k; this.m = m; this.stride = (a.stride + (b.stride - a.stride) * m) * (v < end ? Math.pow(Math.max(v, 0.03) / end, this.running ? 0.7 : 0.55) : Math.pow(v / end, 0.4)); this.down = (a.clip.down ?? 0.6) * (1 - m) + (b.clip.down ?? 0.6) * m; for (let i = 0; i < 8; i++) this.land[i] = a.land[i] + (b.land[i] - a.land[i]) * m; for (let i = 0; i < 4; i++) this.hip[i] = a.hip[i] + (b.hip[i] - a.hip[i]) * m;
  }
  private show(phase: number, out: Pose): Pose { const f = this.running ? this.runs : this.walks, a = f[this.k], b = f[this.k + 1], m = this.m; phase -= Math.floor(phase); if (m > 0.985) return sample(this.anim, b.clip, phase, out); sample(this.anim, a.clip, phase, out); return m < 0.015 ? out : blend(out, sample(this.anim, b.clip, phase, this.tmp), m); }

  /**
   * Goes on by dt. `speed` m/s over the ground, `wish` what he is asked for (0: he comes to a stand), `stop` metres until he stands, `short` how much shorter his steps are than on the flat,
   * `left` the foot he should begin with, `turn` radians per second he turns while he hardly gets on. On steps `span` is the length of his stride, metres (0: his own), and `ease` the share of the speed he would have on the flat: somebody who runs up a flight runs, however slowly. Returns which feet have come down: 1 the left one, 2 the right one.
   */
  advance(dt: number, speed: number, wish: number, stop: number, short: number, back: boolean, left: boolean, turn = 0, span = 0, ease = 1): number {
    const v = speed, go = v > 0.12 && wish > 0.05; if (dt <= 0) return 0;
    if (go && !this.on) { this.on = true; this.running = false; this.fresh = false; if (this.w < 0.25) this.phase = left ? PASS + 0.5 : PASS; }
    if (!this.on) { if (this.w === 0) this.seen = 0; this.w = Math.max(0, this.w - dt / 0.16); this.rate = 0; this.rest = -1; return 0; }
    if (wish > 0.05) this.ease = ease; const full = wish > 0.05 ? Math.min(v / ease, Math.max(v, wish / ease)) /* somebody who walks and has not slowed down yet does not run */ : v / this.ease, run = full > (this.running ? BACK : UP); if (run !== this.running) { this.running = run; this.fresh = true; } this.pick(v); const S = span > 0 ? span : this.stride * short; let d: number;
    if (wish > 0.05) { this.rest = -1; d = v > 0.05 ? Math.min((span > 0 && !run ? 1.7 : 2) * dt, (v * dt) / S + (turn * dt * (1 - smooth(0.7, 1.6, v))) / 2.8) : 0; if (v < 0.05) this.on = false; }
    else {   // he stops: as many steps as the time allows, the last one ends beside the other foot
      if (this.rest < 0) { const T = (2 * stop) / Math.max(v, 0.4) + 0.16, r = clamp(v / S, 1, 1.75); let n = (((PASS - this.phase) % 0.5) + 0.5) % 0.5; while (n < 0.15 || Math.abs(n + 0.5 - T * r) < Math.abs(n - T * r)) n += 0.5; this.rest = n; this.pull = Math.min(n / T, 1.9); this.planted = span > 0 ? Math.min(0.53, this.down) : this.down; /* on steps the last foot needs the time to come after */ }
      this.down = Math.min(this.down, this.planted); d = Math.min(this.rest, this.pull * dt); this.rest -= d; if (this.rest <= 1e-4) { this.on = false; this.rest = -1; }
    }
    if (!Number.isFinite(d)) d = 0; if (!Number.isFinite(this.phase)) this.phase = PASS; if (back) d = -d; const from = this.phase; let to = from + d; const o = this.down, landed = back ? (Math.floor(from - o) > Math.floor(to - o) ? 1 : 0) | (Math.floor(from + 0.5 - o) > Math.floor(to + 0.5 - o) ? 2 : 0) : (Math.floor(to) > Math.floor(from) ? 1 : 0) | (Math.floor(to + 0.5) > Math.floor(from + 0.5) ? 2 : 0); to -= Math.floor(to); this.phase = to; this.rate = d / dt;
    const want = this.on ? (this.rest >= 0 ? smooth(0, 0.2, this.rest) : clamp(v < 0.8 ? Math.pow(v / 0.8, 0.55) : 1, 0, 1)) : 0; this.w += clamp(want - this.w, -dt / 0.12, dt / 0.24); return landed;
  }
  /** The movement at this moment. */
  pose(out: Pose, dt: number): Pose {
    const d = this.rate * dt; this.show(this.phase, out);
    if (this.fresh && this.seen > 1) this.carry.begin(this.before, this.last, this.show(this.phase - d * (1 + this.h / dt), this.c0), this.show(this.phase - d, this.c1), this.h); this.fresh = false; this.carry.apply(out, dt);
    if (dt > 0) { this.before.copy(this.last); this.last.copy(out); this.h = dt; this.seen++; } return out;
  }
  // ---- off the ground ----
  /** The footfall his jump ends with, as a phase counted on from the present stride; −1 on the ground. */ private due = -1;
  /** He leaves the ground in the middle of a stride. It goes on as that of a runner: the foot that is down pushes off, and he comes down on the other one. */
  leap(): void { if (!this.on) this.phase = PASS; this.due = Math.ceil((this.phase + 0.1) * 2) / 2; if (!this.running) { this.running = true; this.fresh = true; } this.on = true; this.rest = -1; }
  /** `left`: seconds until he stands again. Quickly through what is left of the push, then the legs stay apart, and in the last quarter of a second the front one goes down for the ground, as fast as it does at a run. */
  fly(dt: number, speed: number, left: number): void {
    if (this.due < 0 || dt <= 0) return; this.pick(clamp(speed, 3.4, 5.4)); const D = 0.16, r = 1.35, to = this.due - D * (1 - Math.exp((-r * left) / D)) - 0.2 * Math.min(left, 0.6), d = to - this.phase, s = d > 0 ? Math.min(d * (1 - Math.exp(-16 * dt)), 2.6 * dt) : Math.max(d * (1 - Math.exp(-8 * dt)), -0.5 * dt); this.phase += s; this.rate = s / dt; this.w = Math.min(1, this.w + dt / 0.12);
  }
  /** He is down again, on that foot. A walker sets it further ahead than somebody who comes out of the air (`run`: 1 off one foot, 0 off both): so his stride begins where the foot is. */
  touch(speed: number, run: number): void {
    if (this.due < 0) return; const o = this.front * 4 + 1, z = this.land[o] * run + 0.04 * (1 - run); this.phase = this.due - Math.floor(this.due); this.due = -1; this.fresh = true; this.running = speed > BACK; this.pick(speed); this.phase += clamp((this.land[o] - z) / Math.max(0.6, this.stride), 0, 0.5 * this.down); this.phase -= Math.floor(this.phase);
  }
  /** Which side leads through the air: 0 left, 1 right. */ get front(): number { return this.due < 0 ? 0 : Math.round(this.due * 2) & 1; }
  /** Phase since the foot (0 left, 1 right) last came down. */
  since(i: number): number { const q = this.phase + i * 0.5; return q - Math.floor(q); }
}
