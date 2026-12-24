import { mul, rotate, type Limbs, type Side } from './limbs.ts';
import type { Pose } from './pose.ts';
import type { Gait } from './gait.ts';

const clamp = (x: number, a: number, b: number) => (x < a ? a : x > b ? b : x), soft = (a: number, b: number, x: number) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }, wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));
/** Where a body stands: feet, direction (0 = +Z, left positive), size. */
export interface Stand { x: number; y: number; z: number; yaw: number; scale: number }
/** Height of whatever one can stand on at x, z, searched from a little above y. */
export type Ground = (x: number, z: number, y: number) => number;
/** How the body has gone on since the last call: its turn to the left, and where the old place lies now, in its own frame. */
export interface Moved { yaw: number; x: number; z: number }
const SIDES: Side[] = ['left', 'right'], V = new Float32Array(3), Q = new Float32Array(4), Q1 = new Float32Array(4), TOE = new Float32Array(4), A = new Float32Array(6), HEEL = new Float32Array(6), BALL = new Float32Array(6), TIP = new Float32Array(6), LOW = new Float32Array(2), TO = new Float32Array(6), YAW = new Float32Array(2), ROLL = new Float32Array(2), PITCH = new Float32Array(2), BACK = new Float32Array(4);
const LINE = new Float32Array(17);
/** How far a foot may be from where the movement has it, metres, before it slides after all; and how far off one stands without setting a foot right: metres, radians. */
const FAR = 0.3, OFF = 0.1, TWIST = 0.36;

class Foot {
  /** On the ground, or on its way; with a step of its own, not with one of the gait; lifted before the gait would have done it. */ down = true; own = false; early = false; /** How much of its way it has done, 0 … 1; phase or seconds still to go. */ u = 1; left = 0; dur = 0.3; /** Seconds on the ground. */ still = 9;
  /** Shift and turn against the movement: now, and when it left the ground. */ x = 0; z = 0; a = 0; x0 = 0; z0 = 0; a0 = 0; /** Where it should land, eased. */ tx = 0; tz = 0; ta = 0; /** Added to that: beside the edge of a step. */ aside = 0;
  /** Heel, ball and direction as they were shown last, in the frame of the body. */ hx = 0; hz = 0; bx = 0; bz = 0; d = 0; /** … and the tip of the shoe. */ px = 0; pz = 0; /** Seconds in the air. */ air = 0;
  /** Height and slope of the ground that carries it: now, when it left it, where it will land. */ y = 0; t = 0; y0 = 0; t0 = 0; y1 = 0; t1 = 0; looks = 0; /** Metres the heel had to go when it left the ground, and the share of them that is done. */ way = 0; p = 0; /** The height it is led to: `y1`, eased, because a later look may find another tread. */ ye = 0; /** How much the sole is held to the ground, and how far the heel is raised because the leg ends; how much the leg lacks. */ c = 1; roll = 0; lack = 0;
}

/**
 * Feet that stay where they are put.  A foot on the ground keeps its place in the world while the body goes on above it, whatever the speed or the turn; a swinging one is led to where the body
 * will need it.  Somebody who turns on the spot, or has come to a stand with his feet apart, sets them right with small steps.  Soles lie on slopes and on the treads of stairs, and the hips
 * come down as far as the legs need it.  Everything happens in the frame of the body, so it also works in a moving bus.
 */
export class Feet {
  private feet = [new Foot(), new Foot()]; private drop = 0; private w = 1; private fresh = true; private calm = 0; /** Called when a foot has made a step of its own. */ stepped: ((left: boolean) => void) | null = null;
  /** Height about which the ground of a foot is looked for: his own, or on a flight that of the tread where he will be. */ private base = 0; /** Metres the foot that carries him lies behind where the stride has it: he has gained speed since he set it down, and takes the next steps a little quicker. */ lag = 0;
  reset(): void { this.fresh = true; }
  /** He sits down or gets on a bicycle: what has been done for the feet is in the pose that fades out, at its place in the world. */
  leave(): void { this.fresh = true; this.w = 0; this.drop = 0; }
  /** He comes down: from this moment on his feet carry him, where they are. */
  touch(): void { this.fresh = true; this.w = 1; }
  /** The foot that is further behind: with it he should begin to walk. */
  get behind(): boolean { const [l, r] = this.feet; return l.hz < r.hz - 0.02 ? true : r.hz < l.hz - 0.02 ? false : l.still > r.still; }

