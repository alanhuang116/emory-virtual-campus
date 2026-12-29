import type { LifeData, ModelMeta } from './data.ts';
import type { Herd } from './gpu.ts';
import type { Habitat } from './habitat.ts';
import { clamp, cos, ease1, len2, len3, sin, smooth, wrap } from './num.ts';
import { compile, sample, type Clip } from './clips.ts';
import { C, CHANNELS, SquirrelRig, mix3, type Mat, type Pose } from './rig.ts';
import { Bark } from './trunks.ts';

/** Where the animal is: on the ground, on bark, in the air between the two, or away in the crown of a tree. */
const GROUND = 0, BARK = 1, AIR = 2, AWAY = 3;
/** What it is about to do when the present action ends. */
type Plan = 'live' | 'freeze' | 'flee' | 'hold' | 'return' | 'leave' | 'chase' | 'follow';
const PI = Math.PI, FOOT = [C.LH, C.RH, C.LF, C.RF], TRAIL = 192, TR = 20;
/** Metres: a planted foot steps when the body has moved it this far from where it wants to be. */
const REACH = 0.028;

/** Where to land beside a trunk when another one stands there. */
const ASIDE = [0, 0.5, -0.5, 1];
const F9 = new Float64Array(9), P3 = new Float64Array(3), W3 = new Float64Array(3), TMP = new Float32Array(CHANNELS);

export class Squirrel {
  place = AWAY; plan: Plan = 'live'; /** ground: heading; bark: direction, 0 = up the trunk */ a = 0; x = 0; y = 0; z = 0; h = 0; az = 0; v = 0; readonly bark = new Bark(); /** frame (columns left, up, forward) and origin in the world */ readonly E: Mat = new Float64Array([1, 0, 0, 0, 1, 0, 0, 0, 1]); readonly O = new Float64Array(3);
  scale: number; readonly tone: number; readonly bold: number; fade = 0; private vanish = false;
  clip: Clip; t = 0; q: Pose = new Float32Array(CHANNELS); private base: Pose = new Float32Array(CHANNELS); private off: Pose = new Float32Array(CHANNELS); private offT = 1; private offD = 1;
  private over: Clip | null = null; private overT = 0; private flickIn = 3;
  /** going somewhere: goal in the plane (ground x, z; bark height, azimuth), strides still to make */ private moving = false; private gx = 0; private gz = 0; private left = 0; private phase = 0; private pace = 1; private then: (() => void) | null = null; private swerve = 0; private late = 0;
  private leapT = 0; private leapD = 0; private O0 = new Float64Array(3); private E0: Mat = new Float64Array(9); private O1 = new Float64Array(3); private E1: Mat = new Float64Array(9); private arc = 0; /** How far it lifts its nose in a real jump, and how far it drops it before it lands; 0: only a spring to a trunk or off it. */ private nose = 0; private land: (() => void) | null = null;
  /** seconds until the present action ends */ timer = 0; private tree = -1; private home = -1; private near: number[] = []; private nearT = 0; private calm = 0; private side = 1; private barks = 0; private spin = 0; tired = 0; /** the one it runs from */ private ox = 0; private oz = 0;
  // gaze, tail and feet
  private look = 0; private lookTo = 0; private gy = 0; private gp = 0; private gvy = 0; private gvp = 0; private ty = 0; private tp = 0; private gazeT = 0; private lag = new Float64Array(14); private pa = 0; private pf = 0; private breath = 0; private pant = 0;
  private state = new Uint8Array(4); private lock = new Float64Array(12); private drift = new Float64Array(12); /** where the clip wants the feet */ private aim = new Float64Array(12); private stepT = new Float64Array(4); /** worst slip of a planted foot since the last reading, metres; for the test */ slip = 0; private seen = 0;
  partner: Squirrel | null = null; private trail: Float64Array | null = null; private trailN = 0; private trailT = 0; private trail0 = 0; private delay = 0.3; private rounds = 0;
  /** seconds without any visible change, for the test */ rigid = 0; log = ''; readonly slot: number;

  constructor(private s: Squirrels, readonly id: number, slot: number) { const r = s.hab.rnd; this.slot = slot; this.scale = 0.94 + 0.12 * r(); this.tone = 0.64 + 0.20 * r(); this.bold = 0.78 + 0.5 * r(); this.clip = s.clips.stand; this.side = r() < 0.5 ? -1 : 1; this.breath = r() * 9; }

  /** One line about its mind, for the test page. */
  state4test(): string { return `${this.plan} ${this.clip.name} place ${this.place}${this.moving ? ' moving' : ''} left ${this.left} timer ${this.timer > 1e6 ? 'open' : this.timer.toFixed(0)}`; }

  // ---- playing clips ---------------------------------------------------------------------------------------------------
  play(name: string, fade = 0.18, t = 0): void { const c = this.s.clips[name]; if (c === this.clip && c.loop) return; sample(c, t, TMP); for (let i = 0; i < CHANNELS; i++) this.off[i] = this.base[i] - TMP[i]; this.offT = 0; this.offD = fade; this.clip = c; this.t = t; }
  private act(name: string, seconds: number, fade = 0.18): void { this.moving = this.races = false; this.v = 0; const c = this.s.clips[name]; this.play(name, fade, c.loop ? this.s.hab.rnd() * c.dur : 0); this.timer = c.loop ? seconds : c.dur; }
  flick(name: 'flick' | 'bark' = 'flick'): void { this.over = this.s.clips[name]; this.overT = 0; }

