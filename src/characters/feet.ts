import { mul, rotate, type Limbs, type Side } from './limbs.ts';
import type { Pose } from './pose.ts';
import type { Gait } from './gait.ts';
import type { Tread } from './treads.ts';
import { Way } from './way.ts';

const clamp = (x: number, a: number, b: number) => (x < a ? a : x > b ? b : x), soft = (a: number, b: number, x: number) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }, wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));
/** Where a body stands: feet, direction (0 = +Z, left positive), size. */
export interface Stand { x: number; y: number; z: number; yaw: number; scale: number }
/** Height of whatever one can stand on at x, z, searched from a little above y. */
export type Ground = (x: number, z: number, y: number, /** Told which step it is, if it is one; otherwise its `y` is NaN. */ step?: Tread) => number;
/** What a shoe leaves behind where it has come down: the middle of the sole in the world, where its toes point (0 = +Z, left positive), how the ground falls away before them, radians; half its length; how fast he goes, m/s; which foot; the first moment after a jump. */
export interface Sole { x: number; y: number; z: number; yaw: number; slope: number; half: number; speed: number; left: boolean; hard: boolean }
/** How the body has gone on since the last call: its turn to the left, and where the old place lies now, in its own frame. */
export interface Moved { yaw: number; x: number; z: number }
const SIDES: Side[] = ['left', 'right'], V = new Float32Array(3), Q = new Float32Array(4), Q1 = new Float32Array(4), TOE = new Float32Array(4), A = new Float32Array(6), HEEL = new Float32Array(6), BALL = new Float32Array(6), TIP = new Float32Array(6), LOW = new Float32Array(2), TO = new Float32Array(6), YAW = new Float32Array(2), ROLL = new Float32Array(2), PITCH = new Float32Array(2), /** How far the soles lie forward, with the slope of the ground. */ LIE = new Float32Array(2), SHAPE = [HEEL, BALL, TIP], BACK = new Float32Array(4);
/** How far the shoe reaches behind the ankle and in front of it, and half its breadth, metres. */
export const SHOE = { m: [0.078, 0.218], f: [0.042, 0.222] } as const; const BREADTH = 0.05, /** Places under it, from heel (0) to ball (1) and beyond. */ UNDER_SOLE = [0, 0.33, 0.66, 1, 1.3], /** So far behind the ball the height of a slope is taken. */ BEHIND = 0.147;
/** Points of the sole from its back end to the tip, and moments of a step at which it is made sure that they get past the edges. */
const SOLE = [0, 0.17, 0.34, 0.5, 0.66, 0.84, 1], MOMENTS = 15;
/** How far a foot may be from where the movement has it, metres, before it slides after all; and how far off one stands without setting a foot right: metres, radians. */
const FAR = 0.3, OFF = 0.1, TWIST = 0.36;
/** One foot is beside the other, and past it: metres between their ankles along the way he goes. */
const BESIDE = 0.12, PASSED = 0.5;

class Foot {
  /** Its print has been made: it has not left the ground since. */ pressed = false;
  /** On the ground, or on its way; with a step of its own, not with one of the gait; lifted before the gait would have done it. */ down = true; own = false; early = false; /** How much of its way it has done, 0 … 1; phase or seconds still to go. */ u = 1; left = 0; dur = 0.3; /** Seconds on the ground. */ still = 9;
  /** Shift and turn against the movement: now, and when it left the ground. */ x = 0; z = 0; a = 0; x0 = 0; z0 = 0; a0 = 0; /** Where it should land, eased. */ tx = 0; tz = 0; ta = 0;
  /** Heel, ball and direction as they were shown last, in the frame of the body. */ hx = 0; hz = 0; bx = 0; bz = 0; d = 0; /** … and the tip of the shoe. */ px = 0; pz = 0; /** Seconds in the air. */ air = 0;
  /** On its way over steps by a plan: from where the ankle goes and where to, with the direction and the pitch of the shoe (heel up) at both ends, all in the frame of the body but fast in the world; how much higher than straight it has to go; up or down. */ plan = false; sx = 0; sz = 0; sd = 0; sp = 0; ex = 0; ez = 0; ed = 0; ep = 0; hump = 0; up = 0; /** Metres it is drawn back. */ draw = 0; /** So far ahead of the body the ankle lands. */ ahead = 0; /** He was coming to a stand when that was planned. */ stops = false; /** Times a standing foot has been looked after. */ sees = 0; /** So much higher than its step lies the ramp there that the body walks on. */ sink = 0; /** The way along its step, to its own side. */ gx = 0; gz = 0; /** Somebody who runs round a curve does not lead his foot straight across it: so far to the right of the straight line it goes in the middle. */ bend = 0; /** Where the body will be when it comes down, and which way the foot will point, as that was foreseen; and the speed that was meant for. */ nx = 0; nz = 0; nd = 0; nv = 0; /** How it will stand to the body then: beside it, in front of it, lower. */ rx = 0; rz = 0; deep = 0; /** It was led onto its step and stays on it. */ led = false; /** How it moves over the ground, metres a second, and how much of that it still has at the beginning of its way, metres. */ vx = 0; vy = 0; vz = 0; cx = 0; cy = 0; cz = 0;
  /** The ankle as it was shown last. */ ax = 0; az = 0; /** How much the pitch of the shoe is one of its own instead of that of the stride, and that pitch. */ hold = 0; tilt = 0; /** Standing: the shift against the pose that puts the whole shoe on one step. */ wx = 0; wz = 0;
  /** Height and slope of the ground that carries it: now, when it left it, where it will land. */ y = 0; t = 0; y0 = 0; t0 = 0; y1 = 0; t1 = 0; looks = 0; /** Metres the heel had to go when it left the ground, and the share of them that is done. */ way = 0; p = 0; /** The height it is led to: `y1`, eased, because a later look may find another tread. */ ye = 0; /** How much the sole is held to the ground, and how far the heel is raised because the leg ends; how much the leg lacks (less than `fold`: it is bent too far to stand on). */ c = 1; roll = 0; lack = 0; fold = -1; /** On its way down over steps: how high it is at every moment. */ rod = new Float64Array(MOMENTS + 1); /** Raised over the ground on its way. */ skim = 0; /** The height of the shoe as it was shown last, while there is no plan. */ high = 0; /** So far below the movement the ground has held it: now, and when it was let go. */ dip = 0; held = 0; /** Since it left the ground he has made up his mind to stop, if only for a moment. */ halts = false;
  /** The body has gone on: what keeps its place in the world lies elsewhere in its frame. */
  move(m: Moved, c: number, n: number): void {
    let x = this.ax, z = this.az; this.ax = x * c + z * n + m.x; this.az = z * c - x * n + m.z; x = this.nx; z = this.nz; this.nx = x * c + z * n + m.x; this.nz = z * c - x * n + m.z; this.nd += m.yaw; if (!this.plan) return;
    x = this.sx; z = this.sz; this.sx = x * c + z * n + m.x; this.sz = z * c - x * n + m.z; x = this.ex; z = this.ez; this.ex = x * c + z * n + m.x; this.ez = z * c - x * n + m.z; x = this.cx; z = this.cz; this.cx = x * c + z * n; this.cz = z * c - x * n; x = this.gx; z = this.gz; this.gx = x * c + z * n; this.gz = z * c - x * n; this.sd += m.yaw; this.ed += m.yaw;
  }
}

/**
 * Feet that stay where they are put.  A foot on the ground keeps its place in the world while the body goes on above it, whatever the speed or the turn; a swinging one is led to where the body
 * will need it.  Somebody who turns on the spot, or has come to a stand with his feet apart, sets them right with small steps.  Soles lie on slopes and on the treads of stairs, and the hips
 * come down as far as the legs need it.  Everything happens in the frame of the body, so it also works in a moving bus.
 */
export class Feet {
  private feet = [new Foot(), new Foot()]; private drop = 0; private fall = 0; private w = 1; private fresh = true; private calm = 0; /** Called when a foot has made a step of its own. */ stepped: ((left: boolean) => void) | null = null; private tell: ((s: Sole, on: boolean) => void) | null = null; private sole: Sole = { x: 0, y: 0, z: 0, yaw: 0, slope: 0, half: 0.15, speed: 0, left: true, hard: false }; /** Seconds since he came down from a jump. */ private fell = 9;
  /** Height about which the ground of a foot is looked for: his own, or on a flight that of the tread where he will be. */ private base = 0; /** Metres the foot that carries him lies behind where the stride has it: he has gained speed since he set it down, and takes the next steps a little quicker. */ lag = 0;
  reset(): void { this.fresh = this.placed = true; this.last = NaN; for (const f of this.feet) f.pressed = false; }
  /** Called when a sole has come down (`on`) and when it leaves the ground; the object is used again. Of feet that stand there already it hears at once. */
  get print(): ((s: Sole, on: boolean) => void) | null { return this.tell; }
  set print(cb: ((s: Sole, on: boolean) => void) | null) { this.tell = cb; for (const f of this.feet) f.pressed = false; }
  /** How far the body has come down for the lower one of both feet, in its own frame. */ get sunk(): number { return this.drop * this.w; }
  /** A foot stands on a step, or is on its way over some. */
  get climbing(): boolean { for (const f of this.feet) if (f.plan || f.led || f.hold > 0) return true; return false; }
  /** He sits down or gets on a bicycle: what has been done for the feet is in the pose that fades out, at its place in the world. */
  leave(): void { this.fresh = true; this.w = 0; this.drop = 0; for (const f of this.feet) f.pressed = false; }
  /** He comes down: from this moment on his feet carry him, where they are. */
  touch(): void { this.fresh = true; this.w = 1; this.fell = 0; }
  /** The foot that is on its way over steps already, or else the one that is further behind: with it he should begin to walk. */
  get behind(): boolean { const [l, r] = this.feet; return !l.down && l.plan ? true : !r.down && r.plan ? false : l.hz < r.hz - 0.02 ? true : r.hz < l.hz - 0.02 ? false : l.still > r.still; }