  /** `p` has been solved into `l.sk`; `lean`: a turn of the whole body about the ground under it that is already in it. `turn`: radians per second to the left. `stop`: metres until he stands. */
  apply(p: Pose, l: Limbs, s: Stand, ground: Ground | null, on: boolean, g: Gait, m: Moved, turn: number, speed: number, stop: number, lean: ArrayLike<number>, dt: number): void {
    this.w += ((on ? 1 : 0) - this.w) * (1 - Math.exp(-(on ? 14 : 18) * dt)); if (!on && this.w < 0.01) { this.w = 0; this.fresh = true; this.drop = 0; return; } const w = this.w;
    const { P, D, J } = l.sk, cs = Math.cos(s.yaw) * s.scale, sn = Math.sin(s.yaw) * s.scale, k = s.scale, F = this.feet; BACK[0] = -lean[0]; BACK[1] = -lean[1]; BACK[2] = -lean[2]; BACK[3] = lean[3];
    const look = (x: number, z: number): number => (ground ? ground(s.x + cs * x + sn * z, s.z - sn * x + cs * z, this.base + 0.55) : s.y); this.base = s.y;
    // --- where the movement has the feet, upright ---
    for (let i = 0; i < 2; i++) {
      const f = l.leg[SIDES[i]], a = f.c * 3, b = f.last * 3, o = i * 3; V[0] = P[a]; V[1] = P[a + 1]; V[2] = P[a + 2]; rotate(BACK, 0, V, V); A[o] = V[0]; A[o + 1] = V[1]; A[o + 2] = V[2];
      V[0] = 0; V[1] = -J[a + 1]; V[2] = -0.05; rotate(D, f.c * 4, V, V); for (let n = 0; n < 3; n++) V[n] += P[a + n]; rotate(BACK, 0, V, V); HEEL[o] = V[0]; HEEL[o + 1] = V[1]; HEEL[o + 2] = V[2];
      V[0] = 0; V[1] = -J[b + 1]; V[2] = 0.03; rotate(D, f.last * 4, V, V); for (let n = 0; n < 3; n++) V[n] += P[b + n]; rotate(BACK, 0, V, V); BALL[o] = V[0]; BALL[o + 1] = V[1]; BALL[o + 2] = V[2]; V[0] = 0; V[1] = 0.007 - J[b + 1]; V[2] = 0.066; rotate(D, f.last * 4, V, V); for (let n = 0; n < 3; n++) V[n] += P[b + n]; rotate(BACK, 0, V, V); TIP[o] = V[0]; TIP[o + 1] = V[1]; TIP[o + 2] = V[2]; LOW[i] = Math.min(HEEL[o + 1], BALL[o + 1], V[1]);
      const jx = J[b] - J[a], jz = J[b + 2] - J[a + 2], jl = Math.hypot(jx, jz) || 1; V[0] = jz / jl; V[1] = 0; V[2] = -jx / jl; rotate(D, f.c * 4, V, V); rotate(BACK, 0, V, V); YAW[i] = Math.atan2(-V[2], V[0]);   // from the axis about which the foot rolls: it stays level however steep the sole stands
    }
    if (this.fresh) { this.fresh = false; this.drop = 0; for (let i = 0; i < 2; i++) { const f = F[i], o = i * 3; f.dur = 0.2; f.x = f.z = f.a = f.x0 = f.z0 = f.a0 = f.aside = f.roll = f.way = f.p = f.air = 0; f.still = 9; f.looks = 0; f.y = f.y0 = f.y1 = f.ye = this.rest(f, HEEL[o], HEEL[o + 2], BALL[o], BALL[o + 2], look, s, k); f.t = f.t0 = f.t1 = this.slope; f.down = g.on && on ? g.since(i) < g.down : LOW[i] - (f.y - s.y) / k < 0.05; f.own = !f.down && !g.on; f.u = f.down ? 1 : 0; f.left = 1 - g.since(i); f.c = f.down ? 1 : 0; f.hx = HEEL[o]; f.hz = HEEL[o + 2]; f.bx = BALL[o]; f.bz = BALL[o + 2]; f.px = TIP[o]; f.pz = TIP[o + 2]; f.d = YAW[i]; } }

    // --- one foot after the other: planted or on its way ---
    const gait = g.on, rate = Math.max(Math.abs(g.rate), 0.6), fwd = g.rate >= 0 ? 1 : -1; let need = 0, off = 0, far = -1, lag = 0; const c = Math.cos(m.yaw), n = Math.sin(m.yaw);
    for (let i = 0; i < 2; i++) {
      const f = F[i], o = i * 3, q = g.since(i), stance = q < g.down, ahead = fwd > 0 ? 1 - q : q - g.down, go = g.rest >= 0 ? Math.min(ahead, g.rest) : ahead; f.still += dt; if (!ground) { f.y = f.y0 = f.y1 = f.ye = s.y; f.t = f.t0 = f.t1 = 0; }   // nothing known about the ground: it is where the body stands
      if (!stance || !gait) f.early = false; if (gait && dt > 0) {
        if (f.down && f.still > 0.08 && ((!stance && ahead > 0.09 * rate) /* else he would have to be down again at once */ || (q > 0.35 * g.down && (f.lack > 0.055 || Math.abs(f.a) > 0.95) && (F[1 - i].down || F[1 - i].u > 0.55)))) { f.down = f.own = false; f.early = stance; this.lift(f); f.left = go; }
        else if (!f.down && !f.own && stance && !f.early) this.land(f);
      } else if (!gait && !f.down && !f.own) { if (f.u > 0.9) this.land(f); f.own = !f.down; f.x0 = f.x; f.z0 = f.z; f.a0 = f.a; f.y0 = f.y; f.t0 = f.t; f.u = 0; f.dur = 0.18; f.looks = 0; }
      if (f.down) {   // the point that touches the ground stays where it is
        const hx = f.hx * c + f.hz * n + m.x, hz = -f.hx * n + f.hz * c + m.z, bx = f.bx * c + f.bz * n + m.x, bz = -f.bx * n + f.bz * c + m.z; f.a = clamp(wrap(f.d + m.yaw - YAW[i]), -1, 1); const ca = Math.cos(f.a), sa = Math.sin(f.a), ux = HEEL[o] - A[o], uz = HEEL[o + 2] - A[o + 2], vx = BALL[o] - A[o], vz = BALL[o + 2] - A[o + 2], wx = TIP[o] - A[o], wz = TIP[o + 2] - A[o + 2], px = f.px * c + f.pz * n + m.x, pz = -f.px * n + f.pz * c + m.z, b = soft(-0.012, 0.012, HEEL[o + 1] - BALL[o + 1]), b2 = b * soft(-0.003, 0.006, BALL[o + 1] - TIP[o + 1]);
        f.x = (hx - (A[o] + ux * ca + uz * sa)) * (1 - b) + (bx - (A[o] + vx * ca + vz * sa)) * (b - b2) + (px - (A[o] + wx * ca + wz * sa)) * b2; f.z = (hz - (A[o + 2] - ux * sa + uz * ca)) * (1 - b) + (bz - (A[o + 2] - vx * sa + vz * ca)) * (b - b2) + (pz - (A[o + 2] - wx * sa + wz * ca)) * b2; const d = Math.hypot(f.x, f.z), most = FAR + (gait ? 0.1 : 0); if (d > most) { f.x *= most / d; f.z *= most / d; }
      } else {
        let tx = 0, tz = 0, ta = 0, e: number;
        if (f.own) { f.u = Math.min(1, f.u + dt / f.dur); e = soft(0.05, 0.95, f.u); ta = gait ? 0 : clamp(turn * 0.12, -0.5, 0.5); if (f.looks === 0) this.foresee(f, HEEL[o], HEEL[o + 2], BALL[o], BALL[o + 2], look, s, k); }
        else {   // to where he will be in the middle of the time on this foot
          const was = Math.min(f.left, go + Math.abs(g.rate) * dt); f.left = go; /* when he makes up his mind to stop, the rest of the way gets shorter at once: that is no progress */ f.u = go <= 1e-4 || was <= 1e-4 ? 1 : Math.min(1, 1 - (1 - f.u) * Math.min(1, go / was)); e = soft(0, 0.92, f.u);
          const h = (0.5 * g.down) / rate, full = 0.5 * g.down * g.stride, most = speed < 1.2 ? 0.9 : 0.6, th = clamp(turn * h, -most, most), t1 = go / rate; ta = th; const L = g.land, X = L[i * 4], Z = L[i * 4 + 1] - full, ct = Math.cos(th), st = Math.sin(th); if (fwd > 0) { tx = (full * th) / 2 + X * ct + Z * st - X; tz = (-full * th * th) / 6 - X * st + Z * ct - Z; if (g.rest >= 0) { const end = Math.max(0, stop - speed * t1 * 0.7) + g.stand[i * 2 + 1] - L[i * 4 + 1]; tz = ahead > g.rest ? 0 : clamp(end, -0.75 * full, 0); tx = ahead > g.rest ? 0 : g.stand[i * 2] - X; } const x1 = X + tx; tx += i ? Math.min(0, 0.02 - x1) : Math.max(0, -0.02 - x1); }
          if (ground && (f.looks === 0 || (f.looks === 1 && f.u > 0.5) || (f.looks === 2 && f.u > 0.82))) { const go1 = fwd * speed * t1 / k, w1 = turn * t1, cw = Math.cos(w1), sw = Math.sin(w1), ox = go1 * w1 * 0.5, px = L[i * 4] + tx, pz = L[i * 4 + 1] + tz, qx = L[i * 4 + 2] + tx, qz = L[i * 4 + 3] + tz; this.foresee(f, ox + px * cw + pz * sw, go1 - px * sw + pz * cw, ox + qx * cw + qz * sw, go1 - qx * sw + qz * cw, look, s, k); }
          tz += f.aside; const left = (fwd * speed * t1) / k + L[i * 4 + 1] + tz - HEEL[o + 2] - f.z; if (f.way === 0) f.way = Math.max(0.2, left); f.p = Math.max(f.p, clamp(1 - left / f.way, 0, 1));
        }
        if (f.u < 0.12) { f.tx = tx; f.tz = tz; f.ta = ta; } else { const q = 1 - Math.exp(-18 * dt), m = 2 * dt; f.tx += clamp((tx - f.tx) * q, -m, m); f.tz += clamp((tz - f.tz) * q, -m, m); f.ta += clamp(wrap(ta - f.ta) * q, -3 * m, 3 * m); } tx = f.tx; tz = f.tz; ta = f.ta;
        f.air += dt; let ea = e; if (!f.own) { const q = 1 - Math.exp(-f.air / 0.05); ea = 1 - (1 - e) * (1 - Math.min(1, 0.2 / (Math.abs(f.a0) + 1e-4)) * q); e = 1 - (1 - e) * (1 - Math.min(1, 0.05 / (Math.hypot(f.x0, f.z0) + 1e-4)) * q); }   // a few centimetres and degrees are made up at once
        f.x = f.x0 + (tx - f.x0) * e; f.z = f.z0 + (tz - f.z0) * e; f.a = f.a0 + wrap(ta - f.a0) * ea; f.ye += clamp((f.y1 - f.ye) * (1 - Math.exp(-18 * dt)), -2.5 * dt, 2.5 * dt); const high = f.own ? 0 : clamp(f.ye - f.y0 - 0.05, 0, 0.3); if (high > 0) f.z -= Math.min(0.09, high * 0.4) * Math.sin(Math.PI * Math.min(1, f.u / 0.75)); const up = f.ye > f.y0 ? soft(0, 0.6 - Math.min(0.2, high), f.u) : soft(0.3, 1, f.u); f.y = f.y0 + (f.ye - f.y0) * up; const flight = f.own || fwd < 0 ? 0 : soft(0.3, 0.45, f.ye - f.y0); if (flight > 0) f.y += (f.y0 + (f.ye - f.y0) * f.p + 0.13 * soft(0, 0.14, f.p) * (1 - soft(0.8, 1, f.p)) - f.y) * flight; /* over several treads at once the foot goes along the flight */ f.t = f.t0 + (f.t1 - f.t0) * soft(0.1, 0.8, f.u); if (f.own && f.u >= 1) { const d = Math.hypot(f.x0, f.z0), a = Math.abs(f.a0); this.land(f); if ((d > 0.07 || a > 0.3) && this.stepped) this.stepped(i === 0); }
      }
      const ca = Math.cos(f.a), sa = Math.sin(f.a), ux = HEEL[o] - A[o], uz = HEEL[o + 2] - A[o + 2], vx = BALL[o] - A[o], vz = BALL[o + 2] - A[o + 2], wx = TIP[o] - A[o], wz = TIP[o + 2] - A[o + 2]; f.px = A[o] + f.x + wx * ca + wz * sa; f.pz = A[o + 2] + f.z - wx * sa + wz * ca; f.hx = A[o] + f.x + ux * ca + uz * sa; f.hz = A[o + 2] + f.z - ux * sa + uz * ca; f.bx = A[o] + f.x + vx * ca + vz * sa; f.bz = A[o + 2] + f.z - vx * sa + vz * ca; f.d = YAW[i] + f.a;
      f.c += clamp((f.down ? 1 : 0) - f.c, -dt / 0.08, dt / 0.06); if (f.down && ground && dt > 0 && (f.looks === 0 || f.still > f.looks * 0.4)) { f.looks++; f.y1 = this.rest(f, f.hx, f.hz, f.bx, f.bz, look, s, k); f.t1 = this.slope; } if (f.down && dt > 0) { const e = 1 - Math.exp(-22 * dt); f.y += (f.y1 - f.y) * e; f.t += (f.t1 - f.t) * e; }
      if (f.down && gait && q > 0.1) lag = Math.max(lag, -fwd * f.z); if (f.down && !gait) { const v = Math.max(Math.hypot(f.x, f.z) / OFF, Math.abs(f.a) / TWIST); if (v > off) { off = v; far = i; } }
    }
    this.lag = lag;
    // --- standing: small steps set the feet right ---
    this.calm = gait || Math.abs(turn) > 0.25 ? 0 : this.calm + dt; if (!gait && dt > 0 && far >= 0 && F[1 - far].down && F[1 - far].still > 0.04 && (off > 1 || (off > 0.55 && this.calm > 0.35))) { const f = F[far]; f.down = false; f.own = true; f.dur = clamp(0.33 - 0.035 * Math.abs(turn), 0.17, 0.33); this.lift(f); }

    // --- targets for the ankles, and how far the hips have to come down for them ---
    for (let i = 0; i < 2; i++) {
      const f = F[i], o = i * 3, lg = l.leg[SIDES[i]], h = lg.a * 3, arc = f.own && !f.down ? Math.sin(Math.PI * f.u) : 0, tip = f.own && !f.down ? Math.sin(Math.PI * Math.min(1, f.u * 1.5)) * -0.24 * Math.min(1, (Math.hypot(f.x0, f.z0) + Math.abs(f.a0) * 0.2) * 9) : 0, rise = clamp((f.y - s.y) / k, -0.55, 0.45), hop = arc * 0.045 * Math.min(1, (Math.hypot(f.x0, f.z0) + Math.abs(f.a0) * 0.2) * 9); PITCH[i] = tip;
      V[0] = A[o]; V[1] = A[o + 1]; V[2] = A[o + 2]; rotate(lean, 0, V, V); const c = Math.max(f.c, f.own ? 1 : 0), dip = (V[1] - A[o + 1]) * (1 - c) + LOW[i], vy = rise + hop + (f.down ? -dip * f.c : 0.03 * Math.log(1 + Math.exp(-dip / 0.03 * 3)) / 3); TO[o] = V[0] + (A[o] - V[0]) * c + f.x * w; TO[o + 1] = V[1] + (A[o + 1] - V[1]) * c + vy * w; TO[o + 2] = V[2] + (A[o + 2] - V[2]) * c + f.z * w; ROLL[i] = 0;
      const near = f.down ? 1 : soft(0.72, 1, f.u), len = (this.thigh[i] ||= Math.hypot(J[lg.b * 3] - J[h], J[lg.b * 3 + 1] - J[h + 1], J[lg.b * 3 + 2] - J[h + 2]) + Math.hypot(J[lg.c * 3] - J[lg.b * 3], J[lg.c * 3 + 1] - J[lg.b * 3 + 1], J[lg.c * 3 + 2] - J[lg.b * 3 + 2])) * 0.9975, dx = TO[o] - P[h], dz = TO[o + 2] - P[h + 2], r2 = dx * dx + dz * dz; let lack = P[h + 1] - TO[o + 1] - Math.sqrt(Math.max(0.04, len * len - r2));
      f.roll += ((f.down && lack > 0 ? Math.min(0.55, lack / 0.12) * soft(0.02, 0.18, -dz) : 0) - f.roll) * (1 - Math.exp(-(f.down ? 18 : 40) * dt)); if (f.roll > 0.004) { ROLL[i] = f.roll; lack -= 0.125 * Math.sin(f.roll); } f.lack = f.down ? lack : 0;   // the heel comes up before the hips go down
      if (on) need = Math.max(need, Math.min(0.16, Math.max(0, lack)) * near);
    }
    if (dt > 0) this.drop += (need - this.drop) * (1 - Math.exp(-(need > this.drop ? 32 : 9) * dt)); const drop = this.drop * w; if (drop > 0.0005) { p.root[1] -= drop; for (let b = 1; b < P.length; b += 3) P[b] -= drop; }

    // --- and the legs go there ---
    for (let i = 0; i < 2; i++) {
      const f = F[i], o = i * 3, lg = l.leg[SIDES[i]], a = lg.c * 3, d = lg.c * 4, e = lg.last * 4; if (drop < 0.0005 && Math.abs(TO[o] - P[a]) + Math.abs(TO[o + 1] - P[a + 1]) + Math.abs(TO[o + 2] - P[a + 2]) < 0.002 && Math.abs(f.a) < 0.005 && Math.abs(f.t) < 0.004 && ROLL[i] === 0 && PITCH[i] === 0) continue;
      const level = Math.max(f.c, f.own ? 1 : 0) * w, half = (f.t * (0.3 + 0.7 * f.c) * w) / 2, ha = (f.a * w) / 2; for (let n = 0; n < 4; n++) Q[n] = D[d + n]; if (level > 0.01) { Q1[0] = BACK[0] * level; Q1[1] = BACK[1] * level; Q1[2] = BACK[2] * level; Q1[3] = Math.sqrt(1 - Q1[0] ** 2 - Q1[1] ** 2 - Q1[2] ** 2); mul(Q1, 0, Q, 0, Q, 0); }
      Q1[0] = 0; Q1[1] = Math.sin(ha); Q1[2] = 0; Q1[3] = Math.cos(ha); mul(Q1, 0, Q, 0, Q, 0); Q1[0] = Math.sin(half); Q1[1] = 0; Q1[2] = 0; Q1[3] = Math.cos(half); mul(Q1, 0, Q, 0, Q, 0);
      const roll = ROLL[i] * w, tip = PITCH[i] * w; let x = TO[o], y = TO[o + 1], z = TO[o + 2];
      if (roll > 0.002 || tip) {   // about the ball of the foot; the toes stay on the ground
        const r = roll - tip, th = YAW[i] + f.a, ax = Math.cos(th), az = -Math.sin(th), sr = Math.sin(r / 2), cr = Math.cos(r / 2); if (roll > 0.002) mul(Q, 0, p.q, e, TOE, 0); Q1[0] = ax * sr; Q1[1] = 0; Q1[2] = az * sr; Q1[3] = cr; mul(Q1, 0, Q, 0, Q, 0);
        if (roll > 0.002) { V[0] = x - (f.bx * w + (1 - w) * BALL[o]); V[1] = y - 0.012 - (f.y - s.y) / k; V[2] = z - (f.bz * w + (1 - w) * BALL[o + 2]); rotate(Q1, 0, V, V); x = f.bx * w + (1 - w) * BALL[o] + V[0]; y = 0.012 + (f.y - s.y) / k + V[1]; z = f.bz * w + (1 - w) * BALL[o + 2] + V[2]; }
      }
      l.step(p, SIDES[i], x, y, z); l.orient(p, lg.c, Q); l.sk.solve(p, lg.c, lg.last); if (roll > 0.002) { l.orient(p, lg.last, TOE); l.sk.solve(p, lg.last, lg.last); }
    }
  }
  private thigh = [0, 0]; private slope = 0;
  private lift(f: Foot): void { f.way = f.p = 0; f.x0 = f.x; f.z0 = f.z; f.a0 = f.a; f.y0 = f.y; f.t0 = f.t; f.u = 0; f.aside = 0; f.looks = 0; f.air = 0; }
  private land(f: Foot): void { f.down = true; f.own = false; f.u = 1; f.still = 0; f.looks = 0; }
  /** The ground a foot lies on, from heel to ball: how high (also `slope`, radians, falling forward). */
  private rest(f: Foot, hx: number, hz: number, bx: number, bz: number, look: (x: number, z: number) => number, s: Stand, k: number): number {
    const a = look(hx, hz), b = look(bx, bz), run = Math.max(0.08, Math.hypot(bx - hx, bz - hz)) * k, lo = this.base - 0.55, hi = this.base + 0.45; this.slope = 0; let y: number; if (Math.abs(a - b) > 0.07 + run * 0.35) y = Math.max(a, b) > hi ? Math.min(a, b) : Math.max(a, b); else { this.slope = clamp(Math.atan2(a - b, run), -0.55, 0.55); y = a + (b - a) * 0.3; } return clamp(y, lo, hi);
  }
  /**
   * Looks at the ground where a foot will land. If an edge is there he sets it a little shorter or longer: the ball on the tread, the toes not in the riser of the next step, the heel not in that of the last one.
   */
  private foresee(f: Foot, hx: number, hz: number, bx: number, bz: number, look: (x: number, z: number) => number, s: Stand, k: number): void {
    const first = f.looks++ === 0; if (first) f.aside = 0;
    const far = Math.hypot(hx, hz) * k, n = Math.min(6, Math.ceil(far / 0.28)); for (let i = 1; i <= n; i++) this.base = clamp(look((hx * i) / n, (hz * i) / n), s.y - 0.2 - (0.8 * far * i) / n, s.y + 0.2 + (0.8 * far * i) / n);   // a tread further up a flight lies higher than one can see from here
    const l = Math.hypot(bx - hx, bz - hz) || 1, ux = (bx - hx) / l, uz = (bz - hz) / l, a = look(hx, hz), b = look(bx, bz), t = look(bx + ux * 0.07, bz + uz * 0.07); let shift = 0;
    if (!f.own && first && Math.max(a, b, t) - Math.min(a, b, t) > 0.07 + (l + 0.07) * k * 0.35) {
      const H = LINE; for (let n = 0; n < H.length; n++) { const d = (n - 5) * 0.04; H[n] = look(hx + ux * d, hz + uz * d); } let best = 1e9; const at = (d: number): number => H[clamp(Math.round(d / 0.04) + 5, 0, H.length - 1)];
      for (let n = -4; n <= 4; n++) { const d = n * 0.04, h0 = at(d - 0.04), h1 = at(d), h2 = at(d + l), h3 = at(d + l + 0.07), y = Math.max(h1, h2), cost = (h0 > y + 0.05 ? 2.5 : 0) + (h3 > y + 0.05 ? 3 : 0) + (h2 < y - 0.05 ? 2 : 0) + (h1 < y - 0.05 ? 0.6 : 0) + (h3 < y - 0.05 ? 0.25 : 0) + Math.abs(d) * 5; if (cost < best) { best = cost; shift = d; } }
      f.aside = shift; hx += ux * shift; hz += uz * shift; bx += ux * shift; bz += uz * shift;
    }
    f.y1 = this.rest(f, hx, hz, bx, bz, look, s, k); f.t1 = this.slope; if (first) f.ye = f.y1; this.base = s.y;
  }
}