  // ---- on loan ---------------------------------------------------------------------------------------------------------
  /** A game has borrowed it (src/play/games/squirrel.ts): the game says where to and in what mood, and how a squirrel does that, the animal knows by itself. Meanwhile it fears nobody, minds neither the weather nor how far away anybody is, and thinks and moves in every frame. */
  lent = false; /** It runs on and on, by what it was told last: heading, m/s. */ private races = false; private to = 0; private rush = 0; /** How far it leans into the curve, to its left; how fast it turns, both smoothed. */ private lean = 0; /** What comes when it is on the bark. */ private aloft: (() => void) | null = null; /** An edge or a step was in its way. */ stopped = false;
  /** It has done what it was told. */
  get idle(): boolean { return !this.moving && this.place !== AIR && this.timer <= 0; }
  get running(): boolean { return this.moving; }
  get leaping(): boolean { return this.place === AIR; }
  borrow(): void { this.unpair(); this.lent = true; this.vanish = false; this.trek = this.barks = this.lookTo = 0; this.aloft = null; this.plan = this.place === BARK ? 'hold' : 'live'; if (!this.moving) this.timer = Math.min(this.timer, 0.6); else if (this.place === GROUND && this.tree >= 0) { this.tree = -1; this.act('alert', 0.9, 0.12); } /* it was on its way up a tree */ }
  /** Its own life goes on where it is. */
  giveBack(): void { if (!this.lent) return; this.lent = false; this.aloft = null; this.calm = 0; this.tree = this.place === BARK ? this.bark.id : -1; if (this.place === GROUND) { this.plan = 'live'; this.act('crouch', 0.4); } else if (this.place === BARK && !this.moving) { this.plan = 'hold'; this.timer = 1.5; } }
  /** One of its ways to be where it is, for so many seconds; and how much it minds the visitor, 0 … 1. */
  does(name: string, seconds: number, fade?: number): void { this.act(name, seconds, fade); }
  minds(k: number): void { this.lookTo = k; }
  /** A few hops to a place close by. false: something is in the way. */
  hops(x: number, z: number): boolean { return this.hopTo(x, z, 'hop'); }
  /** Off, and on without an end: to be told anew in every frame where to (heading) and how fast (m/s). */
  runs(to: number, rush: number): void { this.to = to; this.rush = rush; if (this.races) return; this.races = this.moving = true; this.stopped = false; this.plan = 'flee'; this.then = null; this.tree = -1; this.timer = 1e9; }
  /** Runs to a trunk, at so many m/s, and up; `then`: it has the bark under its feet. */
  climbs(t: number, then: () => void, rush: number): void { const c = this.s.clips.sprint; this.plan = 'flee'; this.aloft = then; this.mount(t, 'sprint', (rush * c.dur) / (c.stride * this.scale)); }
  /** Along the bark to a height and a side. */
  scales(h: number, az: number, then: () => void, pace = 1): void { this.go(h >= this.h ? 'climb' : 'descend', h, az, then, pace); }
  /** Over a stone or whatever else is low, to a place behind it: up to `rise` metres above where it stands, and as fast as anything that is thrown. Grey squirrels jump higher than a metre. `then`: its hands touch the ground. */
  vaults(x: number, z: number, rise: number, then: () => void): void {
    const a = Math.atan2(x - this.x, z - this.z), y = this.O[1]; this.plan = 'flee'; this.tree = -1; this.frameGround(x, z, a, this.O1, this.E1); const T = Math.sqrt(rise / 4.9) + Math.sqrt(Math.max(0.03, rise - this.O1[1] + y) / 4.9);
    this.leap(T, 0.613 * T * T, 'bound', 0.2, 0.62, () => { this.place = GROUND; this.x = x; this.z = z; this.a = wrap(a); this.y = this.O[1]; if (!this.lent) { this.plan = 'live'; this.act('crouch', 0.6, 0.12); return; } this.v = 2.4; this.phase = 0.62; this.t = 0.62 * this.clip.dur; then(); }); this.nose = 0.5;
  }
  /** Can it go up there: bark enough, and a foot that stands free? */
  fits(t: number): boolean { const T = this.s.hab.trunks; return T.bare[t] >= 2.6 && T.girth[t] >= 0.1 && this.even(t); }
  /** It stands there at once, as if it had always been there. */
  appear(x: number, z: number, a: number): void { this.place = GROUND; this.plan = 'live'; this.vanish = false; this.fade = 1; this.x = x; this.z = z; this.a = a; this.v = 0; this.calm = 9; this.tree = this.home = -1; this.s.hab.trunks.near(x, z, 34, this.near); this.state.fill(0); this.stepT.fill(9); this.frameGround(x, z, a, this.O, this.E); this.y = this.O[1]; this.act('forage', 1.5, 0.01); }
  /** Nobody has it run between his feet. Where its way leads through the place where he will be by then it goes round that in a bend, two hands from his shoes: on the side where he leaves more room, else on the one on which it is going past him already. */
  private round(to: number): number {
    const H = this.s.hab, go = H.speed * Math.min(0.25, len2(H.px - this.x, H.pz - this.z) / (this.v + H.speed + 1)), px = H.px + H.vx * go, pz = H.pz + H.vz * go, x = px - this.x, z = pz - this.z, D = len2(x, z); if (!H.here || D > 2.3 || D < 0.01) return to; const at = Math.atan2(x, z), wide = Math.asin(Math.min(1, 0.6 / D)), off = wrap(to - at); if (off >= wide || off <= -wide) return to;
    const room = (r: number): number => Math.min(1.2, H.blocked(px, pz, px + cos(at) * r, pz - sin(at) * r, 0.13)), l = room(1.2), r = room(-1.2); return at + ((Math.abs(l - r) > 0.25 ? l > r : off >= 0) ? wide : -wide);
  }
  /** As sharply as its feet hold; before a sharp corner it brakes with its hands, to turn right round it all but stops, before a wall as well, and its strides go with its speed. */
  private race(dt: number): void {
    const H = this.s.hab, err = wrap(this.round(this.to) - this.a), bar = (H.may(), H.blocked(this.x, this.z, this.x + sin(this.a) * 0.7, this.z + cos(this.a) * 0.7, 0.13)) /* with or without a purse: one that has got into a stone does not come out again */, want = Math.min(Math.sqrt(60 * Math.max(0, bar - 0.16)), this.rush * (1 - 0.55 * smooth((Math.abs(err) - 0.5) / 1.3) - 0.36 * smooth((Math.abs(err) - 1.75) / 0.6))); this.v = Math.max(0, this.v + clamp(want - this.v, -32 * dt, 21 * dt)); const agile = 5.2 + 5.2 / (0.35 + this.v), turn = clamp(err, -agile * dt, agile * dt); this.a = wrap(this.a + turn); if (dt > 0) this.lean += (clamp((turn / dt) * this.v * 0.017, -0.42, 0.42) - this.lean) * ease1(dt * 13);
    if (H.cliff(this.x, this.z, this.x + sin(this.a) * 0.25, this.z + cos(this.a) * 0.25) < 1) { this.stopped = true; this.v = 0; return; } this.stopped = false; const was = this.clip.name, gait = this.v > (was === 'sprint' ? 3.1 : 3.8) ? 'sprint' : this.v > (was === 'hop' ? 1.7 : 1.15) ? 'bound' : 'hop'; if (was !== gait) { const on = was === 'sprint' || was === 'bound' || was === 'hop'; if (!on) this.phase = 0; this.play(gait, on ? 0.14 : 0.1, this.phase * this.s.clips[gait].dur); }
    // In a bend it does not go where it looked just now, and the end of a low wall may be right beside it. There it runs along the stone and turns with it; and whoever comes straight at it stops.
    let u = sin(this.a), w = cos(this.a), move = this.v * dt; const up = H.height(this.x, this.z) + 0.13, h = H.ray(this.x, up, this.z, u, 0, w, move + 0.16), l = h ? len2(h.normal.x, h.normal.z) : 0; let nx = 0, nz = 0, d = 0; if (h && l > 0.3) { d = h.distance; nx = h.normal.x / l; nz = h.normal.z / l; } else {
      /* some of them are only a top to stand on, and no ray from the side ever meets it */ const x = this.x + u * (move + 0.16), z = this.z + w * (move + 0.16); if (H.under(x, z) && !H.under(this.x, this.z)) { let e = move + 0.16; for (let i = 0; i < 3; i++) { const m = (d + e) / 2; if (H.under(this.x + u * m, this.z + w * m)) e = m; else d = m; } d = Math.max(d, 0.01); for (let i = 0; i < 8; i++) { const a = this.a + i * 0.785; if (!H.under(x + sin(a) * 0.14, z + cos(a) * 0.14)) { nx += sin(a); nz += cos(a); } } const k = len2(nx, nz); if (k > 0.2) { nx /= k; nz /= k; } else { nx = -u; nz = -w; } }
    }
    if (d) {
      let into = u * nx + w * nz; if (into > 0) { nx = -nx; nz = -nz; into = -into; } const along = Math.sqrt(Math.max(0, 1 - into * into)); if (along < 0.4) { move = Math.max(0, Math.min(move, d - 0.16)); this.v *= 0.7; } else {
        u = (u - into * nx) / along; w = (w - into * nz) / along; move *= along; const on = H.ray(this.x, up, this.z, u, 0, w, move + 0.12); if (on) move = Math.max(0, Math.min(move, on.distance - 0.12)); if (H.under(this.x + u * (move + 0.05), this.z + w * (move + 0.05)) && !H.under(this.x, this.z)) move = 0;
        this.v *= 0.9 + 0.1 * along; this.a = wrap(this.a + clamp(wrap(Math.atan2(u, w) - this.a), -2 * agile * dt, 2 * agile * dt)); const off = clamp(0.06 + d * into, 0, 0.012); if (off && !H.ray(this.x, up, this.z, nx, 0, nz, 0.08)) { this.x += nx * off; this.z += nz * off; } /* in a sharp corner there is another wall on that side */
      }
    }
    this.x += u * move; this.z += w * move; this.phase = (this.phase + move / (this.clip.stride * this.scale)) % 1; this.t = this.phase * this.clip.dur;
    // And if they still meet, both at full speed: a foot and a half round him is no way for it, there it slips past.
    if (H.here) { const x = this.x - H.px, z = this.z - H.pz, D = len2(x, z); if (D < 0.45) { const out = Math.min(0.45 - D, 5.5 * dt), k = D > 0.02 ? 1 / D : 0, a = k ? x * k : cos(this.a), b = k ? z * k : -sin(this.a); if (!H.ray(this.x, up, this.z, a, 0, b, out + 0.1)) { this.x += a * out; this.z += b * out; } } }
  }