  /** `p` has been solved into `l.sk`; `lean`: a turn of the whole body about the ground under it that is already in it. `turn`: radians per second to the left. `stop`: metres until he stands. `later`: metres he will go in the next t seconds. `aside`: how far to the left of where he faces (or of his back, when he walks backwards) he goes. */
  apply(p: Pose, l: Limbs, s: Stand, ground: Ground | null, on: boolean, g: Gait, m: Moved, turn: number, speed: number, stop: number, lean: ArrayLike<number>, dt: number, later = (t: number): number => speed * t, aside = 0): void {
    this.sx = Math.sin(aside); this.sz = Math.cos(aside); for (const f of this.feet) if (!Number.isFinite(f.ax + f.az + f.y + f.a + this.span + this.lag)) { this.fresh = true; this.span = this.lag = this.fall = this.sway[0] = this.sway[1] = 0; }   // should a number ever get lost, the feet begin again from the pose
    this.w += ((on ? 1 : 0) - this.w) * (1 - Math.exp(-(on ? 14 : 18) * dt)); this.fell += dt; if (!on && this.w < 0.01) { this.w = 0; this.fresh = true; this.drop = 0; return; } const w = this.w;
    const { P, D, J } = l.sk, cs = Math.cos(s.yaw) * s.scale, sn = Math.sin(s.yaw) * s.scale, k = s.scale, F = this.feet; BACK[0] = -lean[0]; BACK[1] = -lean[1]; BACK[2] = -lean[2]; BACK[3] = lean[3];
    const look = (x: number, z: number, y = this.base, step?: Tread): number => (ground ? ground(s.x + cs * x + sn * z, s.z - sn * x + cs * z, y + 0.55, step) : s.y); this.base = s.y;
    if (on) this.level(p, l, lean); if (this.sway[0] || this.sway[1]) this.shift(p, P, this.sway[0] * w, this.sway[1] * w);
    // --- where the movement has the feet, upright ---
    for (let i = 0; i < 2; i++) {
      const f = l.leg[SIDES[i]], a = f.c * 3, b = f.last * 3, o = i * 3; V[0] = P[a]; V[1] = P[a + 1]; V[2] = P[a + 2]; rotate(BACK, 0, V, V); A[o] = V[0]; A[o + 1] = V[1]; A[o + 2] = V[2];
      V[0] = 0; V[1] = -J[a + 1]; V[2] = -0.05; rotate(D, f.c * 4, V, V); for (let n = 0; n < 3; n++) V[n] += P[a + n]; rotate(BACK, 0, V, V); HEEL[o] = V[0]; HEEL[o + 1] = V[1]; HEEL[o + 2] = V[2];
      V[0] = 0; V[1] = -J[b + 1]; V[2] = 0.03; rotate(D, f.last * 4, V, V); for (let n = 0; n < 3; n++) V[n] += P[b + n]; rotate(BACK, 0, V, V); BALL[o] = V[0]; BALL[o + 1] = V[1]; BALL[o + 2] = V[2]; V[0] = 0; V[1] = 0.007 - J[b + 1]; V[2] = 0.066; rotate(D, f.last * 4, V, V); for (let n = 0; n < 3; n++) V[n] += P[b + n]; rotate(BACK, 0, V, V); TIP[o] = V[0]; TIP[o + 1] = V[1]; TIP[o + 2] = V[2]; LOW[i] = Math.min(HEEL[o + 1], BALL[o + 1], V[1]);
      const jx = J[b] - J[a], jz = J[b + 2] - J[a + 2], jl = Math.hypot(jx, jz) || 1; V[0] = jz / jl; V[1] = 0; V[2] = -jx / jl; rotate(D, f.c * 4, V, V); rotate(BACK, 0, V, V); YAW[i] = Math.atan2(-V[2], V[0]);   // from the axis about which the foot rolls: it stays level however steep the sole stands
    }
    if (this.fresh) { this.fresh = false; this.drop = 0; for (let i = 0; i < 2; i++) { const f = F[i], o = i * 3; f.dur = 0.2; f.x = f.z = f.a = f.x0 = f.z0 = f.a0 = f.roll = f.way = f.p = f.air = f.skim = 0; f.still = 9; f.looks = 0; f.y = f.y0 = f.y1 = f.ye = this.rest(f, HEEL[o], HEEL[o + 2], BALL[o], BALL[o + 2], look, s, k); f.t = f.t0 = f.t1 = this.slope; f.plan = false; f.hold = f.tilt = 0; f.down = g.on && on ? g.since(i) < g.down : LOW[i] - (f.y - s.y) / k < 0.05; f.own = !f.down && !g.on; f.u = f.down ? 1 : 0; f.left = 1 - g.since(i); f.c = f.down ? 1 : 0; f.hx = HEEL[o]; f.hz = HEEL[o + 2]; f.bx = BALL[o]; f.bz = BALL[o + 2]; f.px = TIP[o]; f.pz = TIP[o + 2]; f.d = YAW[i]; f.ax = A[o]; f.az = A[o + 2]; f.wx = f.wz = 0; } this.span = this.low = 0; if (this.placed && !g.on && ground) for (let i = 0; i < 2; i++) { const f = F[i]; this.settle(i, look, s, l.g); if (f.wx || f.wz) { f.hx += f.wx; f.bx += f.wx; f.px += f.wx; f.ax += f.wx; f.hz += f.wz; f.bz += f.wz; f.pz += f.wz; f.az += f.wz; f.y = f.y0 = f.y1 = f.ye = FIT[2]; } } this.placed = false; }

    // --- one foot after the other: planted or on its way ---
    const climb = dt > 0 && Math.abs(s.y - this.last) < 1 ? (s.y - this.last) / dt : 0; this.last = s.y; const gait = g.on, rate = Math.max(Math.abs(g.rate), 0.6), fwd = g.rate >= 0 ? 1 : -1; let need = 0, off = 0, far = -1, lag = 0; const c = Math.cos(m.yaw), n = Math.sin(m.yaw);
    if (dt > 0) for (const f of F) f.move(m, c, n);
    for (let i = 0; i < 2; i++) {
      const f = F[i], o = i * 3, q = g.since(i), stance = q < g.down; if (gait && !this.going && f.own && f.plan && !stance) { f.own = false; f.looks = 0; f.left = until(g, q); }   // he begins to walk: the small step he was just making over the stairs becomes his first one
      const done = fwd > 0 ? q : (stance ? 0 : 1) + g.down - q, ahead = until(g, q), go = g.rest >= 0 ? Math.min(ahead, g.rest) : ahead; f.still += dt; if (!ground) { f.y = f.y0 = f.y1 = f.ye = s.y; f.t = f.t0 = f.t1 = 0; }   // nothing known about the ground: it is where the body stands
      if (!stance || !gait) f.early = false; if (gait && dt > 0) {
        const o1 = F[1 - i], late = o1.own && !o1.down && !g.running; if (f.down && !late && f.still > 0.08 && ((!stance && ahead > 0.09 * rate) /* else he would have to be down again at once */ || (done > 0.35 * g.down && (fwd > 0 || g.rest < 0 || g.rest > 0.25 * rate) && (f.lack - f.sink / k > 0.055 || Math.abs(f.a) > 0.95) && (F[1 - i].down || F[1 - i].u > 0.55)) || (f.lack < f.fold && fwd * f.hz < -0.12 && F[1 - i].down && F[1 - i].still > 0.05)) && !(g.rest >= 0 && ground && this.there(i, g, (fwd * stop) / k, look, s, l.g))) { f.down = f.own = false; f.early = stance; this.lift(f); f.left = go; }
        else if (!f.down && !f.own && stance && !f.early) { if (f.plan) f.own = true; else this.land(f); }   // over steps it goes to the end of its way, even if that is a moment late
      } else if (!gait && !f.down && !f.own) { if (f.u > 0.9) this.land(f); f.own = !f.down; f.x0 = f.x; f.z0 = f.z; f.a0 = f.a; f.y0 = f.y; f.t0 = f.t; f.u = 0; f.dur = 0.18; f.looks = 0; }
      if (f.down) {   // the point that touches the ground stays where it is
        let hx = f.hx * c + f.hz * n + m.x, hz = -f.hx * n + f.hz * c + m.z, bx = f.bx * c + f.bz * n + m.x, bz = -f.bx * n + f.bz * c + m.z, px = f.px * c + f.pz * n + m.x, pz = -f.px * n + f.pz * c + m.z; const turned = wrap(f.d + m.yaw - YAW[i]); f.a = clamp(turned, -1, 1);
        if (f.led && turned !== f.a) { const e = f.a - turned, C = Math.cos(e), S = Math.sin(e), x = (hx + bx) / 2, z = (hz + bz) / 2, ex = hx - x, ez = hz - z, tx = px - x, tz = pz - z; hx = x + ex * C + ez * S; hz = z + ez * C - ex * S; bx = 2 * x - hx; bz = 2 * z - hz; px = x + tx * C + tz * S; pz = z + tz * C - tx * S; }   // further than a leg can turn he takes the shoe with him: about its middle, so that it stays on its step
        const ca = Math.cos(f.a), sa = Math.sin(f.a), ux = HEEL[o] - A[o], uz = HEEL[o + 2] - A[o + 2], vx = BALL[o] - A[o], vz = BALL[o + 2] - A[o + 2], wx = TIP[o] - A[o], wz = TIP[o + 2] - A[o + 2], b = soft(-0.012, 0.012, HEEL[o + 1] - BALL[o + 1]), b2 = b * soft(-0.003, 0.006, BALL[o + 1] - TIP[o + 1]);
        f.x = (hx - (A[o] + ux * ca + uz * sa)) * (1 - b) + (bx - (A[o] + vx * ca + vz * sa)) * (b - b2) + (px - (A[o] + wx * ca + wz * sa)) * b2; f.z = (hz - (A[o + 2] - ux * sa + uz * ca)) * (1 - b) + (bz - (A[o + 2] - vx * sa + vz * ca)) * (b - b2) + (pz - (A[o + 2] - wx * sa + wz * ca)) * b2; const d = Math.hypot(f.x, f.z), most = FAR + (f.led ? 0.35 : gait ? 0.1 : 0); if (d > most) { f.x *= most / d; f.z *= most / d; }
      } else {
        let tx = 0, tz = 0, ta = 0, e: number;
        if (f.own) {
          f.u = Math.min(1, f.u + dt / f.dur); e = soft(0.05, 0.95, f.u); ta = gait ? 0 : clamp(turn * 0.12, -0.5, 0.5); if (f.looks === 0) { this.foresee(f, HEEL[o], HEEL[o + 2], BALL[o], BALL[o + 2], look, s, k); if (ground && !gait) this.nudge(i, clamp(turn * Math.max(f.dur, 0.34), -1.2, 1.2), look, s, l.g); }
          if (!gait) { tx = f.wx - this.sway[0]; tz = f.wz - this.sway[1]; }
        }
        else {   // to where he will be in the middle of the time on this foot
          const was = Math.min(f.left, go + Math.abs(g.rate) * dt); f.left = go; /* when he makes up his mind to stop, the rest of the way gets shorter at once: that is no progress */ f.u = go <= 1e-4 || was <= 1e-4 ? 1 : Math.min(1, 1 - (1 - f.u) * Math.min(1, go / was)); e = soft(0, 0.92, f.u);
          const h = (0.5 * g.down) / rate, full = 0.5 * g.down * g.stride, most = speed < 1.2 ? 0.9 : 0.6, th = clamp(turn * h, -most, most), t1 = go / rate; ta = th; const L = g.land, X = L[i * 4], Z = L[i * 4 + 1] - full, ct = Math.cos(th), st = Math.sin(th); if (fwd > 0) { tx = (full * th) / 2 + X * ct + Z * st - X; tz = (-full * th * th) / 6 - X * st + Z * ct - Z; if (g.rest >= 0) { const end = Math.max(0, stop - speed * t1 * 0.7) + g.stand[i * 2 + 1] - L[i * 4 + 1]; tz = ahead > g.rest ? 0 : clamp(end, -0.75 * full, 0); tx = ahead > g.rest ? 0 : g.stand[i * 2] - X; } const x1 = X + tx; tx += i ? Math.min(0, 0.02 - x1) : Math.max(0, -0.02 - x1); }
          if (ground) { const stops = g.rest >= 0, turns = Math.abs(turn) > 1.5; this.lands(i, g, t1, (fwd * speed * t1) / k, turn, tx, tz);
            const last = stops && ahead + 1 > g.rest ? (fwd * stop) / k : NaN, nx = last === last ? last * this.sx : SET[4], nz = last === last ? last * this.sz : SET[5], nd = Math.atan2(SET[2] - SET[0], SET[3] - SET[1]);
            if (f.looks === 0 || (f.looks === 1 && !f.plan && f.u > 0.5 && t1 > 0.08) || (f.u < 0.75 && t1 > 0.12 && (f.stops !== stops || (f.u > 0.2 && (Math.hypot(nx - f.nx, nz - f.nz) > 0.2 || (f.plan && (Math.abs(wrap(nd - f.nd)) > 0.5 || Math.abs(speed / k - f.nv) > 0.3 + 0.12 * f.nv))))))) {   // at the beginning, once more on the way, and when he has changed his mind
              const was = f.plan, own = stops || turns ? rate : clamp(speed / k / Math.max(0.1, g.stride), 0.6, 2), t = go / own, on = later(t) / k; f.nx = nx; f.nz = nz; f.nd = nd; f.nv = on / Math.max(t, 0.02); f.stops = stops; this.lands(i, g, t, fwd * on, turn, tx, tz);   // with the stride he would have on the flat
              if (this.seek(i, g, f.nv, look, s, l.g, last, turns, t1)) { f.left = go; f.u = 0; } else if (was) { f.y -= Math.max(0, LOW[i]) * k; this.lift(f); f.left = go; e = 0; } this.lands(i, g, t1, (fwd * speed * t1) / k, turn, tx, tz);
            }
            if (!f.plan && (f.looks === 0 || (f.looks === 1 && f.u > 0.5) || (f.looks === 2 && f.u > 0.82))) this.foresee(f, SET[0], SET[1], SET[2], SET[3], look, s, k); } const left = (fwd * speed * t1) / k + L[i * 4 + 1] + tz - HEEL[o + 2] - f.z; if (f.way === 0) f.way = Math.max(0.2, left); f.p = Math.max(f.p, clamp(1 - left / f.way, 0, 1));
        }
        if (f.plan && !f.own && ground && dt > 0 && f.u < 0.92) { const b = F[1 - i], m = this.lacks(i, b.plan ? b.ex : b.down ? b.ax : 9, b.plan ? b.ez : b.az); if (m > 0.004) this.slide(f, Math.min(m, 2.5 * dt), look, s); }   // he has turned meanwhile: it comes down on its own side all the same
        if (f.plan) this.along(f, A[o], A[o + 2], YAW[i], dt); else {
        if (g.rest >= 0) f.halts = true; if (f.air === 0 || (f.u < 0.12 && (f.own || !f.halts))) { f.tx = tx; f.tz = tz; f.ta = ta; } else { /* from then on by and by, and if he makes up his mind to stop while it has just left the ground, from that moment on */ const q = 1 - Math.exp(-18 * dt), m = 2 * dt; f.tx += clamp((tx - f.tx) * q, -m, m); f.tz += clamp((tz - f.tz) * q, -m, m); f.ta += clamp(wrap(ta - f.ta) * q, -3 * m, 3 * m); } tx = f.tx; tz = f.tz; ta = f.ta;
        f.air += dt; let ea = e; if (!f.own) { const q = 1 - Math.exp(-f.air / 0.05); ea = 1 - (1 - e) * (1 - Math.min(1, 0.2 / (Math.abs(f.a0) + 1e-4)) * q); e = 1 - (1 - e) * (1 - Math.min(1, 0.05 / (Math.hypot(f.x0, f.z0) + 1e-4)) * q); }   // a few centimetres and degrees are made up at once
        f.x = f.x0 + (tx - f.x0) * e; f.z = f.z0 + (tz - f.z0) * e; f.a = f.a0 + wrap(ta - f.a0) * ea; f.ye += clamp((f.y1 - f.ye) * (1 - Math.exp(-18 * dt)), -2.5 * dt, 2.5 * dt); const high = f.own ? 0 : clamp(f.ye - f.y0 - 0.05, 0, 0.3); if (high > 0) f.z -= Math.min(0.09, high * 0.4) * Math.sin(Math.PI * Math.min(1, f.u / 0.75)); const up = f.ye > f.y0 ? soft(0, 0.6 - Math.min(0.2, high), f.u) : soft(0.3, 1, f.u); f.y = f.y0 + (f.ye - f.y0) * up; const flight = f.own || fwd < 0 ? 0 : soft(0.3, 0.45, f.ye - f.y0); if (flight > 0) f.y += (f.y0 + (f.ye - f.y0) * f.p + 0.13 * soft(0, 0.14, f.p) * (1 - soft(0.8, 1, f.p)) - f.y) * flight; /* over several treads at once the foot goes along the flight */ }
        f.t = f.t0 + (f.t1 - f.t0) * soft(0.1, 0.8, f.u); { const r = this.round(i, A[o] + f.x, A[o + 2] + f.z); if (r > 0) { f.x += r * (i ? -this.sz : this.sz); f.z += r * (i ? this.sx : -this.sx); } } /* also in the picture in which it comes down */ if (f.own && f.u >= 1) { const d = Math.hypot(f.x0, f.z0), a = Math.abs(f.a0); this.land(f); if ((d > 0.07 || a > 0.3) && !gait && this.stepped) this.stepped(i === 0); }
      }
      const ca = Math.cos(f.a), sa = Math.sin(f.a), ux = HEEL[o] - A[o], uz = HEEL[o + 2] - A[o + 2], vx = BALL[o] - A[o], vz = BALL[o + 2] - A[o + 2], wx = TIP[o] - A[o], wz = TIP[o + 2] - A[o + 2]; f.px = A[o] + f.x + wx * ca + wz * sa; f.pz = A[o + 2] + f.z - wx * sa + wz * ca; f.hx = A[o] + f.x + ux * ca + uz * sa; f.hz = A[o + 2] + f.z - ux * sa + uz * ca; f.bx = A[o] + f.x + vx * ca + vz * sa; f.bz = A[o + 2] + f.z - vx * sa + vz * ca; f.d = YAW[i] + f.a; if (dt > 0) { f.vx = (A[o] + f.x - f.ax) / dt; f.vz = (A[o + 2] + f.z - f.az) / dt; if (!f.plan) { const h = f.y + this.over(i, k); f.vy = f.down ? 0 : (h - f.high) / dt; f.high = h; } } f.ax = A[o] + f.x; f.az = A[o + 2] + f.z; this.pitch(f, done / g.down, gait, dt);
      f.c += clamp((f.down ? 1 : 0) - f.c, -dt / 0.08, dt / 0.06); if (f.down && ground && dt > 0 && (f.looks === 0 || f.still > f.looks * 0.4)) { f.looks++; f.y1 = this.rest(f, f.hx, f.hz, f.bx, f.bz, look, s, k); f.t1 = this.slope; } if (f.down && dt > 0) { const e = 1 - Math.exp(-22 * dt); f.y += (f.y1 - f.y) * e; f.t += (f.t1 - f.t) * e; } if (dt > 0 && (on && f.down) !== f.pressed) this.press(i, s, l, speed);
      if (f.down && gait && q > 0.1) lag = Math.max(lag, -fwd * f.z); if (f.down && !gait) { if (ground && dt > 0 && f.still > 0.02 + 0.3 * f.sees) { f.sees++; this.settle(i, look, s, l.g); } const v = Math.max(Math.hypot(f.x - f.wx + this.sway[0], f.z - f.wz + this.sway[1]) / OFF, Math.abs(f.a) / TWIST); if (v > off) { off = v; far = i; } }
    }
    this.going = gait; this.lag = lag; if (dt > 0) this.measure(g, fwd, s, gait, dt); const low = this.low * w; if (low > 0.0005) { p.root[1] -= low; for (let b = 1; b < P.length; b += 3) P[b] -= low; }
    // --- standing: small steps set the feet right ---
    this.calm = gait || Math.abs(turn) > 0.25 ? 0 : this.calm + dt; if (!gait && dt > 0 && far >= 0 && F[1 - far].down && F[1 - far].still > 0.04 && (off > 1 || (off > 0.55 && this.calm > 0.35))) { const f = F[far]; f.down = false; f.own = true; f.dur = clamp(0.33 - 0.035 * Math.abs(turn), 0.17, 0.33); this.lift(f); }

    // --- targets for the ankles, and how far the hips have to come down for them ---
    for (let i = 0; i < 2; i++) {
      const f = F[i], o = i * 3, lg = l.leg[SIDES[i]], h = lg.a * 3, arc = f.own && !f.down && !f.plan ? Math.sin(Math.PI * f.u) : 0, tip = f.own && !f.down && !f.plan ? Math.sin(Math.PI * Math.min(1, f.u * 1.5)) * -0.24 * Math.min(1, (Math.hypot(f.x0, f.z0) + Math.abs(f.a0) * 0.2) * 9) : 0, rise = clamp((f.y - s.y) / k, f.plan ? -0.85 : -0.55, f.plan ? 0.75 : 0.45), hop = arc * 0.045 * Math.min(1, (Math.hypot(f.x0, f.z0) + Math.abs(f.a0) * 0.2) * 9), lies = f.plan ? Math.max(f.c, soft(0.5, 1, f.u)) : f.c; PITCH[i] = tip; LIE[i] = f.t * (0.3 + 0.7 * lies) * w;
      V[0] = A[o]; V[1] = A[o + 1]; V[2] = A[o + 2]; rotate(lean, 0, V, V); const c = Math.max(f.c, f.own || f.plan ? 1 : 0), dip = (V[1] - A[o + 1]) * (1 - c) + LOW[i], vy = rise + hop + (f.plan ? -LOW[i] : f.down ? -dip * f.c : 0.03 * Math.log(1 + Math.exp(-dip / 0.03 * 3)) / 3 - f.held * f.c); f.dip = f.down ? Math.max(0, dip) * f.c : 0; /* let go late, it follows the movement in a moment and does not jump up to it */ TO[o] = V[0] + (A[o] - V[0]) * c + f.x * w; TO[o + 1] = V[1] + (A[o + 1] - V[1]) * c + (vy + (lies > 0 && Math.abs(f.t) > 0.004 ? this.leans(i, LIE[i], f.t) * lies : (this.moved = 0))) * w; TO[o + 2] = V[2] + (A[o + 2] - V[2]) * c + (f.z + this.moved * lies) * w; ROLL[i] = 0; if (dt > 0) TO[o + 1] += this.skim(i, on && ground !== null && !f.down && !f.plan, look, s, dt) * w;
      const near = f.down ? 1 : soft(0.72, 1, f.u), len = (this.thigh[i] ||= Math.hypot(J[lg.b * 3] - J[h], J[lg.b * 3 + 1] - J[h + 1], J[lg.b * 3 + 2] - J[h + 2]) + Math.hypot(J[lg.c * 3] - J[lg.b * 3], J[lg.c * 3 + 1] - J[lg.b * 3 + 1], J[lg.c * 3 + 2] - J[lg.b * 3 + 2])) * 0.9975, dx = TO[o] - P[h], dz = TO[o + 2] - P[h + 2], r2 = dx * dx + dz * dz; let lack = P[h + 1] - TO[o + 1] - Math.sqrt(Math.max(0.04, len * len - r2));
      f.roll += ((f.down && lack > 0 ? Math.min(0.55, lack / 0.12) * soft(0.02, 0.18, -dz) : 0) - f.roll) * (1 - Math.exp(-(f.down ? 18 : 40) * dt)); if (f.roll > 0.004) { ROLL[i] = f.roll; lack -= 0.125 * Math.sin(f.roll); } f.lack = f.down ? lack : 0; f.fold = -0.2 * len;   // the heel comes up before the hips go down
      if (f.plan) { const go = !f.own && g.rest < 0, left = f.own ? (1 - f.u) * f.dur : f.left / rate, deep = f.deep + ((s.y + climb * left - f.y1) / k - f.deep) * soft(0.3, 0.8, f.u) /* the body follows the ramp a little late: the nearer he comes, the more counts where it really is */, x = f.rx - P[h], z = f.rz - (go ? g.hip[i * 2 + 1] : P[h + 2]); if (on) need = Math.max(need, clamp((go ? g.hip[i * 2] - low : P[h + 1]) + deep - J[lg.c * 3 + 1] - 0.11 * Math.sin(f.ep) /* on the ball of the foot */ - Math.sqrt(Math.max(0.04, len * len - x * x - z * z)), 0, 0.22) * soft(0, 0.8, f.u)); }   // they are down when it comes to stand
      else if (on) need = Math.max(need, Math.min(f.hold > 0 ? 0.22 : 0.16, Math.max(0, lack)) * near);
    }
    if (dt > 0) this.follow(gait, w, dt); if (dt > 0) { const was = this.drop; if (F[0].plan || F[1].plan || F[0].hold > 0 || F[1].hold > 0) { const om = need > was ? 26 : 10, x = was - need, a = (this.fall + om * x) * dt, e = Math.exp(-om * dt); this.drop = Math.max(0, need + (x + a) * e); this.fall = (this.fall - om * a) * e; } else { this.drop += (need - was) * (1 - Math.exp(-(need > was ? 32 : 9) * dt)); this.fall = (this.drop - was) / dt; } } const drop = this.drop * w; if (drop > 0.0005) { p.root[1] -= drop; for (let b = 1; b < P.length; b += 3) P[b] -= drop; }

    // --- and the legs go there ---
    for (let i = 0; i < 2; i++) {
      const f = F[i], o = i * 3, lg = l.leg[SIDES[i]], a = lg.c * 3, d = lg.c * 4, e = lg.last * 4; if (drop < 0.0005 && Math.abs(TO[o] - P[a]) + Math.abs(TO[o + 1] - P[a + 1]) + Math.abs(TO[o + 2] - P[a + 2]) < 0.002 && Math.abs(f.a) < 0.005 && Math.abs(f.t) < 0.004 && ROLL[i] === 0 && PITCH[i] === 0) continue;
      const level = Math.max(f.c, f.own || f.plan ? 1 : 0) * w, half = LIE[i] / 2, ha = (f.a * w) / 2; for (let n = 0; n < 4; n++) Q[n] = D[d + n]; if (level > 0.01) { Q1[0] = BACK[0] * level; Q1[1] = BACK[1] * level; Q1[2] = BACK[2] * level; Q1[3] = Math.sqrt(1 - Q1[0] ** 2 - Q1[1] ** 2 - Q1[2] ** 2); mul(Q1, 0, Q, 0, Q, 0); }
      Q1[0] = 0; Q1[1] = Math.sin(ha); Q1[2] = 0; Q1[3] = Math.cos(ha); mul(Q1, 0, Q, 0, Q, 0); Q1[0] = Math.sin(half); Q1[1] = 0; Q1[2] = 0; Q1[3] = Math.cos(half); mul(Q1, 0, Q, 0, Q, 0);
      const roll = ROLL[i] * w, tip = PITCH[i] * w; let x = TO[o], y = TO[o + 1], z = TO[o + 2];
      if (roll > 0.002 || tip) {   // about the ball of the foot; the toes stay on the ground
        const r = roll - tip, th = YAW[i] + f.a, ax = Math.cos(th), az = -Math.sin(th), sr = Math.sin(r / 2), cr = Math.cos(r / 2); if (roll > 0.002) mul(Q, 0, p.q, e, TOE, 0); Q1[0] = ax * sr; Q1[1] = 0; Q1[2] = az * sr; Q1[3] = cr; mul(Q1, 0, Q, 0, Q, 0);
        if (roll > 0.002) { V[0] = x - (f.bx * w + (1 - w) * BALL[o]); V[1] = y - 0.012 - (f.y - s.y) / k; V[2] = z - (f.bz * w + (1 - w) * BALL[o + 2]); rotate(Q1, 0, V, V); x = f.bx * w + (1 - w) * BALL[o] + V[0]; y = 0.012 + (f.y - s.y) / k + V[1]; z = f.bz * w + (1 - w) * BALL[o + 2] + V[2]; }
      }
      l.step(p, SIDES[i], x, y, z); l.orient(p, lg.c, Q); l.sk.solve(p, lg.c, lg.last); if (roll > 0.002) { l.orient(p, lg.last, TOE); l.sk.solve(p, lg.last, lg.last); }
    }
  }
  /** A sole has come down or leaves the ground: says where. It lands on its heel or on its ball, and that place is where the print has it, whatever the rest of the shoe still has to do. */
  private press(i: number, s: Stand, l: Limbs, speed: number): void {
    const f = this.feet[i], q = this.sole, o = i * 3, [back, front] = SHOE[l.g], J = l.sk.J, g = l.leg[SIDES[i]], u = g.c * 3, v = g.last * 3, half = (front + back) / 2, b = soft(-0.012, 0.012, HEEL[o + 1] - BALL[o + 1]), dx = Math.sin(f.d), dz = Math.cos(f.d), mid = front - half, h = mid + 0.05, t = mid - 0.03 - Math.hypot(J[v] - J[u], J[v + 2] - J[u + 2]), x = (f.hx + dx * h) * (1 - b) + (f.bx + dx * t) * b, z = (f.hz + dz * h) * (1 - b) + (f.bz + dz * t) * b, cs = Math.cos(s.yaw) * s.scale, sn = Math.sin(s.yaw) * s.scale;
    f.pressed = !f.pressed; if (!this.tell) return; q.x = s.x + cs * x + sn * z; q.y = f.y1; q.z = s.z - sn * x + cs * z; q.yaw = s.yaw + f.d; q.slope = f.t1; q.half = half * s.scale; q.speed = speed; q.left = i === 0; q.hard = this.fell < 0.12; this.tell(q, f.pressed);
  }
  private going = false; private thigh = [0, 0]; private slope = 0; private moved = 0; /** Height of the body in the picture before. */ private last = NaN; /** The way he goes, against where he faces: its sine and cosine. */ private sx = 0; private sz = 1;
  /** Where the foot of a stride comes down in t seconds, when the body goes `on` metres until then (→ SET: heel x, z, ball x, z, the body x, z, and sine and cosine of the way it has then). */
  private lands(i: number, g: Gait, t: number, on: number, turn: number, tx: number, tz: number): void {
    const L = g.land, w = turn * t, c = Math.cos(w), n = Math.sin(w), ox = on * w * 0.5, less = g.rate >= 0 ? 0 : g.down * g.stride, S = this.sx, C = this.sz; SET[4] = ox; SET[5] = on; SET[6] = n * C + c * S; SET[7] = c * C - n * S; for (let j = 0; j < 4; j += 2) { const x = L[i * 4 + j] + tx, z = L[i * 4 + j + 1] + tz - less; SET[j] = ox + x * c + z * n; SET[j + 1] = on - x * n + z * c; }
    if (S !== 0) for (let j = 0; j < 6; j += 2) { const x = SET[j], z = SET[j + 1]; SET[j] = x * C + z * S; SET[j + 1] = z * C - x * S; }
  }
  /** Legs do not cross: while a foot on its way goes past the other one, or comes down close before or behind it, it stays on its own side of it, as far as the movement has the two apart there; over steps, where it does not swing as high as on the flat, a shoe's breadth. With its ankle at x, z: so far to its own side it has to go round. */
  private round(i: number, x: number, z: number): number {
    const f = this.feet[i], o = this.feet[1 - i], a = i * 3, b = 3 - a, side = i ? -1 : 1, S = this.sx, C = this.sz, gap = Math.abs((x - o.ax) * S + (z - o.az) * C); if (gap > PASSED) return 0;
    const e = clamp(side * ((A[a] - A[b]) * C - (A[a + 2] - A[b + 2]) * S), f.plan ? 0.03 + 0.06 * (1 - soft(0.1, 0.25, f.y - o.y)) : 0.03, 0.12) - side * ((x - o.ax) * C - (z - o.az) * S); return e > 0 ? ((e * e) / (e + 0.008)) * (1 - soft(BESIDE, PASSED, gap)) * (0.5 + 0.5 * o.c) * (1 - f.c) : 0;
  }
  /** So high over its own ground (`y`) the movement has a foot that swings without a plan. */
  private over(i: number, k: number): number { return Math.max(0, LOW[i]) * k * (1 - this.feet[i].c); }
  /** A sole that lies on a slope is turned (by `t`, falling forward) about the ankle: so much higher than on the flat this has to be for the lowest place of the shoe to touch the ground, whatever its pitch, and so far forward (→ moved) for that place to stay where it is. */
  private leans(i: number, t: number, ground: number): number {
    const o = i * 3, s = Math.sin(t), c = Math.cos(t), n = Math.tan(ground), b = soft(-0.012, 0.012, HEEL[o + 1] - BALL[o + 1]), b2 = b * soft(-0.003, 0.006, BALL[o + 1] - TIP[o + 1]), ref = BALL[o + 2] - A[o + 2] - BEHIND; let is = -1e9, was = -1e9, back = 0;
    for (let j = 0; j < 3; j++) { const X = SHAPE[j], y = X[o + 1] - A[o + 1], z = X[o + 2] - A[o + 2]; back += (j === 0 ? 1 - b : j === 1 ? b - b2 : b2) * (z - y * s - z * c); }
    for (const X of SHAPE) { const y = X[o + 1] - A[o + 1], z = X[o + 2] - A[o + 2]; is = Math.max(is, -n * (y * s + z * c + back - ref) - y * c + z * s); was = Math.max(was, -y); } this.moved = back; return is - was;
  }
  /** A foot that swings without a plan does not go through the ground between the place it left and the one it is going to: so much is it raised. */
  private skim(i: number, swings: boolean, look: Look, s: Stand, dt: number): number {
    const f = this.feet[i], o = i * 3, k = s.scale; let up = 0; if (swings) { const sn = Math.sin(LIE[i]), cs = Math.cos(LIE[i]), ca = Math.cos(f.a), sa = Math.sin(f.a), top = Math.max(f.y0, f.ye) + 0.02; for (const X of SHAPE) { const x = X[o] - A[o], y = X[o + 1] - A[o + 1], z = X[o + 2] - A[o + 2], q = y * sn + z * cs, h = look(TO[o] + x * ca + q * sa, TO[o + 2] - x * sa + q * ca); if (h < top) up = Math.max(up, (h - s.y) / k - TO[o + 1] - (y * cs - z * sn) - 0.012); } }
    f.skim = up > f.skim ? Math.min(up, f.skim + 2.5 * dt) : Math.max(up, f.skim - 0.8 * dt); return f.skim;
  }
  private lift(f: Foot): void { f.held = f.dip; f.halts = false; f.way = f.p = 0; f.x0 = f.x; f.z0 = f.z; f.a0 = f.a; f.y0 = f.y; f.t0 = f.t; f.u = 0; f.looks = f.sees = 0; f.air = f.sink = 0; f.plan = f.led = false; }
  private land(f: Foot): void { if (f.plan) f.c = 1; f.down = true; f.own = f.plan = false; f.u = 1; f.still = 0; f.looks = f.sees = 0; }
  /** The ground a foot lies on, from heel to ball: how high (also `slope`, radians, falling forward). */
  private rest(f: Foot, hx: number, hz: number, bx: number, bz: number, look: Look, s: Stand, k: number): number {
    const a = look(hx, hz), b = look(bx, bz, this.base, STEP), run = Math.max(0.08, Math.hypot(bx - hx, bz - hz)) * k, lo = this.base - 0.55, hi = this.base + 0.45; const q0 = clamp(1 - (BEHIND * k) / run, -0.3, 0.6); this.slope = 0; const d = Math.abs(a - b), steep = d > 0.07 + run * 0.35; let y: number, off = 0, near = Math.min(Math.abs(a - f.y1), Math.abs(b - f.y1)); if (d > 0.035 || f.led) for (let j = steep ? 1 : 2; j < 4; j += steep ? 1 : 2) { const h = look(hx + (bx - hx) * j * 0.25, hz + (bz - hz) * j * 0.25); off = Math.max(off, Math.abs(h - a - (b - a) * j * 0.25)); near = Math.min(near, Math.abs(h - f.y1)); } if (d > run || off > Math.max(0.011, (steep ? 0.12 : 0.3) * d)) y = f.led && near < 0.03 ? f.y1 : Math.max(a, b) > hi ? Math.min(a, b) : Math.max(a, b); /* an edge between them, not a slope: he was led onto one of the two, or else he stands on the upper one */ else { this.slope = clamp(Math.atan2(a - b, run), -0.62, 0.62); y = a + (b - a) * q0; } f.sink = STEP.y === b ? Math.max(0, STEP.ramp - y) : 0;
    const rise = this.slope ? b - a : 0; let up = 0; for (const q of UNDER_SOLE) { const v = (q === 0 ? a : q === 1 ? b : look(hx + (bx - hx) * q, hz + (bz - hz) * q)) - y - rise * (q - q0); if (v > up && (v < 0.07 || (q > 0 && q < 1 && v < 0.3))) up = v; } return clamp(up > 0.008 ? y + up - 0.004 : y, lo, hi);   // a stiff sole lies on the highest places under it; what is much higher and not under its middle is the next step in front of it
  }
  /** Looks at the ground where a foot will land. */
  private foresee(f: Foot, hx: number, hz: number, bx: number, bz: number, look: (x: number, z: number) => number, s: Stand, k: number): void {
    const first = f.looks++ === 0;
    const far = Math.hypot(hx, hz) * k, n = Math.min(6, Math.ceil(far / 0.28)); for (let i = 1; i <= n; i++) this.base = clamp(look((hx * i) / n, (hz * i) / n), s.y - 0.2 - (0.8 * far * i) / n, s.y + 0.2 + (0.8 * far * i) / n);   // a tread further up a flight lies higher than one can see from here
    f.y1 = this.rest(f, hx, hz, bx, bz, look, s, k); f.t1 = this.slope; if (first) f.ye = f.y1; this.base = s.y;
  }

  // ---- steps -----------------------------------------------------------------------------------------------------------------------
  /** Metres of the way that belong to one stride while he goes over steps, 0 when the stride is that of the flat; metres the hips are lower than on the flat, because the way of the body runs along the edges of the steps and the feet stand behind them. */ span = 0; private low = 0;
  /** Standing on steps: how far the body moves over its feet. */ private sway = [0, 0]; /** He has been put here and did not come: the feet may be where they like. */ private placed = true; private readonly way = new Way();

  /**
   * The next step of a stride, when edges lie on its way: onto which tread, and where on it. As far as this speed takes him with a quick but natural step, not higher than legs like to go at once, the whole shoe on the tread
   * and clear of the riser before or behind it.  The heel and the ball are where he would land on the flat, `on` how far his body will have gone by then.  False where the way is even.
   */
  private seek(i: number, g: Gait, v: number, look: Look, s: Stand, who: 'm' | 'f', last: number, turns: boolean, t: number): boolean {
    const [hx, hz, bx, bz, ox0, oz0] = SET, f = this.feet[i], o = this.feet[1 - i], W = this.way, k = s.scale, [back, front] = SHOE[who]; if (last === last && this.end(i, g, last, look, s, who)) { f.ahead = 9; f.looks = 1; f.dur = Math.max(0.15, t); this.reach(f, look, s); this.course(i, f, look, s, who, 0, 0.12, t); return true; } const l = Math.hypot(bx - hx, bz - hz) || 1, dx = (bx - hx) / l, dz = (bz - hz) / l, nx = hx + dx * 0.05, nz = hz + dz * 0.05; let ux = nx - f.ax, uz = nz - f.az; const far = Math.hypot(ux, uz), fwd = g.rate >= 0 ? 1 : -1; if (far < 0.15) { ux = 0; uz = fwd; } else { ux /= far; uz /= far; }
    const al = ux * dx + uz * dz, side = Math.abs(ux * dz - uz * dx) * BREADTH, a0 = Math.min(-back * al, front * al) - side, a1 = Math.max(-back * al, front * al) + side; if (W.read(look, f.ax, f.az, ux, uz, a0 - 0.06, far + a1 + 0.08, f.y, k).steps === 0 && !(this.fit(nx, nz, Math.atan2(dx, dz), look, s, who) && Math.hypot(FIT[0], FIT[1]) > 0.015)) return false;
    // the other foot: where it stands, or where it is going to stand
    let ox = o.ax, oz = o.az, oy = o.y; if (!o.down) { oy = o.y1; if (o.plan) { ox = o.ex; oz = o.ez; } else { ox = g.land[(1 - i) * 4]; oz = (fwd * v * until(g, g.since(1 - i))) / Math.max(0.6, Math.abs(g.rate)) + g.land[(1 - i) * 4 + 1] + 0.05; } } const po = (ox - f.ax) * ux + (oz - f.az) * uz;
    W.read(look, f.ax, f.az, ux, uz, a0 - 0.06, far + a1 + 0.42, f.y, k); const run = g.running, stops = g.rest >= 0, soon = until(g, g.since(i)) / (run ? 2 : 1.7) /* seconds, at the quickest: where will the body be by then? */, late = (fwd * v * soon * this.sx - f.ax) * ux + (fwd * v * soon * this.sz - f.az) * uz + (run ? 0.12 : 0.06), usual = po + Math.max(0.27, v / (run ? 3.1 : 2.6)), want = stops || turns ? far : W.steps < 2 ? far : clamp(late, usual, usual + 0.35) /* whoever has fallen behind takes a longer step */, wide = Math.max(0.3, want - po), most = run ? (v > 2.6 ? 0.56 : 0.42) : 0.27 + clamp(1.5 * (late - usual), 0, 0.15); let best = 1e9, q = far;
    for (let p = Math.max(-0.1, po - 0.12); p <= far + 0.36; p += 0.02) {
      const y = W.at(p + 0.11 * al), d = Math.abs(y - oy) / k, own = Math.abs(y - f.y) / k, cut = W.cut(p + a0 - 0.012, p + a1 + 0.02), high = cut ? W.top(p + a0 - 0.012, p + a1 + 0.02) - y : 0; let none = 0; if (cut) for (const t of SOLE) if (W.at(p + (t * (back + front) - back) * al) < y - 0.035) none++; const less = none / SOLE.length;
      const c = 2.2 * ((p - want) / wide) ** 2 + (high > 0.03 ? 4 + 8 * high : 0) + Math.max(0, less - 0.16) * 2.6 + Math.max(0, d - most) * 14 + Math.max(0, own - 2 * most) * 8; if (c < best) { best = c; q = p; }
    }
    f.ex = f.ax + ux * q; f.ez = f.az + uz * q; f.ed = Math.atan2(dx, dz); f.y1 = f.ye = W.at(q + 0.11 * al); f.t1 = f.sink = 0; const own = i ? -1 : 1; f.gx = own * SET[7]; f.gz = -own * SET[6]; if (this.fit(f.ex, f.ez, f.ed, look, s, who)) { f.ex += FIT[0]; f.ez += FIT[1]; f.y1 = f.ye = FIT[2]; f.sink = FIT[3]; const cs = Math.cos(s.yaw), sn = Math.sin(s.yaw), gx = STEP.uz * cs + STEP.ux * sn, gz = STEP.uz * sn - STEP.ux * cs, q = gx * f.gx + gz * f.gz; if (Math.abs(q) > 0.35) { f.gx = q < 0 ? -gx : gx; f.gz = q < 0 ? -gz : gz; } } this.lay(f, look, s); for (let n = 0, m = 1; n < 3 && (m = this.lacks(i, ox, oz)) > 0.01 && !this.slide(f, Math.min(m, 0.35), look, s); n++) { f.gx *= 0.6; f.gz *= 0.6; }
    const step = Math.abs((f.ex - ox) * ux + (f.ez - oz) * uz), { sx: S, sz: C } = this; f.ahead = stops ? 9 : Math.min(Math.max(0, fwd * ((nx - ox0) * S + (nz - oz0) * C)), 0.9 * g.down * Math.max(0.15, step) - (run ? 0.1 : 0.07)); if (!stops) { const d = (f.ex - f.nx) * S + (f.ez - f.nz) * C - fwd * f.ahead; f.nx += S * d; f.nz += C * d; } f.looks = 1; f.dur = Math.max(0.15, t); this.reach(f, look, s); const on = Math.hypot(SET[4], SET[5]); this.course(i, f, look, s, who, run ? 0.14 : 0, run ? 0.2 : 0.3, t, on > 0.4 ? wrap(Math.atan2(SET[6], SET[7]) - Math.atan2(S, C)) / on : 0); return true;
  }
  /** A foot is led to its own side: not over the middle of the way his body has there, nor right before or behind the other one, which is at ox, oz then. So far (metres along its step) it still has to go for that. */
  private lacks(i: number, ox: number, oz: number): number {
    const f = this.feet[i], o = i ? -1 : 1, S = SET[6], C = SET[7], l = Math.hypot(SET[2] - SET[0], SET[3] - SET[1]) || 1, x = f.ex - SET[0] - (0.05 * (SET[2] - SET[0])) / l, z = f.ez - SET[1] - (0.05 * (SET[3] - SET[1])) / l, gap = Math.abs((f.ex - ox) * S + (f.ez - oz) * C), q = o * (f.gx * C - f.gz * S);
    return q < 0.2 ? 0 : Math.max(-0.02 - o * (x * C - z * S), (0.07 - o * ((f.ex - ox) * C - (f.ez - oz) * S)) * (1 - soft(BESIDE, PASSED, gap))) / q;
  }
  /** Goes there, if the ground is as high as where it was meant to stand. */
  private slide(f: Foot, m: number, look: Look, s: Stand): boolean {
    const { ex, ez, y1, ye, t1 } = f; f.ex += f.gx * m; f.ez += f.gz * m; this.lay(f, look, s); if (Math.abs(f.y1 - y1) < 0.02 + 0.25 * m) return true; f.ex = ex; f.ez = ez; f.y1 = y1; f.ye = ye; f.t1 = t1; return false;
  }
  /** The shoe on the ground where it will stand: how high, and how steep where that is no step. */
  private lay(f: Foot, look: Look, s: Stand): void { const { base } = this, { sink, led } = f, S = Math.sin(f.ed), C = Math.cos(f.ed); this.base = f.y1; f.led = true; f.y1 = f.ye = this.rest(f, f.ex - 0.05 * S, f.ez - 0.05 * C, f.ex + 0.17 * S, f.ez + 0.17 * C, look, s, s.scale); f.t1 = this.slope; f.sink = sink; f.led = led; this.base = base; }
  /** How the foot will stand to the body when it comes down: beside and in front of it, and how much lower. */
  private reach(f: Foot, look: Look, s: Stand): void { const h = look(f.nx, f.nz, f.y1, STEP), b = STEP.y === h ? STEP.ramp : h; f.rx = f.ex - f.nx; f.rz = f.ez - f.nz; f.deep = (b - f.y1) / s.scale; }
  /** Where a foot of somebody who comes to a stand will stay: the feet of the pose, `last` metres further on, and there on the steps (→ f.ex, ez, y1, sink). False when that is not on steps. */
  private end(i: number, g: Gait, last: number, look: Look, s: Stand, who: 'm' | 'f'): boolean {
    const f = this.feet[i], L = g.land; for (let j = 0; j < 2; j++) { AT[j * 3] = g.stand[j * 2] + last * this.sx; AT[j * 3 + 1] = g.stand[j * 2 + 1] + 0.05 + last * this.sz; AT[j * 3 + 2] = Math.atan2(L[j * 4 + 2] - L[j * 4], L[j * 4 + 3] - L[j * 4 + 1]); }
    if (!this.choose(i, look, s, who)) return false; f.ex = AT[i * 3] + FIT[0]; f.ez = AT[i * 3 + 1] + FIT[1]; f.ed = AT[i * 3 + 2]; f.y1 = f.ye = FIT[2]; f.t1 = 0; f.sink = FIT[3]; this.lay(f, look, s); return true;
  }
  /** He stops, and the last step would bring this foot where it stands already. */
  private there(i: number, g: Gait, stop: number, look: Look, s: Stand, who: 'm' | 'f'): boolean {
    const f = this.feet[i], { ex, ez, ed, y1, ye, t1, sink } = f, yes = f.sink > 0 && this.end(i, g, stop, look, s, who) && Math.hypot(f.ex - f.ax, f.ez - f.az) < 0.09; f.ex = ex; f.ez = ez; f.ed = ed; f.y1 = y1; f.ye = ye; f.t1 = t1; f.sink = sink; return yes;
  }
  /** A small step of somebody who stands on stairs, or turns there by `turn`: to where the whole shoe is on a tread. */
  private nudge(i: number, turn: number, look: Look, s: Stand, who: 'm' | 'f'): void {
    const f = this.feet[i], o = i * 3; this.settle(i, look, s, who, turn); f.ex = AT[o] + f.wx; f.ez = AT[o + 1] + f.wz; f.ed = AT[o + 2]; const d = Math.hypot(f.ex - f.ax, f.ez - f.az); this.way.read(look, f.ax, f.az, d > 0.02 ? (f.ex - f.ax) / d : 0, d > 0.02 ? (f.ez - f.az) / d : 1, -0.1, d + 0.24, f.y, s.scale); if (this.way.steps === 0) return;
    if (f.wx || f.wz || FIT[2]) f.y1 = f.ye = FIT[2]; f.sink = FIT[3]; this.lay(f, look, s); f.dur = Math.max(f.dur, 0.34); f.rx = f.ex; f.rz = f.ez; f.deep = (s.y - f.y1) / s.scale; this.course(i, f, look, s, who, 0, 0, f.dur);
  }
  /** From where the foot is now to the place that has been chosen for it: how high it has to be lifted over the edges between. */
  private course(i: number, f: Foot, look: Look, s: Stand, who: 'm' | 'f', flat: number, down: number, t: number, /** How much his way turns, radians a metre. */ arc = 0): void {
    const W = this.way, k = s.scale, flies = f.plan || f.c < 0.5, on = flies ? Math.min(1, 0.4 / (Math.hypot(f.vx, f.vz) * t + 1e-6)) * t : 0; f.cx = f.vx * on; f.cz = f.vz * on; f.cy = flies ? clamp(f.vy * t, -0.3, 0.3) : 0; if (!f.plan) f.y += this.over(i, k); f.plan = f.led = true; f.u = 0; f.y0 = f.y; f.sx = f.ax; f.sz = f.az; f.sd = f.d; f.sp = f.hold > 0.5 ? f.tilt : NOW[i]; f.up = f.y1 > f.y0 + 0.03 ? 1 : f.y1 < f.y0 - 0.03 ? -1 : 0; f.ep = f.up < 0 ? down : flat; f.hump = 0.035; f.draw = f.up ? 0.06 : 0;
    let ux = f.ex - f.sx, uz = f.ez - f.sz; const far = Math.hypot(ux, uz); f.bend = clamp((arc * far * far) / 8, -0.45, 0.45); if (far < 0.02) { ux = Math.sin(f.ed); uz = Math.cos(f.ed); } else { ux /= far; uz /= far; } const al = ux * Math.sin(f.ed) + uz * Math.cos(f.ed), more = f.cx * ux + f.cz * uz; W.read(look, f.sx, f.sz, ux, uz, -0.3, far + 0.3, f.y0, k, f.bend, far);
    const e0 = Math.max(0, this.clear(f, 0, far, al, more, who, k) - f.y0), e1 = Math.max(0, this.clear(f, 1, far, al, more, who, k) - f.y1), roof = Math.max(f.y0, f.y1) + 0.35;   // what the shoe stands in anyway, where it comes from or where it goes to, is no reason to lift it
    for (let j = 1; j < MOMENTS; j++) {
      const u = j / MOMENTS, h = Math.min(roof, this.clear(f, u, far, al, more, who, k) - e0 * (1 - soft(0, 0.5, u)) - e1 * soft(0.5, 1, u)); if (f.up < 0) f.rod[j] = h + 0.034 * Math.min(1, 4 * u, 4 * (1 - u));
      else f.hump = Math.max(f.hump, (h + 0.028 * Math.min(1, 6 * u, 6 * (1 - u)) - f.y0 - (f.y1 - f.y0) * raised(u, f.up) - f.cy * fading(u)) / humped(u, f.up));
    }
    f.hump = Math.min(f.hump, 0.3); if (f.up < 0) bend(f.rod, f.y0, f.cy, f.y1, SETTLES);
  }
  /** How high the lowest place of the shoe has to be at `u` of its way for no other place of it to be in the ground. */
  private clear(f: Foot, u: number, far: number, al: number, more: number, who: 'm' | 'f', k: number): number {
    const [back, front] = SHOE[who], H = 0.1, p = far * gone(u, f.up) - drawn(u, f.up) * f.draw + more * fading(u), t = pitchOf(f, u), sn = Math.sin(t), cs = Math.cos(t); let low = 1e9, need = -1e9; for (const q of SOLE) low = Math.min(low, -H * cs - (q * (back + front) - back) * sn);
    for (const q of SOLE) { const z = q * (back + front) - back; const at = p + (z * cs - H * sn) * al; need = Math.max(need, (f.up < 0 && q === 1 ? Math.max(this.way.at(at - 0.04 * al), this.way.at(at)) /* the toe has to be well past an edge before it may sink */ : this.way.at(at)) - (-H * cs - z * sn - low) * k); } return need;
  }
  /** Where the foot is on its way over the steps. */
  private along(f: Foot, x: number, z: number, yaw: number, dt: number): void {
    const u = f.u, q = gone(u, f.up), dx = f.ex - f.sx, dz = f.ez - f.sz, l = Math.hypot(dx, dz) || 1, r = drawn(u, f.up) * f.draw, c = fading(u), b = 4 * f.bend * q * (1 - q); f.x = f.sx + dx * q - (dx / l) * r - (dz / l) * b + f.cx * c - x; f.z = f.sz + dz * q - (dz / l) * r + (dx / l) * b + f.cz * c - z;
    if (!f.own) { const { sx: S, sz: C } = this, e = f.z * S - f.x * C, m = (Math.abs(e) < 0.05 ? 0 : e - Math.sign(e) * 0.05) * soft(0.05, 0.3, q) * (1 - soft(0.7, 1, q)); f.x += m * C; f.z -= m * S; } /* the more he turns otherwise than it was foreseen, the more it is led beside his body instead */ f.a = wrap(f.sd + wrap(f.ed - f.sd) * soft(0.05, 0.9, u) - yaw); const y = f.y; f.y = f.up < 0 ? onRod(f.rod, u, f.cy, SETTLES) : f.y0 + (f.y1 - f.y0) * raised(u, f.up) + f.hump * humped(u, f.up) + f.cy * c; if (dt > 0) f.vy = (f.y - y) / dt;
  }
  /** What the shoe does about its own long axis: over steps it is not set down with the heel first, but flat, and on the way down with the ball. */
  private pitch(f: Foot, share: number, gait: boolean, dt: number): void {
    if (dt <= 0) return; if (f.plan) { f.hold = Math.min(1, f.hold + dt / 0.09); f.tilt = pitchOf(f, f.u); return; } if (f.hold <= 0) return;
    if (f.down) { f.tilt *= Math.exp(-dt / 0.045); f.hold = Math.min(f.hold, gait ? 1 - soft(0.16, 0.5, share) : Math.max(0, f.hold - dt / 0.25)); } else f.hold = Math.max(0, f.hold - dt / 0.12);
  }
  /** Turns the feet of the pose to the pitch they have of their own. */
  private level(p: Pose, l: Limbs, lean: ArrayLike<number>): void {
    const { D, J } = l.sk; for (let i = 0; i < 2; i++) {
      const f = this.feet[i], g = l.leg[SIDES[i]], a = g.c * 3, b = g.last * 3, d = g.c * 4, jx = J[b] - J[a], jz = J[b + 2] - J[a + 2], jl = Math.hypot(jx, jz) || 1; V[0] = 0; V[1] = 0; V[2] = 1; rotate(D, d, V, V); rotate(BACK, 0, V, V); NOW[i] = Math.atan2(-V[1], Math.hypot(V[0], V[2])); if (f.hold < 0.004) continue;
      const rx = jz / jl, rz = -jx / jl; V[0] = rx; V[1] = 0; V[2] = rz; rotate(D, d, V, V); rotate(BACK, 0, V, V); const y = (Math.atan2(-V[2], V[0]) - Math.atan2(-rz, rx)) / 2, h = f.tilt / 2, sh = Math.sin(h);
      Q1[0] = rx * sh; Q1[1] = 0; Q1[2] = rz * sh; Q1[3] = Math.cos(h); Q[0] = 0; Q[1] = Math.sin(y); Q[2] = 0; Q[3] = Math.cos(y); mul(Q, 0, Q1, 0, Q, 0); mul(lean, 0, Q, 0, Q, 0); l.orient(p, g.c, Q, f.hold); l.sk.solve(p, g.c, g.last);
    }
  }
  /** Moves the whole figure over the ground. */
  private shift(p: Pose, P: Float32Array, x: number, z: number): void { p.root[0] += x; p.root[2] += z; for (let b = 0; b < P.length; b += 3) { P[b] += x; P[b + 2] += z; } }
  /** Somebody who stands moves over his feet when these had to go aside to be on a step. */
  private follow(gait: boolean, w: number, dt: number): void { const [a, b] = this.feet, S = this.sway, e = 1 - Math.exp(-(gait ? 9 : 5) * dt), on = gait || w < 0.5 ? 0 : 0.4; for (let n = 0; n < 2; n++) { S[n] += ((n ? a.wz + b.wz : a.wx + b.wx) * on - S[n]) * e; if (Math.abs(S[n]) < 1e-4) S[n] = 0; } }