  // ---- going places ----------------------------------------------------------------------------------------------------
  /** Sets off for a point: ground (x, z) or bark (height, azimuth). The last stride ends exactly there. */
  private go(gait: string, gx: number, gz: number, then: () => void, pace = 1): void { const c = this.s.clips[gait], d = this.rest(gx, gz); this.gx = gx; this.gz = gz; this.pace = pace; this.then = then; this.left = Math.max(1, Math.round(d / (c.stride * this.scale))); this.moving = true; this.races = false; this.swerve = 0; this.late = this.s.hab.now + (d / (c.stride * this.scale)) * c.dur * 1.9 / pace + 1.6; if (this.clip !== c) { this.play(gait, 0.11, 0); this.phase = 0; } this.timer = 1e9; }
  private du = 0; private dv = 0;
  private rest(gx: number, gz: number): number { if (this.place === BARK) { this.du = -wrap(gz - this.az) * Math.max(0.06, this.bark.radius(this.h)); this.dv = gx - this.h; } else { this.du = gx - this.x; this.dv = gz - this.z; } return len2(this.du, this.dv); }
  private advance(dt: number): void {
    if (this.s.hab.now > this.late) { this.giveUp(); return; }
    const c = this.clip, d = this.rest(this.gx, this.gz), nominal = c.stride * this.scale, onBark = this.place === BARK; let want = Math.atan2(this.du, this.dv), err = wrap(want - this.a);
    if (!onBark) { // no jumps off walls, and clear of other trunks
      if (d > 0.22 && this.s.hab.cliff(this.x, this.z, this.x + sin(this.a) * 0.2, this.z + cos(this.a) * 0.2) < 1) { this.giveUp(); return; }
      for (const i of this.near) { if (i === this.tree) continue; const T = this.s.hab.trunks, ox = T.x[i] - this.x, oz = T.z[i] - this.z, D = len2(ox, oz), R = T.girth[i] * 1.6 + 0.12; if (D > R + 0.7 || D > d + 0.2) continue; const off = wrap(Math.atan2(ox, oz) - want), lim = Math.asin(clamp(R / Math.max(D, R), 0, 1)) + 0.1; if (Math.abs(off) < lim) { if (!this.swerve) this.swerve = off > 0 ? -1 : 1; want += off + this.swerve * lim; err = wrap(want - this.a); } }
    }
    const agile = onBark ? 9 : 5 + 5 / (0.35 + this.v); this.a = wrap(this.a + clamp(err, -agile * dt, agile * dt)); if (Math.abs(err) > 1.0 && this.v < 0.5 && this.phase < 0.1) { this.a = wrap(this.a + clamp(err, -14 * dt, 14 * dt)); return; } // turn on the spot before the first jump
    let todo = this.left - this.phase, stride = todo > 0.02 ? d / todo : nominal; while (stride > nominal * 1.35) { this.left++; todo++; stride = d / todo; } if (stride < nominal * 0.62 && this.left > 1 && todo > 1.3) { this.left--; todo--; stride = d / Math.max(0.05, todo); }
    const top = (nominal / c.dur) * this.pace, brake = Math.sqrt(2 * 9 * d) + 0.12, goal = Math.min(top, this.left > 1 ? top : Math.max(top * 0.42, brake * 0.6)); this.v += clamp(goal - this.v, -30 * dt, 20 * dt); const move = Math.min(d, this.v * dt * Math.max(0.25, cos(err))); this.phase += move / Math.max(stride, nominal * 0.5) + (d < 0.004 ? dt / c.dur : 0);
    if (onBark) { const r = Math.max(0.06, this.bark.radius(this.h)); this.h += cos(this.a) * move; this.az = wrap(this.az - (sin(this.a) * move) / r); } else { this.x += sin(this.a) * move; this.z += cos(this.a) * move; }
    if (this.phase >= 1) { this.phase -= 1; this.left--; if (this.left <= 0 || d < nominal * 0.2) { this.moving = false; this.phase = 0; this.v = 0; const f = this.then; this.then = null; f?.(); return; } } this.t = this.phase * c.dur;
  }
  /** The goal cannot be reached, something stands in the way: think again. */
  private giveUp(): void { const afraid = this.plan === 'flee'; this.then = null; this.unpair(); if (this.place === BARK) { this.plan = 'hold'; this.act(Math.abs(this.a) > 1.5 ? 'hang' : 'cling', 0.5); return; } this.tree = -1; this.plan = afraid ? 'freeze' : 'live'; this.act(afraid ? 'alert' : 'crouch', 0.4); }
  /** Is a point on the ground free of trunks? */
  private free(x: number, z: number, but = -1): boolean { const T = this.s.hab.trunks; for (const i of this.near) if (i !== but && len2(x - T.x[i], z - T.z[i]) < T.girth[i] * 1.6 + 0.16) return false; return true; }
  /** Out of trunks, whatever happened. */
  private clear(): void { this.outside(this.x, this.z); this.x = W3[0]; this.z = W3[2]; }
  /** The nearest place outside of trunks, into W3. */
  private outside(x: number, z: number): void { const T = this.s.hab.trunks; for (const i of this.near) { const dx = x - T.x[i], dz = z - T.z[i]; if (dx > 2 || dx < -2 || dz > 2 || dz < -2) continue; const R = T.girth[i] * 1.55 + 0.05, D = len2(dx, dz); if (D < R) { x = T.x[i] + (dx / (D || 1)) * R; z = T.z[i] + (dz / (D || 1)) * R; } } W3[0] = x; W3[2] = z; }

  private frameGround(x: number, z: number, a: number, O: Float64Array, E: Mat): void {
    const H = this.s.hab, e = 0.09, y = H.height(x, z), sx = clamp((H.height(x + e, z) - H.height(x - e, z)) / (2 * e), -1, 1), sz = clamp((H.height(x, z + e) - H.height(x, z - e)) / (2 * e), -1, 1), l = 1 / len3(sx, 1, sz), nx = -sx * l, ny = l, nz = -sz * l; let fx = sin(a), fz = cos(a), k = fx * nx + fz * nz, fy = -ny * k; fx -= nx * k; fz -= nz * k; k = 1 / len3(fx, fy, fz); fx *= k; fy *= k; fz *= k; O[0] = x; O[1] = y; O[2] = z; axes(E, nx, ny, nz, fx, fy, fz);
  }
  private frameBark(h: number, az: number, a: number, O: Float64Array, E: Mat): void {
    this.bark.frame(h, az, F9); const nx = F9[3], ny = F9[4], nz = F9[5], ux = F9[6], uy = F9[7], uz = F9[8], ax = uy * nz - uz * ny, ay = uz * nx - ux * nz, a_ = ux * ny - uy * nx, s = sin(a), c = cos(a); O[0] = F9[0]; O[1] = F9[1]; O[2] = F9[2]; axes(E, nx, ny, nz, -s * ax + c * ux, -s * ay + c * uy, -s * a_ + c * uz);
  }
  /** A jump to the frame in O1, E1. */
  private leap(seconds: number, arc: number, clip: string, from: number, to: number, land: () => void): void { this.O0.set(this.O); this.E0.set(this.E); this.leapT = 0; this.leapD = seconds; this.arc = arc; this.nose = 0; this.land = land; this.place = AIR; this.moving = this.races = false; this.play(clip, 0.08, from * this.s.clips[clip].dur); this.phase = from; this.spin = (to - from) / seconds; this.timer = 1e9; }

  // ---- what it does ----------------------------------------------------------------------------------------------------
  /** How near the visitor may come before the animal runs, metres. Somebody who sits or stands still is soon part of the lawn. */
  flight(): number { const H = this.s.hab; if (!H.here) return 0; const moving = H.speed > 5 ? 9 : H.speed > 2.6 ? 7.5 : 5, k = smooth(H.still / 7); return (moving + ((H.sitting ? 0.7 : 1.2) - moving) * k) * this.bold; }
  distance(): number { const H = this.s.hab; return len3(this.O[0] - H.px, (this.O[1] - H.py) * 0.6, this.O[2] - H.pz); }
  private bearing(x = this.s.hab.px, z = this.s.hab.pz): number { return Math.atan2(x - this.bark.x, z - this.bark.z); }
  /** Others who pass by are no more than furniture until they nearly step on it, or run. */
  private crowded(): boolean { const H = this.s.hab; if (!H.folks || this.place === AIR) return false; const i = H.passer(this.O[0], this.O[2], 3.6); if (i < 0) return false; const f = H.folk, v = len2(f[i + 2], f[i + 3]); if (H.passerD > (v > 2.4 ? 2.8 : v > 0.3 ? 1.6 : 0.75) * this.bold) return false; this.ox = f[i]; this.oz = f[i + 1]; return true; }
  /** How high the ground stands at the trunk on this side, on a slope or beside a wall. */
  private foot(az: number): number { const b = this.bark, R = b.radius(0.3) + 0.12; return Math.max(0, this.s.hab.height(b.x + sin(az) * R, b.z + cos(az) * R) - b.y); }
  private pickTree(max: number, fleeing: boolean): number {
    const H = this.s.hab, T = H.trunks; let bad = -1, worse = -1; for (let go = 0; go < 3; go++) {
      let best = -1, low = 1e9; for (const i of this.near) {
        if (i === bad || i === worse || T.bare[i] < 2 || T.girth[i] < 0.09) continue; const d = len2(T.x[i] - this.x, T.z[i] - this.z); if (d > max || (d > 0.8 && !this.free(T.x[i] + ((this.x - T.x[i]) / d) * (T.girth[i] * 1.45 + 0.3), T.z[i] + ((this.z - T.z[i]) / d) * (T.girth[i] * 1.45 + 0.3), i))) continue; const dp = len2(T.x[i] - this.ox, T.z[i] - this.oz); let k = d + H.rnd() * (fleeing ? 0.8 : 5) + (T.girth[i] < 0.14 ? 3 : 0);
        if (fleeing) { const toP = Math.atan2(this.ox - this.x, this.oz - this.z), off = Math.abs(wrap(Math.atan2(T.x[i] - this.x, T.z[i] - this.z) - toP)); if (off < 0.9 && dp < d + 2.5) k += 25; k += Math.max(0, 6 - dp) * 1.5; } if (k < low) { low = k; best = i; }
      } if (best < 0 || this.reach(best)) return best; worse = bad; bad = best;
    } return -1;
  }
  /** Does a trunk stand free on all sides, not half buried in a bank? */
  private even(t: number): boolean { const H = this.s.hab, T = H.trunks, R = T.girth[t] * 1.3 + 0.2; for (let i = 0; i < 6; i++) if (Math.abs(H.height(T.x[t] + sin(i * 1.047) * R, T.z[t] + cos(i * 1.047) * R) - T.y[t]) > 0.45) return false; return true; }
  /** Is the way to a trunk open: no wall, no step in the ground? */
  private reach(t: number): boolean { const H = this.s.hab, T = H.trunks, dx = this.x - T.x[t], dz = this.z - T.z[t], D = len2(dx, dz) || 1, to = T.girth[t] * 1.45 + 0.3; if (!this.even(t)) return false; if (D < to + 0.06) return true; const x = T.x[t] + (dx / D) * to, z = T.z[t] + (dz / D) * to; return H.cliff(this.x, this.z, x, z) === Infinity && (!H.may() || H.blocked(this.x, this.z, x, z, 0.1) === Infinity); }
  private flee(): void {
    const H = this.s.hab; this.plan = 'flee'; this.unpair(); this.calm = 0; if (H.rnd() < 0.35) H.call('squirrel', 'rustle', this.O[0], this.O[1], this.O[2]); const t = this.pickTree(32, true); if (t >= 0) { this.mount(t, 'sprint'); return; }
    let a = 0, far = 0; const from = Math.atan2(this.x - this.ox, this.z - this.oz); for (let i = 0; i < 3 && far < 6; i++) { const b = from + H.between(-0.5, 0.5) * (1 + i), d = H.between(9, 15), x = this.x + sin(b) * d, z = this.z + cos(b) * d, l = Math.min(d, H.cliff(this.x, this.z, x, z) - 0.4, H.may() ? H.blocked(this.x, this.z, x, z) - 0.3 : d); if (l > far) { far = l; a = b; } }
    const rest = (): void => { this.plan = 'freeze'; this.act('alert', H.between(1.5, 3)); }; this.tree = -1; if (far < 0.6) rest(); else this.go('sprint', this.x + sin(a) * far, this.z + cos(a) * far, rest);
  }
  /** Runs to a trunk and up. */
  private mount(t: number, gait: string, pace = 1): void {
    const T = this.s.hab.trunks; this.tree = t; const R = T.girth[t] * 1.45, dx = this.x - T.x[t], dz = this.z - T.z[t], D = len2(dx, dz) || 1, to = R + 0.30; const jump = (): void => {
      this.bark.set(T, t); this.place = GROUND; const az = Math.atan2(this.x - T.x[t], this.z - T.z[t]), h = 0.30 + 0.05 * this.pace + (gait === 'sprint' ? 0.12 : 0) + this.foot(az); this.h = h; this.az = az; this.frameBark(h, az, 0, this.O1, this.E1); this.leap(0.17, 0.03, 'bound', 0.2, 0.52, () => { this.place = BARK; this.a = 0; this.y = this.O[1]; this.up(); });
    }; if (D < to + 0.06) jump(); else this.go(gait, T.x[t] + (dx / D) * to, T.z[t] + (dz / D) * to, jump, pace);
  }
  /** Just landed on bark. */
  private up(): void {
    if (this.aloft) { const f = this.aloft; this.aloft = null; f(); return; }
    const H = this.s.hab, afraid = this.plan === 'flee', top = Math.max(1.4, this.bark.top); if (this.plan === 'chase') { this.whirl(); return; } if (this.plan === 'leave') { this.go('climb', Math.min(top, H.between(5, 8)), wrap(this.bearing() + PI), () => { this.vanish = true; this.act('cling', 2); }, 1); return; }
    const h = Math.min(top, afraid ? H.between(1.5, 3.4) : H.between(1.1, 2.4)), az = afraid ? wrap(this.bearing(this.ox, this.oz) + this.side * H.between(2.3, 3.1)) : this.az + H.between(-0.8, 0.8); this.go('climb', h, az, () => { this.plan = 'hold'; this.act('cling', H.between(1.2, 3), 0.14); }, afraid ? 1.25 : 0.95);
  }
  private down(): void {
    const H = this.s.hab; this.plan = 'return'; this.calm = 0; const az = wrap(this.az + H.between(-0.5, 0.5)); this.go('descend', H.between(0.42, 0.62) + this.foot(az), az, () => { this.act('hang', H.between(0.4, 1.6), 0.14); }, 1.1);
  }
  private jumpOff(): void {
    const H = this.s.hab; if (!H.may()) { this.act('hang', 0.12, 0.1); return; } const d = H.between(0.32, 0.5), c = this.bark.centre(0.1, W3), R = this.bark.radius(0.06); let a = this.az + H.between(-0.5, 0.5), x = 0, z = 0, k = 0; for (; k < ASIDE.length; k++) { x = c[0] + sin(this.az + ASIDE[k]) * (R + d); z = c[2] + cos(this.az + ASIDE[k]) * (R + d); if (this.free(x, z, this.tree) && Math.abs(H.height(x, z) - this.bark.y) < 0.6) break; } if (k === ASIDE.length || this.covered(x, z)) { this.plan = 'hold'; this.up(); return; } if (!H.soft(x, z)) a = this.az; this.frameGround(x, z, a, this.O1, this.E1);
    this.leap(0.2, 0.05, 'bound', 0.3, 0.62, () => { this.place = GROUND; this.x = x; this.z = z; this.a = wrap(a); this.tree = -1; this.plan = 'live'; this.act('crouch', H.between(0.3, 1.2), 0.12); });
  }
  /** hops left on the way over open ground to another tree */ private trek = 0;
  /** Off to another tree across the lawn, in a few runs with a look round after each. `show`: where the visitor would see it. */
  private setOff(show: boolean): boolean {
    const H = this.s.hab, T = H.trunks, near = this.s.scan, n = near.length; if (!n || this.partner || this.distance() > 55) return false;
    for (let i = 0; i < 16; i++) {
      const t = near[Math.floor(H.rnd() * n)], dx = T.x[t] - this.x, dz = T.z[t] - this.z, d = len2(dx, dz); if (d < 12 || d > (show ? 62 : 40) || T.bare[t] < 2 || T.girth[t] < 0.11) continue;
      const k = clamp(((H.px - this.x) * dx + (H.pz - this.z) * dz) / (d * d), 0, 1); if (H.here && len2(this.x + dx * k - H.px, this.z + dz * k - H.pz) < this.flight() + 3) continue; // not past the feet of the visitor
      if (show) { const x = this.x + dx * 0.5, z = this.z + dz * 0.5; if (len2(x - H.px, z - H.pz) > 36 || !H.sees(x, H.height(x, z), z, 0.5)) continue; }
      let hard = 0; for (let j = 1; j < 8; j++) if (!H.soft(this.x + (dx * j) / 8, this.z + (dz * j) / 8)) hard++; if (hard > 2 || !this.even(t) || H.cliff(this.x, this.z, this.x + dx * 0.95, this.z + dz * 0.95) < Infinity) continue;
      this.home = t; this.trek = 16; this.s.unseen = 0; return true;
    } return false;
  }
  /** Something to do on the lawn. */
  private live(): void {
    const H = this.s.hab, e = H.ctx.env, r = H.rnd(), autumn = e.season === 'autumn' ? 1 : 0; this.plan = 'live'; if (H.day < 0.25 || this.soaked()) { this.retire(); return; }
    if (this.trek > 0) { const T = H.trunks, dx = T.x[this.home] - this.x, dz = T.z[this.home] - this.z, far = len2(dx, dz); if (far > 4.5 && --this.trek > 0) { const a = Math.atan2(dx, dz) + H.between(-0.25, 0.25), s = Math.min(far - 1.6, H.between(3, 7.5)); if (!this.hopTo(this.x + sin(a) * s, this.z + cos(a) * s, 'bound')) this.act('alert', 0.35, 0.1); return; } this.trek = 0; }
    else if ((H.rnd() < 0.02 && this.setOff(false)) || (this.s.unseen > 8 && H.rnd() < 0.6 && this.setOff(true))) { this.act('alert', H.between(0.3, 0.8), 0.12); return; }
    // a visitor who has been quiet for a while may have something to eat
    if (H.here && H.still > 9 && this.bold < 1.05) { const d = this.distance(); if (d < 9 && d > 1.9 * this.bold && H.rnd() < 0.5) { const a = Math.atan2(H.px - this.x, H.pz - this.z) + H.between(-0.6, 0.6), s = Math.min(d - 1.6 * this.bold, H.between(0.5, 1.6)); if (s > 0.25 && this.hopTo(this.x + sin(a) * s, this.z + cos(a) * s, 'hop')) return; } else if (d < 3.2 && H.rnd() < 0.55) { this.face(H.px, H.pz); this.act('sit', H.between(1.5, 4)); this.lookTo = 1; return; } }
    if (r < 0.34) { this.act('forage', H.between(1.2, 4.2)); this.lookTo = 0; } else if (r < 0.62) this.wander(); else if (r < 0.75) this.act('eat', H.between(3.5, 9)); else if (r < 0.75 + 0.01 + autumn * 0.05) this.act('bury', 5.6, 0.12); else if (r < 0.86) this.act('sit', H.between(0.9, 2.6)); else if (r < 0.90) this.act('alert', H.between(0.8, 2)); else if (r < 0.925) this.act('wash', 2.8); else if (r < 0.94) this.act('scratch', 1.7); else { const t = this.pickTree(14, false); if (t >= 0) { this.plan = 'hold'; this.mount(t, 'bound'); } else this.wander(); }
  }
  private face(x: number, z: number): void { const a = Math.atan2(x - this.x, z - this.z), d = wrap(a - this.a); if (Math.abs(d) > 0.7) this.a = wrap(a - Math.sign(d) * 0.5); }
  /** Moves on a little; far from its trees it turns back. */
  private wander(): void {
    const H = this.s.hab, T = H.trunks, far = this.home >= 0 ? len2(this.x - T.x[this.home], this.z - T.z[this.home]) : 0, long = H.rnd() < 0.24, d = long ? H.between(2.2, 7) : H.between(0.25, 1.3); let a = this.a + H.between(-1.1, 1.1) * (long ? 1.3 : 0.8); if (far > 8) a = Math.atan2(T.x[this.home] - this.x, T.z[this.home] - this.z) + H.between(-0.7, 0.7);
    if (H.here && this.distance() < this.flight() + 3) { const p = Math.atan2(this.x - H.px, this.z - H.pz); if (H.still < 5) a = p + H.between(-1, 1); } if (!this.hopTo(this.x + sin(a) * d, this.z + cos(a) * d, long ? 'bound' : H.rnd() < 0.3 && d < 0.5 ? 'walk' : 'hop')) this.act('forage', H.between(0.8, 2));
  }
  /** Does a terrace or a bench lie over the ground here? Costs one. */
  private covered(x: number, z: number): boolean { const H = this.s.hab, y = H.height(x, z); return H.floor(x, z, y + 2.5) > y + 0.06; }
  private hopTo(x: number, z: number, gait: string): boolean {
    const H = this.s.hab, far = len2(x - this.x, z - this.z); if (!H.soft(x, z) || !this.free(x, z) || !H.level(x, z) || H.cliff(this.x, this.z, x, z) < Infinity) return false; if (far > 0.12) { if (H.purse < 2 || !H.may() || H.blocked(this.x, this.z, x, z, 0.1) < Infinity || !H.may() || this.covered(x, z)) return false; }
    for (const o of this.s.all) if (o !== this && o.place === GROUND && len2(o.x - x, o.z - z) < 0.55) return false; this.tree = -1; this.go(gait, x, z, () => { if (this.trek > 0) this.act(H.rnd() < 0.55 ? 'alert' : 'crouch', H.between(0.25, 1.4), 0.1); else this.act(H.rnd() < 0.6 ? 'forage' : 'crouch', H.between(0.5, 2.6), 0.13); }); return true;
  }
  /** Too wet for it? A few go on in steady rain, nobody in a storm. */
  private soaked(): boolean { return this.s.hab.rain > (this.id < this.s.wanted ? 0.78 : 0.42); }
  /** Weather or night: up into the crown. */
  private retire(): void { const t = this.pickTree(40, false); this.plan = 'leave'; if (t >= 0) this.mount(t, 'bound'); else { this.vanish = true; this.act('crouch', 2); } }
  private unpair(): void { const p = this.partner; if (!p) return; this.partner = null; p.partner = null; this.loose(); p.loose(); }
  /** The chase is over for this one. In the air it comes down where it is. */
  private loose(): void {
    const follows = this.plan === 'follow'; if (!follows && this.plan !== 'chase') return; this.plan = this.place === BARK ? 'hold' : 'live'; if (!follows) return; if (this.place !== AIR) { this.act(this.place === BARK ? 'cling' : 'crouch', 0.6); return; }
    const a = Math.atan2(this.E[2], this.E[8]); this.outside(this.O[0], this.O[2]); this.frameGround(W3[0], W3[2], a, this.O1, this.E1); this.leap(0.16, 0, 'bound', 0.3, 0.62, () => { this.place = GROUND; this.x = this.O[0]; this.z = this.O[2]; this.a = a; this.tree = -1; this.act('crouch', 0.6, 0.12); });
  }