  /** How the stride goes with the steps: it is as long as they are deep. And how much lower the hips are. */
  private measure(g: Gait, fwd: number, s: Stand, gait: boolean, dt: number): void {
    let span = 0, any = false, low = 0; const k = s.scale;
    for (let i = 0; i < 2; i++) { const f = this.feet[i], left = until(g, g.since(i)); if (f.plan && gait) { any = true; if (g.rest < 0) span = left > 0.05 && !f.own ? clamp((fwd * (f.ex * this.sx + f.ez * this.sz) - f.ahead) / left, 0.3 * g.stride, 1.35 * g.stride) : this.span; } }
    if (gait && !any && this.feet[0].down && this.feet[1].down) span = this.span; this.span = span;
    for (const f of this.feet) low += f.sink / 2; this.low += (clamp(low / k, 0, 0.16) - this.low) * (1 - Math.exp(-6 * dt)); if (this.low < 1e-4) this.low = 0;
  }

  /** Standing (after a turn by `turn`): how far the foot is from a place where the whole shoe is on one step. */
  private settle(i: number, look: Look, s: Stand, who: 'm' | 'f', turn = 0): void {
    const f = this.feet[i], c = Math.cos(turn), n = Math.sin(turn); for (let j = 0; j < 2; j++) { const x = A[j * 3] - this.sway[0], z = A[j * 3 + 2] - this.sway[1]; AT[j * 3] = x * c + z * n; AT[j * 3 + 1] = z * c - x * n; AT[j * 3 + 2] = YAW[j] + turn; } this.choose(i, look, s, who); f.wx = FIT[0]; f.wz = FIT[1];
  }
  /** Two feet beside each other (`AT`: x, z, direction of each): which step for foot i (→ FIT)? The one for which both have to move the least; both on the same one if that can be, and rather on the one they stand on. */
  private choose(i: number, look: Look, s: Stand, who: 'm' | 'f'): boolean {
    let any = false, best = 1e9, pick = 0; for (let j = 0; j < 4; j++) { const o = (j >> 1) * 3; if (this.fit(AT[o], AT[o + 1], AT[o + 2], look, s, who, UNDER[j & 1])) any = true; MAY.set(FIT, j * 4); } if (!any) { FIT.fill(0); return false; }
    for (let a = i * 2; a < i * 2 + 2; a++) for (let b = 2 - i * 2; b < 4 - i * 2; b++) { let c = 0.6 * Math.abs(MAY[a * 4 + 2] - MAY[b * 4 + 2]); for (const j of [a, b]) { const f = this.feet[j >> 1]; c += Math.hypot(MAY[j * 4], MAY[j * 4 + 1]) - (f.down && Math.abs(MAY[j * 4 + 2] - f.y) < 0.03 ? 0.05 : 0); } if (c < best - 1e-4) { best = c; pick = a; } }
    FIT.set(MAY.subarray(pick * 4, pick * 4 + 4)); return true;
  }
  /** The smallest shift (→ FIT: x, z, the height there, and how far the ramp lies above it) that brings a whole shoe onto the step under one of its points, `at` metres in front of the ankle: clear of the riser of the next one, and not much over its edge. False where there are no steps. */
  private fit(x: number, z: number, d: number, look: Look, s: Stand, who: 'm' | 'f', at = 0.11): boolean {
    const fx = Math.sin(d), fz = Math.cos(d), k = s.scale, [back, front] = SHOE[who], bx = x + fx * at, bz = z + fz * at; FIT[0] = FIT[1] = FIT[3] = 0; const h = (FIT[2] = look(bx, bz, this.base, STEP)); if (!(STEP.y === h)) return false; FIT[3] = Math.max(0, STEP.ramp - h);
    const cs = Math.cos(s.yaw), sn = Math.sin(s.yaw), ux = STEP.ux * cs - STEP.uz * sn, uz = STEP.ux * sn + STEP.uz * cs, al = fx * ux + fz * uz, across = Math.abs(fx * uz - fz * ux), e = (((back + front) / 2) * Math.abs(al) + BREADTH * across) * k, c = al * ((front - back) / 2 - at) * k; const below = STEP.below, next = STEP.above; let above = next;
    if (above < e + 0.3 && look(bx + (ux * (above + 0.03)) / k, bz + (uz * (above + 0.03)) / k, h) < h + 0.04) above = 9;   // the last one, level with what follows
    const lo = e - below - 0.03, hi = above - e - 0.02, to = lo <= hi ? clamp(c, lo, hi) : hi, q = clamp(to - c, -0.24, 0.24) / k; FIT[0] = ux * q; FIT[1] = uz * q; if (below < 5) FIT[3] *= clamp((below + q * k) / Math.max(0.05, below), 0, 3); return true;
  }
}
type Look = (x: number, z: number, y?: number, step?: Tread) => number;
const FIT = new Float32Array(4), MAY = new Float32Array(16), AT = new Float32Array(6), SET = new Float32Array(8), UNDER = [0.11, -0.02], NOW = new Float32Array(2), STEP: Tread = { ux: 0, uz: 0, below: 0, above: 0, y: NaN, ramp: 0 };
/** Share of a stride until a foot comes down next that is at `q` of its own; whoever walks backwards goes through it from its end. */
const until = (g: Gait, q: number): number => (g.rate >= 0 ? 1 - q : q < g.down ? q + 1 - g.down : q - g.down);
/** Share of the way a foot has gone over steps at `u` of its time, share of the height, and the arc on top. Going down is going up seen backwards. */
const upward = (u: number): number => soft(0.06, 0.97, u), climb = (u: number): number => soft(0, 0.66, u), arch = (u: number): number => Math.sin(Math.PI * u * (1.5 - 0.5 * u));
const gone = (u: number, up: number): number => (up > 0 ? upward(u) : up < 0 ? 1 - upward(1 - u) : soft(0.02, 0.96, u)), raised = (u: number, up: number): number => (up > 0 ? climb(u) : up < 0 ? 1 - climb(1 - u) : soft(0.2, 0.8, u)), humped = (u: number, up: number): number => (up > 0 ? arch(u) : up < 0 ? arch(1 - u) : Math.sin(Math.PI * u)), fading = (u: number): number => u * (1 - u) * (1 - u), drawn = (u: number, up: number): number => (up > 0 ? Math.sin(Math.PI * Math.min(1, u / 0.5)) : up < 0 ? -Math.sin(Math.PI * Math.min(1, (1 - u) / 0.5)) : 0);
/** Down over steps a foot is led like an elastic rod: from y0, with the slope s0, over all the heights in Y that it has to clear, to y1 with the slope s1, and not higher than that takes. Into Y goes how high it is at every moment. */
const NEED = new Float64Array(MOMENTS + 1), /** It is still sinking a little when it comes down, metres per way. */ SETTLES = -0.12;
function bend(Y: Float64Array, y0: number, s0: number, y1: number, s1: number): void {
  const n = MOMENTS; NEED.set(Y); Y[0] = y0; Y[n] = y1; for (let i = 1; i < n; i++) { const u = i / n, v = 1 - u; Y[i] = Math.max(NEED[i], y0 * (1 + 2 * u) * v * v + y1 * u * u * (3 - 2 * u) + s0 * u * v * v - s1 * u * u * v); }
  for (let r = 0; r < 80; r++) { let far = 0; for (let j = 1; j < n; j++) { const i = r & 1 ? n - j : j, a = i > 1 ? Y[i - 2] : Y[1] - (2 * s0) / n, b = i < n - 1 ? Y[i + 2] : Y[n - 1] + (2 * s1) / n, y = Math.max(NEED[i], Y[i] + 1.5 * ((4 * (Y[i - 1] + Y[i + 1]) - a - b) / 6 - Y[i])); far = Math.max(far, Math.abs(y - Y[i])); Y[i] = y; } if (far < 1e-4) return; }
}
function onRod(Y: Float64Array, u: number, s0: number, s1: number): number {
  const n = MOMENTS, q = Math.min(n - 1e-6, u * n), i = Math.floor(q), t = q - i, a = i > 0 ? Y[i - 1] : Y[1] - (2 * s0) / n, b = Y[i], c = Y[i + 1], d = i + 2 <= n ? Y[i + 2] : Y[n - 1] + (2 * s1) / n; return b + 0.5 * t * (c - a + t * (2 * a - 5 * b + 4 * c - d + t * (3 * (b - c) + d - a)));
}
/** The pitch of the shoe on its way over steps, heel up. */
const pitchOf = (f: Foot, u: number): number => (f.up >= 0 ? f.sp * (1 - soft(0, 0.5, u)) - 0.07 * Math.sin(Math.PI * clamp((u - 0.35) / 0.65, 0, 1)) + f.ep * soft(0.6, 1, u) : f.sp + (f.ep - f.sp) * soft(0, 0.6, u));   // on the way down the heel stays up