  // ---- chasing round a trunk ---------------------------------------------------------------------------------------------
  /** `this` runs, `p` comes after it and repeats its way a moment later. */
  startChase(p: Squirrel): boolean {
    const t = this.pickTree(11, false); if (t < 0 || p.place !== GROUND || this.place !== GROUND || p.moving || this.s.hab.cliff(p.x, p.z, this.x, this.z) < Infinity || !this.s.hab.may() || this.s.hab.blocked(p.x, p.z, this.x, this.z, 0.1) < Infinity) return false; this.partner = p; p.partner = this; this.plan = 'chase'; p.plan = 'follow'; this.rounds = 0; this.trail ??= new Float64Array(TRAIL * TR); this.trailN = 0; this.trailT = 0; this.trail0 = this.s.hab.now; const d = len2(this.x - p.x, this.z - p.z); p.delay = 1e9; p.tree = -1; p.go(d > 2 ? 'sprint' : 'bound', this.x, this.z, () => { const late = this.s.hab.now - this.trail0; if (late > 2.4) p.unpair(); else p.delay = late; }); this.mount(t, 'sprint'); return true;
  }
  /** Leader on the bark: spirals up and down, then off again. */
  private whirl(): void {
    const H = this.s.hab, top = Math.min(this.bark.top, 4.2), up = this.h < 1.2, turn = this.side * H.between(1.6, 2.8); if (this.rounds++ > 7 || !this.partner) { this.plan = 'hold'; this.act('cling', 1.5); return; }
    const az = wrap(this.az + turn); this.go(up || H.rnd() < 0.5 ? 'climb' : 'descend', clamp(this.h + (up ? 1 : H.rnd() < 0.55 ? 1 : -1) * H.between(0.5, 1.3), 0.6 + Math.max(this.foot(az), this.foot(this.az + turn / 2)), top), az, () => this.whirl(), 1.35);
  }
  private record(): void { const T = this.trail; if (!T || !this.partner || this.s.hab.now - this.trailT < 0.015) return; this.trailT = this.s.hab.now; const o = (this.trailN++ % TRAIL) * TR; T[o] = this.trailT; T.set(this.O, o + 1); T.set(this.E, o + 4); T[o + 13] = this.s.order.indexOf(this.clip); T[o + 14] = this.t; T[o + 15] = this.place; T[o + 16] = this.h; T[o + 17] = this.az; T[o + 18] = this.a; T[o + 19] = this.v; }
  /** Follower: plays back where its partner was `delay` seconds ago. */
  private replay(): boolean {
    const p = this.partner, T = p?.trail; if (!p || !T || p.trailN < 2) return false; const at = this.s.hab.now - this.delay, n = Math.min(p.trailN, TRAIL); let i = p.trailN - 1, lo = p.trailN - n; while (i > lo && T[(i % TRAIL) * TR] > at) i--; if (T[(i % TRAIL) * TR] > at) return false; const o = (i % TRAIL) * TR, w = ((i + 1) % TRAIL) * TR, k = i + 1 < p.trailN ? clamp((at - T[o]) / (T[w] - T[o] || 1), 0, 1) : 0;
    for (let c = 0; c < 3; c++) this.O[c] = T[o + 1 + c] + (T[(k ? w : o) + 1 + c] - T[o + 1 + c]) * k; mix3(this.E, 0, this.E, 0, T, o + 4, 0.6); const clip = this.s.order[T[o + 13]]; if (clip !== this.clip) this.play(clip.name, 0.08, T[o + 14]); this.t = T[o + 14]; const place = T[(k ? w : o) + 15]; if (place !== GROUND) { this.bark.set(this.s.hab.trunks, p.bark.id); this.tree = p.tree; } this.place = place; this.h = T[o + 16]; this.az = T[o + 17]; this.a = T[o + 18]; this.v = T[o + 19]; this.x = this.O[0]; this.z = this.O[2]; this.moving = false; return true;
  }

  // ---- one step --------------------------------------------------------------------------------------------------------
  private tries = 0;
  /** Puts the animal somewhere near the visitor, in plain view only while the picture is black. */
  private spawn(): boolean {
    const H = this.s.hab, T = H.trunks, near = this.s.scan, n = near.length, f = H.fresh; if (!n || H.day < 0.25 || this.soaked()) return false; const t = near[Math.floor(H.rnd() * n)], d = len2(T.x[t] - H.fx, T.z[t] - H.fz); if (T.bare[t] < 2.2 || T.girth[t] < 0.11 || d < (f ? 7 : 26) || d > (f ? 62 : 72) || (f && this.id % 3 < 1 && d > 24) || !this.even(t)) return false; if (f && this.id % 6 < 1 && this.tries++ < 220 && (T.x[t] - H.fx) * H.gx + (T.z[t] - H.fz) * H.gz < 0.83 * d) return false; // some of the near ones sit in front of the visitor, behind their trunks
    const a = H.rnd() * 6.28, r = T.girth[t] * 1.6 + H.between(0.5, 5), x = T.x[t] + sin(a) * r, z = T.z[t] + cos(a) * r, y = H.height(x, z), seen = f < 2 && d < 52 && H.sees(x, y, z, 1.5), behind = seen && f === 1 && T.girth[t] > 0.15; // on the far side of the trunk, whence it comes round
    if ((seen && !behind) || (!behind && (!H.soft(x, z) || !H.level(x, z) || !H.may() || this.covered(x, z)))) return false; T.near(x, z, 2, this.near); if (!behind && !this.free(x, z)) return false; for (const o of this.s.all) if (o !== this && o.place !== AWAY && len2(o.O[0] - x, o.O[2] - z) < 2.5) return false;
    this.home = t; this.tree = -1; this.vanish = false; this.fade = f === 2 || behind ? 1 : 0; this.plan = 'live'; this.x = x; this.z = z; this.a = H.rnd() * 6.28; this.calm = 9; this.state.fill(0); this.stepT.fill(9);
    if (behind || H.rnd() < 0.18) { this.bark.set(T, t); this.place = BARK; this.h = H.between(1, Math.min(behind ? 2.2 : 3.5, this.bark.top)); this.az = behind ? Math.atan2(T.x[t] - H.cx, T.z[t] - H.cz) + H.between(-0.3, 0.3) : H.rnd() * 6.28; this.a = H.rnd() < 0.5 ? 0 : PI; this.plan = 'hold'; this.frameBark(this.h, this.az, this.a, this.O, this.E); this.act(this.a ? 'hang' : 'cling', H.between(1, 5), 0.01); } else { this.place = GROUND; this.frameGround(x, z, this.a, this.O, this.E); this.act(H.rnd() < 0.5 ? 'forage' : 'crouch', H.between(0.5, 3), 0.01); } this.nearT = 0; return true;
  }
  update(dt: number): void {
    const H = this.s.hab; if (this.place === AWAY) { if (this.s.wanted > this.s.present && this.timer < H.now && this.spawn()) this.s.present++; return; }
    if (this.vanish) { this.fade -= dt * 1.4; if (this.fade <= 0) { this.leave(H.between(4, 25)); return; } } else if (this.fade < 1) this.fade = Math.min(1, this.fade + dt * 2);
    const away = len2(this.O[0] - H.fx, this.O[2] - H.fz); if (!this.lent && (away > 95 || (away > 62 && !this.seen && H.rnd() < dt * 0.15) || (this.id >= this.s.limit && !this.seen))) { this.unpair(); this.leave(0); return; }
    if ((this.nearT -= dt) < 0) { this.nearT = 0.8 + H.rnd() * 0.4; if (this.place !== AIR) H.trunks.near(this.O[0], this.O[2], 34, this.near); }
    const d = this.distance(), fly = this.flight(); let danger = !this.lent && H.here && d < fly && !this.vanish; if (danger || this.plan !== 'flee') { this.ox = H.px; this.oz = H.pz; } if (!danger && !this.lent && !this.vanish && this.plan !== 'flee') danger = this.crowded(); this.timer -= dt; this.calm = danger ? 0 : this.calm + dt; const t0 = this.clip, moved = this.O[0] + this.O[1] + this.O[2] + this.a;
    if (this.plan === 'follow') { const p = this.partner; if (!p || p.plan !== 'chase' || (danger && d < 2.6)) { if (p) this.unpair(); else this.loose(); } else if (!this.replay() && this.place === GROUND) { if (this.moving) this.advance(dt); this.settle(dt, false); } }
    if (this.plan !== 'follow') {
      if (this.lent) { if (!this.races && this.lean) this.lean *= 1 - ease1(dt * 13); if (!this.moving && this.scale < 1.2) this.scale += Math.min(0.025 * dt, 1.2 - this.scale); /* a well fed one, 48 cm with its tail: who is to be followed over a lawn on a telephone must be seen; nobody sees it grow */ } else if (this.place === GROUND) this.onGround(dt, d, fly, danger); else if (this.place === BARK) this.onBark(dt, d, danger);
      if (this.place === AIR) { this.leapT += dt; const u = Math.min(1, this.leapT / this.leapD), k = this.nose ? u : u * (1.35 - 0.35 * u), b = (this.nose ? 4 * u * (1 - u) : sin(u * PI)) * this.arc; for (let c = 0; c < 3; c++) this.O[c] = this.O0[c] + (this.O1[c] - this.O0[c]) * k + b * (this.E0[c * 3 + 1] + this.E1[c * 3 + 1]); mix3(this.E, 0, this.E0, 0, this.E1, 0, smooth(u * 1.1)); if (this.nose) rear(this.E, this.nose * sin(u * 2 * PI)); this.phase += this.spin * dt; this.t = this.phase * this.clip.dur; if (u >= 1) { this.O.set(this.O1); this.E.set(this.E1); const f = this.land; this.land = null; this.phase = 0; f?.(); } }
      else { if (this.races) this.race(dt); else if (this.moving) this.advance(dt); if (this.place === GROUND) { if (this.moving || this.sat < 1.2) this.clear(); this.settle(dt, false); } else if (this.place === BARK) this.settle(dt, true); } if (this.plan === 'chase') this.record();
    }
    if (!this.moving && this.place !== AIR && this.plan !== 'follow') this.t += dt; if (this.over && (this.overT += dt) > this.over.dur) this.over = null;
    this.rigid = t0 !== this.clip || Math.abs(this.O[0] + this.O[1] + this.O[2] + this.a - moved) > 1e-5 || this.over ? 0 : this.rigid + dt;
  }
  private su = 0; private sv = 0; private sa = 9; private sat = 0;
  private leave(after: number): void { this.sa = 9; this.tries = this.trek = 0; this.place = AWAY; this.moving = false; this.plan = 'live'; this.timer = this.s.hab.now + after; this.s.present--; this.unpair(); }
  /** Follows the plane of the ground or of the bark, a little softened. */
  private settle(dt: number, bark: boolean): void { const u = bark ? this.h : this.x, v = bark ? this.az : this.z; if (u !== this.su || v !== this.sv || this.a !== this.sa) { this.su = u; this.sv = v; this.sa = this.a; this.sat = 0; } else if ((this.sat += dt) > 0.4) return; /* it sits still and lies flat already */ if (bark) this.frameBark(this.h, this.az, this.a, this.O, this.E1); else { this.frameGround(this.x, this.z, this.a, this.O, this.E1); this.y = this.O[1]; if (this.lent && (this.lean > 0.004 || this.lean < -0.004)) tip(this.E1, this.lean); } mix3(this.E, 0, this.E, 0, this.E1, 0, ease1(dt * (bark ? 26 : 34))); }

  private onGround(_dt: number, d: number, fly: number, danger: boolean): void {
    const H = this.s.hab; if (this.plan === 'flee' || this.plan === 'chase' || this.plan === 'leave') return; if (danger) { if (this.tired < H.now) { this.tired = H.now + 1; this.flee(); } return; }
    const wary = H.here && d < fly + 4 && H.still < 2.5 && H.speed > 0.4 && !(this.moving && this.tree >= 0);
    if (this.plan !== 'freeze' && wary && !(this.moving && this.left > 1)) { this.plan = 'freeze'; const up = this.clip.name === 'sit' || this.clip.name === 'eat' || H.rnd() < 0.45; this.act(up ? 'alert' : H.rnd() < 0.5 ? 'stand' : 'crouch', H.between(2.5, 6), 0.1); this.lookTo = 1; if (H.rnd() < 0.5) this.flickIn = H.between(0.2, 1); return; }
    if (this.plan === 'freeze') { this.lookTo = 1; if (this.timer > 0) return; if (wary) { if (H.rnd() < 0.4) { this.act('stand', H.between(1, 2.5), 0.12); this.flickIn = 0.1; } else { this.lookTo = 0.4; this.wander(); } return; } this.lookTo = 0; this.plan = 'live'; this.act('crouch', 0.3); return; }
    if (!this.moving && this.timer <= 0) { this.lookTo = H.here && d < 12 && H.rnd() < 0.3 ? 0.7 : 0; this.live(); }
  }
  private onBark(_dt: number, d: number, danger: boolean): void {
    const H = this.s.hab; if (this.plan === 'chase' || this.plan === 'leave') return; const b = this.bearing(), off = wrap(this.az - b), close = H.here && d < 15 && H.still < 10; if (close) this.side = off > 0 ? 1 : -1;
    if (danger && (this.plan === 'return' || (!this.moving && this.h < 1.1))) { this.plan = 'flee'; this.up(); return; }
    // keeps the trunk between itself and somebody who walks round it
    if (!this.moving && close && H.speed > 0.4 && Math.abs(off) < 1.75 && d < 11) { const az = wrap(b + this.side * H.between(2.1, 2.7)); this.go('climb', clamp(this.h + H.between(-0.1, 0.35), 0.8 + this.foot(az), this.bark.top), az, () => { this.plan = 'hold'; this.act('cling', H.between(1, 2.5), 0.14); }, 1.15); this.lookTo = 0; return; }
    if (this.moving || this.timer > 0) return;
    if (this.barks > 0) { this.barks--; this.flick('bark'); if (this.barks % 3 === 2) H.call('squirrel', 'chatter', this.O[0], this.O[1], this.O[2]); this.timer = H.between(0.42, 0.75); return; }
    if (this.plan === 'return') { if ((!H.here || d > this.flight() + 1) && H.passer(this.O[0], this.O[2], 2.6) < 0) this.jumpOff(); else { this.plan = 'hold'; this.up(); } return; }
    if (H.day < 0.25 || this.soaked()) { this.plan = 'leave'; this.up(); return; }
    const r = H.rnd(); this.lookTo = close ? 1 : 0.3;
    if (close && Math.abs(off) > 1.9 && r < 0.45) { const az = wrap(b + this.side * H.between(1.35, 1.6)); this.go('climb', clamp(this.h + H.between(-0.2, 0.3), 0.8 + this.foot(az), this.bark.top), az, () => { this.lookTo = 1; this.act('cling', H.between(1.5, 3.5), 0.12); if (H.rnd() < 0.5) this.barks = 3 + Math.floor(H.rnd() * 7); }, 0.7); return; }
    if (this.calm > (close ? 7 : 2.5) && r < 0.62) { this.down(); return; } if (r < 0.8) { this.act(Math.abs(this.a) > 1.5 ? 'hang' : 'cling', H.between(1, 3)); this.flickIn = H.between(0.1, 0.8); return; }
    const up = H.rnd() < 0.5, az = wrap(this.az + H.between(-0.5, 0.5)); this.go(up ? 'climb' : 'descend', clamp(this.h + (up ? 1 : -1) * H.between(0.3, 1), 0.7 + this.foot(az), this.bark.top), az, () => { this.act(Math.abs(this.a) > 1.5 ? 'hang' : 'cling', H.between(0.8, 3), 0.14); });
  }

  // ---- body ------------------------------------------------------------------------------------------------------------
  /** Final pose of this frame, written into the bones of the herd. */
  pose(dt: number, near: boolean): void {
    const { q, base, off, E, O } = this, S = this.s, H = S.hab, rig = S.rig; sample(this.clip, this.t, base); if (this.offT < this.offD) { this.offT += dt; const u = Math.min(1, this.offT / this.offD), k = 1 - u * u * u * (u * (u * 6 - 15) + 10); for (let i = 0; i < C.ON; i++) base[i] += off[i] * k; for (let i = C.TP; i < C.NUT; i++) base[i] += off[i] * k; base[C.BELLY] += off[C.BELLY] * k; }
    q.set(base); if (this.over) { sample(this.over, this.overT, TMP); for (let i = 0; i < C.ON; i++) q[i] += TMP[i]; for (let i = C.TP; i < C.NUT; i++) q[i] += TMP[i]; q[C.BELLY] += TMP[C.BELLY]; }
    if ((this.flickIn -= dt) < 0) { const tense = this.lookTo > 0.5; this.flickIn = tense ? H.between(0.7, 2.6) : H.between(4, 14); if (!this.over && !this.moving && this.place !== AIR) this.flick(); }
    // gaze: jumps from one thing to the next, then rests; the eyes sit at the sides, so it need not face what it watches
    this.look += (this.lookTo * (this.moving ? 0.35 : 1) - this.look) * (ease1(dt * 7)); if ((this.gazeT -= dt) < 0 || this.gazeT > 9) { this.gazeT = H.between(0.35, 1.7); const own = this.lent && H.here, dx = (own ? H.px : H.cx) - O[0], dy = (own ? H.py + 1.6 : H.cy) - O[1] - 0.1, dz = (own ? H.pz : H.cz) - O[2], l = len3(dx, dy, dz) || 1, f = (E[2] * dx + E[5] * dy + E[8] * dz) / l, s = (E[0] * dx + E[3] * dy + E[6] * dz) / l, u = (E[1] * dx + E[4] * dy + E[7] * dz) / l, yaw = Math.atan2(s, f); this.ty = Math.abs(yaw) > 1.0 ? Math.sign(yaw) * Math.min(1.15, Math.abs(yaw) - 0.85) : this.id % 2 ? yaw : yaw * 0.4; this.tp = clamp(Math.asin(clamp(u, -1, 1)) * 0.7, -0.5, 0.8) + 0.05; }
    const w = 24, ey = this.ty - this.gy, ep = this.tp - this.gp; this.gvy += (ey * w * w - this.gvy * 2 * w * 0.8) * Math.min(dt, 0.03); this.gvp += (ep * w * w - this.gvp * 2 * w * 0.8) * Math.min(dt, 0.03); this.gy += this.gvy * Math.min(dt, 0.03); this.gp += this.gvp * Math.min(dt, 0.03); const L = this.look; if (L > 0.01) { q[C.HW] += (this.gy - q[C.HW]) * L; q[C.HP] += (this.gp - q[C.HP]) * L * 0.8; q[C.HR] += this.gy * -0.12 * L; q[C.S2W] += this.gy * 0.16 * L; }
    // breath: quick, and quicker after a run
    this.pant += ((this.v > 1.5 ? 1 : 0) - this.pant) * (ease1(dt * (this.v > 1.5 ? 1.2 : 0.12))); this.breath += dt * (2.2 + 2.2 * this.pant); q[C.BREATH] = sin(this.breath * 2 * PI) * (0.016 + 0.016 * this.pant);
    // the tail comes after: every link follows the one before it
    const turn = dt > 0 ? clamp(wrap(this.a - this.pa) / dt, -12, 12) : 0, rise = dt > 0 ? clamp((E[5] - this.pf) / dt, -8, 8) : 0; this.pa = this.a; this.pf = E[5]; let sw = -turn * 0.045, sp = -rise * 0.04; for (let i = 0; i < 7; i++) { const k = ease1(dt * (17 - i * 1.5)); this.lag[i] += (sw - this.lag[i]) * k; this.lag[7 + i] += (sp - this.lag[7 + i]) * k; sw = this.lag[i]; sp = this.lag[7 + i]; q[C.TW + i] += sw; q[C.TP + i] += sp; }
    if (near) this.feet(dt); else this.state.fill(0); rig.solve(q); rig.emit(S.herd.bones, this.slot, E, O[0], O[1], O[2], this.scale);
    if (near && (rig.strain > 1 || S.probe)) for (let i = 0; i < 4; i++) if (this.state[i] === 1) { // a limb that cannot reach its foothold any more lets go of it
      rig.joint(S.ends[i], P3); const j = i * 3, L = this.lock, A = this.aim, D = this.drift, X = P3[0] * this.scale, Y = P3[1] * this.scale, Z = P3[2] * this.scale, x = O[0] + E[0] * X + E[1] * Y + E[2] * Z, y = O[1] + E[3] * X + E[4] * Y + E[5] * Z, z = O[2] + E[6] * X + E[7] * Y + E[8] * Z, off = len3(x - L[j], y - L[j + 1], z - L[j + 2]); if (off > this.slip) this.slip = off;
      if (off > 0.004) { this.state[i] = 2; this.stepT[i] = 0; D[j] = x - A[j]; D[j + 1] = y - A[j + 1]; D[j + 2] = z - A[j + 2]; }
    }
  }
  /** Planted feet stay where they touched down; when the body has moved on too far they take a quick step. */
  private feet(dt: number): void {
    const { q, E, O, lock: L, drift: D, aim: A } = this, k = this.scale, H = this.s.hab, still = !this.moving && this.place !== AIR, reach = (still ? REACH : 0.034) ** 2, T = still ? 0.085 : 0.05;
    for (let i = 0; i < 4; i++) {
      const c = FOOT[i], j = i * 3, lx = q[c] * k, ly = q[c + 1] * k, lz = q[c + 2] * k; let wx = O[0] + E[0] * lx + E[1] * ly + E[2] * lz, wy = O[1] + E[3] * lx + E[4] * ly + E[5] * lz, wz = O[2] + E[6] * lx + E[7] * ly + E[8] * lz; const on = q[C.ON + i] > 0.5;
      if (this.place === GROUND) wy += clamp(H.height(wx, wz) - (O[1] + E[3] * lx + E[5] * lz), -0.05, 0.05); else if (this.place === BARK) { const sx = O[0] + E[0] * lx + E[2] * lz, sy = O[1] + E[3] * lx + E[5] * lz, sz = O[2] + E[6] * lx + E[8] * lz, p = this.bark.at(sy - this.bark.y, this.bark.side(sx, sy, sz), W3); wx = p[0] + E[1] * ly; wy = p[1] + E[4] * ly; wz = p[2] + E[7] * ly; }
      A[j] = wx; A[j + 1] = wy; A[j + 2] = wz; if (this.place === AIR) this.state[i] = 0; let s = this.state[i]; const ex = L[j] - wx, ey = L[j + 1] - wy, ez = L[j + 2] - wz, dev = ex * ex + ey * ey + ez * ez;
      if (s === 1 && (!on || dev > reach)) { s = on && dev < 0.02 ? 2 : 0; this.stepT[i] = 0; if (dev < 0.02) { D[j] = ex; D[j + 1] = ey; D[j + 2] = ez; } else D[j] = D[j + 1] = D[j + 2] = 0; }
      if (s !== 1) { this.stepT[i] += dt; const u = Math.min(1, this.stepT[i] / T), f = 1 - u * u * (3 - 2 * u), up = s === 2 ? sin(u * PI) * 0.011 : 0; wx += D[j] * f + E[1] * up; wy += D[j + 1] * f + E[4] * up; wz += D[j + 2] * f + E[7] * up; if (on && this.place !== AIR && (s === 0 || u >= 1)) { s = 1; L[j] = wx; L[j + 1] = wy; L[j + 2] = wz; } } else { wx = L[j]; wy = L[j + 1]; wz = L[j + 2]; }
      this.state[i] = s; const X = wx - O[0], Y = wy - O[1], Z = wz - O[2]; q[c] = (E[0] * X + E[3] * Y + E[6] * Z) / k; q[c + 1] = (E[1] * X + E[4] * Y + E[7] * Z) / k; q[c + 2] = (E[2] * X + E[5] * Y + E[8] * Z) / k;
    }
  }
  draw(dt: number, frame: number): void {
    if (this.place === AWAY) { this.seen = 0; this.drawn = false; return; } const S = this.s, H = S.hab, O = this.O, d = len3(O[0] - H.cx, O[1] - H.cy, O[2] - H.cz), z = d * H.zoom, vis = (d < S.range || this.lent) && H.sees(O[0], O[1] + 0.1, O[2], 0.4); this.seen = vis ? 1 : 0; if (!vis && !S.probe) { this.every = this.lively() ? 2 : 4; if (this.drawn) { this.state.fill(0); this.drawn = false; this.owed = 0; } return; }
    const lod = z < S.near && S.closeups < 2 ? 0 : z < S.mid ? 1 : 2; if (!lod) S.closeups++;
    // what is far away gets a new pose every second or third frame and is only pushed along in between
    const lively = this.lively(), every = (this.every = S.probe || this.lent || z < (lively ? 13 : 6.5) ? 1 : z < (lively ? 32 : 15) ? 2 : z < 30 || lively ? 3 : 4), D = this.drawnAt; this.owed += dt; if ((frame + this.id) % every === 0 || !this.drawn) { this.pose(this.owed, z < 14 || this.lent || S.probe); this.owed = 0; } else if (O[0] !== D[0] || O[1] !== D[1] || O[2] !== D[2]) S.herd.shift(this.slot, S.rig.n, O[0] - D[0], O[1] - D[1], O[2] - D[2]); D[0] = O[0]; D[1] = O[1]; D[2] = O[2]; this.drawn = true; if (!vis) return; if (d < 40 && this.place === GROUND) S.unseen = 0;
    const m = S.meta, taa = this.v > 0.3 || this.place === AIR ? 0.93 : 0.965, fade = this.fade >= 1 ? 0 : Math.max(0.001, 1 - this.fade); S.herd.add(m.lods, lod, this.slot, taa, H.ctx.env.wetness * 0.6, this.tone, fade); if (d < 30) S.herd.add(m.lods, Math.max(1, lod), this.slot, 1, 0, 1, 0, true);
  }
  /** Moves its place, not only its limbs. */
  private lively(): boolean { return this.moving || this.place === AIR || this.plan === 'follow'; }
  /** Those far off or out of sight think and move in longer strides, as often as they get a new pose. */
  tick(dt: number, frame: number): void { this.wait += dt; if (this.every > 1 && !this.lent && (frame + this.id) % this.every && this.place !== AWAY && this.plan !== 'chase') return; const t = this.wait; this.wait = 0; this.update(t); }
  private every = 1; private wait = 0; private drawn = false; private owed = 0; private drawnAt = new Float64Array(3);
}
/** Leans over to its left by so many radians, about the line on which its feet stand. */
function tip(E: Mat, r: number): void { const s = sin(r), c = cos(r); for (let i = 0; i < 9; i += 3) { const l = E[i], u = E[i + 1]; E[i] = l * c - u * s; E[i + 1] = u * c + l * s; } }
/** Lifts its nose by so many radians. */
function rear(E: Mat, r: number): void { const s = sin(r), c = cos(r); for (let i = 0; i < 9; i += 3) { const u = E[i + 1], f = E[i + 2]; E[i + 1] = u * c - f * s; E[i + 2] = f * c + u * s; } }
/** Columns left, up, forward. */
function axes(E: Mat, nx: number, ny: number, nz: number, fx: number, fy: number, fz: number): void { E[0] = ny * fz - nz * fy; E[3] = nz * fx - nx * fz; E[6] = nx * fy - ny * fx; E[1] = nx; E[4] = ny; E[7] = nz; E[2] = fx; E[5] = fy; E[8] = fz; }

export class Squirrels {
  readonly all: Squirrel[] = []; readonly meta: ModelMeta; readonly rig: SquirrelRig; readonly clips: Record<string, Clip>; readonly order: Clip[]; readonly ends: number[];
  /** how many there should be and are; how many may exist at this quality; metres at which they vanish and change detail */ wanted = 12; present = 0; limit = 12; range = 78; near = 4.4; mid = 13; closeups = 0; /** seconds since one could be seen on the ground */ unseen = 0; /** the test reads the feet of all */ probe = false; readonly scan: number[] = []; private scanT = 0; private chaseT = 12;
  constructor(readonly hab: Habitat, readonly herd: Herd, data: LifeData, max: number, rig?: SquirrelRig, clips?: Record<string, Clip>) {
    this.meta = data.meta.models.squirrel; this.rig = rig ?? new SquirrelRig(this.meta); this.clips = clips ?? compile(this.rig); this.order = Object.values(this.clips); const b = this.rig.bone; this.ends = [b.handL, b.handR, b.footL, b.footR]; for (let i = 0; i < max; i++) this.all.push(new Squirrel(this, i, herd.reserve(this.meta.bones.length)));
  }
  /** One for a game that finds none here: it stands there at once, so nobody may be looking. It is borrowed already. null: there are too many about. */
  bring(x: number, z: number, a: number): Squirrel | null { const q = this.all.find((o) => o.place === AWAY) ?? null; if (!q) return null; this.present++; q.appear(x, z, a); q.borrow(); return q; }
  /** The visitor was put somewhere else: start over around the new place. */
  renew(): void { this.scanT = 0; this.unseen = 6; }
  update(dt: number): void {
    const H = this.hab; if ((this.scanT -= dt) < 0) { this.scanT = 1.5; H.trunks.near(H.fx, H.fz, 74, this.scan); }
    const s = H.ctx.env.season; this.wanted = Math.round(this.limit * (s === 'autumn' ? 1 : s === 'winter' ? 0.62 : 0.8) * smooth(H.day * 1.5) * (1 - 0.72 * smooth((H.rain - 0.2) * 3)) * (1 - smooth((H.rain - 0.7) * 6)));
    this.unseen += dt; for (const o of this.all) o.tick(dt, H.frame);
    if ((this.chaseT -= dt) < 0) { this.chaseT = H.between(6, 16); for (const p of this.all) { if (p.place !== GROUND || p.lent || p.partner || p.plan !== 'live' || p.distance() < 7) continue; const l = this.all.find((o) => o !== p && !o.lent && o.place === GROUND && !o.partner && o.plan === 'live' && len2(o.x - p.x, o.z - p.z) < 5 && o.distance() > 7); if (l && l.startChase(p)) break; } }
  }
  draw(dt: number, frame: number): void { this.closeups = 0; for (const o of this.all) o.draw(dt, frame); }
}
export { GROUND, BARK, AIR, AWAY };
