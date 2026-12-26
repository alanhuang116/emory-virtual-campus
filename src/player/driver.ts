import { BUS, HALF, type Coach, type Rule } from './coach.ts';
import { clamp, TICK } from './motor.ts';

/** Another vehicle: its middle, its direction, its speed and length. */
export interface Car { x: number; z: number; v: number; on: boolean; fx?: number; fz?: number; k: { len: number } }
/** What can be seen from the driver's seat. Everything but the clock may be missing. */
export interface Outlook {
  /** People near a point: x, z, vx, vz of each. */ around?(x: number, y: number, z: number, r: number, out: Float32Array): number;
  cars?(): readonly Car[]; /** This one will stand at its line: it has red, or a stop sign. */ yields?(o: Car): boolean; /** Seconds of the clock all traffic lights run by. */ clock(): number;
  /** Two stand and each waits for the other. True: this one has been taken off the street, because nobody was looking. */ wave?(o: Car): boolean;
  /** Where people cross: metres it may go until it has to stand for them, with `room` metres to the one in front; endless when all is free. */ crossing?(c: Coach, room: number): number;
  /** The visitor, when he is on foot. */ visitor?(): { x: number; z: number; vx: number; vz: number } | null;
}
/** Metres between the bumper and a stop line, somebody on the road, and the car in front. */
const LINE = 0.8, CLEAR = 2.3, GAP = 2.4;
/** Would the bus with its middle at p touch a box there? */
function touch(p: { x: number; z: number; tx: number; tz: number }, x: number, z: number, fx: number, fz: number, h: number, w: number): boolean {
  const dx = x - p.x, dz = z - p.z, c = Math.abs(fx * p.tx + fz * p.tz), s = Math.abs(fx * p.tz - fz * p.tx); return Math.abs(dx * p.tx + dz * p.tz) < HALF + h * c + w * s && Math.abs(dz * p.tx - dx * p.tz) < BUS.half + h * s + w * c && Math.abs(dx * fx + dz * fz) < h + HALF * c + BUS.half * s && Math.abs(dz * fx - dx * fz) < w + HALF * s + BUS.half * c;
}
/** The driver looks round so often: every ninth tick is ten times a second. */
const LOOK = 9, STEP = LOOK * TICK, FAR = 1e9;

/**
 * The one at the wheel. He keeps to the lights and signs, lets people cross, follows the car in front, lets others through where ways cross, and stops where he is
 * asked to. All of it ends in one number for the vehicle: the station it must not pass.
 */
export class Driver {
  /** Where the front axle shall stand to let people in or out; null: he drives on. */ halt: number | null = null; /** What he stands or brakes for. */ why = ''; /** The way across the junction ahead is his. */ go = false;
  readonly folk = new Float32Array(4 * 48); private n = 0; private rule: Rule | null = null; private line = FAR; private gate = FAR; private person = FAR; private cross = FAR; private calm = 0; private lead = FAR; private leadV = 0; private stood = 0; private green = 0; private waited = 0; private stuck = 0; private push = 0; /** The car across his way. */ private who: Car | null = null; private wide = FAR; private over = 0; /** Before a sharp turn: to which side, positive right. Nobody shall come up beside him there. */ private turn = 0; private beside = false; private near: Car[] = []; private at = { s: 0, l: 0 }; private p = { x: 0, z: 0, tx: 0, tz: 0 };
  constructor(readonly c: Coach, private eyes: Outlook) {}
  /** The vehicle was put somewhere: which line comes next? */
  begin(): void { this.n = 0; this.halt = null; this.person = this.cross = this.lead = FAR; this.calm = this.stuck = this.push = 0; this.who = null; this.wide = FAR; this.next(this.c.bumper - 0.5); this.look(); }
  private next(from: number): void {
    const { p } = this, { route } = this.c; let d = FAR; this.rule = null; for (const r of route.rules) { const q = route.mod(r.s - from); if (q < d) { d = q; this.rule = r; } } this.line = this.rule ? from + d : FAR; this.turn = 0; if (this.rule) { route.at(this.line - 4, p); const { tx, tz } = p; route.at(this.line + Math.min(24, this.rule.len + 6), p); const a = Math.atan2(tx * p.tz - tz * p.tx, tx * p.tx + tz * p.tz); this.turn = Math.abs(a) > 0.7 ? Math.sign(a) : 0; }
     this.go = false; this.stood = this.green = this.waited = 0;
  }

  /** One tick. `free` false: the doors are open. */
  step(free: boolean): void {
    if (this.n++ % LOOK === 0) this.look(); this.lead += this.leadV * TICK; const { c } = this, h = this.halt ?? FAR, w = Math.min(this.gate, this.person, this.cross, this.lead, h); c.wall = w; c.step(free); if (c.v > 0.05 || !free || w === h) this.stuck = 0; else if (w === this.lead || this.waited > 0) this.stuck += TICK; // a red light is no reason
    this.why = w > c.s + c.stopping + 8 ? '' : w === h ? 'halt' : w === this.gate ? 'line' : w === this.person ? 'person' : w === this.cross ? 'crossing' : 'car';
  }
  private look(): void { const { c } = this; c.route.fill(c.s, 14 + 2.2 * c.v, 3); this.lines(); this.people(); this.cars(); this.cross = c.s + (this.eyes.crossing?.(c, this.lead - c.s) ?? FAR); }

  // ---- lights and signs ----------------------------------------------------------------------------------------------------------------------
  private lines(): void {
    const { c } = this; if (c.bumper > this.line + 0.6) this.next(c.bumper); const r = this.rule, left = this.line - c.bumper; if (!r || left > c.stopping + 16) { this.gate = this.line - BUS.front - LINE; return; }
    if (c.v < 0.05 && left < 5) this.stood += STEP; else if (c.v > 1) this.stood = this.waited = 0; const t = r.kind === 2 ? (this.eyes.clock() + r.group * 30) % 60 : 0, need = (c.v * c.v) / (2 * Math.max(0.3, left - LINE - 0.45 * c.v)), late = need > (t < 29 && left < (28.7 - t) * c.v ? 1.25 : 2.2); // too late to stand without throwing everybody forward
    if (!this.go || (left > 0.1 && !late)) {
      let may = false; if (r.kind === 2) { this.green = t < 25 ? this.green + STEP : 0; may = t < 25 ? this.stood < 0.3 || this.green > 0.8 : t < 29 && late; } else may = r.kind === 3 || this.stood > 0.7;
      if (may && r.meets && !late) { this.waited += c.v < 0.05 ? STEP : 0; const q = this.across(r, left); may = !q || this.waited > (q > 1 ? 45 : 12); } this.go = may; // somebody has to begin
    }
    this.gate = this.go ? FAR : this.line - BUS.front - LINE; if (r.meets && left < 24 && left > -2 && this.lead > this.line && (this.go || (r.kind === 2 && (t < 25 || t > 52))) && this.across(r, left) < 2) { this.wide = this.line; this.over = this.line + r.len; }
  }
  /** He drives over the junction in thought until the tail has left it. 0: nobody there, 1: somebody will come across, 2: a car stands where the bus swings through. */
  private across(r: Rule, left: number): number {
    const { c, p, near } = this, cars = this.eyes.cars?.(); if (!cars) return 0; const route = c.route, v = Math.max(3.4, c.v), start = c.v < 1.5 ? 1 : 0; route.body(c.s, p); const { x, z, tx, tz } = p; near.length = 0; let bad = 0;
    for (const o of cars) if (o.on && o.fx !== undefined && o.fz !== undefined) { const dx = o.x - x, dz = o.z - z; if (dx * dx + dz * dz < 3600 && !(Math.abs(dz * tx - dx * tz) < 2.2 && o.fx * tx + o.fz * tz > 0.8)) near.push(o); } // those before and behind him on his own lane are no matter
    if (near.length) for (let k = Math.max(0, left); k < left + r.len + 2 * HALF; k += 1.8) {
      route.body(c.s + k, p); const t = start + k / v; for (const o of near) { const h = o.k.len / 2, fx = o.fx!, fz = o.fz!; if (o.v < 0.7) { if (touch(p, o.x, o.z, fx, fz, h + 0.1, 0.98)) { this.who = o; return 2; } } else if (t < 6 && !this.eyes.yields?.(o)) { const m = o.v * (t + 0.1); if (touch(p, o.x + fx * m, o.z + fz * m, fx, fz, h + 0.8 * o.v, 1.1)) bad = 1; } }
    } return bad;
  }

  // ---- people --------------------------------------------------------------------------------------------------------------------------------
  /** He drives ahead in thought, everybody goes on as he goes: where would the bus touch somebody first? */
  private people(): void {
    const { c, p, folk } = this, route = c.route, far = Math.min(44, c.stopping + 11); route.at(c.bumper + far * 0.45, p); let n = this.eyes.around?.(p.x, c.level, p.z, far * 0.6 + 9, folk) ?? 0; const me = this.eyes.visitor?.(); if (me && n < 47) { folk[n * 4] = me.x; folk[n * 4 + 1] = me.z; folk[n * 4 + 2] = me.vx; folk[n * 4 + 3] = me.vz; n++; }
    let wall = FAR, slow = Infinity; if (n) {
      const v = Math.max(1.8, c.v), begin = c.v < 0.5 ? 0.6 : 0, all = n; for (let k = 0; k <= far && wall === FAR; k += 1.5) {
        const t = begin + k / v; if (t > 7) break; route.body(c.s + k, p); for (let i = 0; i < all; i++) {
          const j = i * 4, w = Math.abs(folk[j + 2]) + Math.abs(folk[j + 3]) > 0.35, dx = folk[j] + folk[j + 2] * t - p.x, dz = folk[j + 1] + folk[j + 3] * t - p.z, f = dx * p.tx + dz * p.tz, l = Math.abs(dz * p.tx - dx * p.tz) - BUS.half, m = w ? 0.4 + 0.06 * t : 0.27; if (Math.abs(f) > HALF + m || l > 1.1) continue;
          if (l < m && (k > 0 || f > HALF - 0.4)) wall = Math.min(wall, k ? c.s + k - (f > HALF - 1.7 ? CLEAR : 1) : c.s - 1); else if (f > -2 && k < 1.6 * c.v + 4) slow = Math.min(slow, l < 0.65 ? 3.6 : 6.5); // close beside: slowly
        }
      }
      if (wall < FAR) for (const q of route.cross) { const k = c.s + route.ahead(c.s, q); if (Math.abs(k - wall - BUS.front - CLEAR) < 3.4 && k > c.bumper) wall = Math.min(wall, k - 2.2 - BUS.front); } // on a crossing he stands before the crossing
    }
    if (wall < FAR || (this.calm -= STEP) <= 0) this.person = wall; if (wall < FAR) this.calm = 0.5; c.slow = slow;
  }

  // ---- other vehicles ------------------------------------------------------------------------------------------------------------------------
  private cars(): void {
    const { c, at, p } = this, route = c.route; this.lead = FAR; this.leadV = 0; if (this.stuck > 6 && this.who && this.eyes.wave?.(this.who)) this.stuck = 0; if (this.stuck > 22 && this.who) { this.push = 6; this.stuck = 0; } this.push -= STEP; if (this.push > 0) c.slow = Math.min(c.slow, 1.6); if (this.waited <= 0) this.who = null; // better once slowly past somebody's paint than for ever in the way
    const l = this.eyes.cars?.(); if (!l) return; const far = c.stopping + 22;
    route.body(c.s, p); const { x, z, tx, tz } = p; this.beside = false; for (const o of l) {
      if (!o.on) continue; const ex = o.x - x, ez = o.z - z, e = ex * tx + ez * tz, side = (ez * tx - ex * tz) * this.turn; if (e > -8.5 && e < 5 && side > 1.9 && side < 5.5) this.beside = true; route.at(c.bumper, p); const dx = o.x - p.x, dz = o.z - p.z, f = dx * p.tx + dz * p.tz; if (dx * dx + dz * dz > (far + 6) ** 2 || f < -9) continue; route.locate(o.x, o.z, c.bumper - 9, c.bumper + far, at); route.at(at.s, p); const fx = o.fx ?? p.tx, fz = o.fz ?? p.tz, dot = clamp(fx * p.tx + fz * p.tz, -1, 1), h = o.k.len / 2, back = at.s - h;
      if (dot > 0.6 && back > c.bumper - 1.5 && Math.abs(at.l) - 0.95 * dot - h * Math.sqrt(1 - dot * dot) < BUS.half + 0.2) { const v = o.v * dot, wall = back - GAP - BUS.front + 0.45 * v * v; if (wall < this.lead) { this.lead = wall; this.leadV = v; if (this.waited <= 0) this.who = null; } continue; }
      if (this.push > 0 || (Math.abs(dot) > 0.5 && Math.abs(at.l) > 2.2 && o.v > 0.7)) continue; // it keeps to its own side
      const run = o.v < 0.7 ? c.stopping + 6 : Math.min(c.stopping + 6, 3 * Math.max(2.5, c.v)); for (let k = 1; k < run; k += 1.5) { const t = o.v < 0.7 ? 0 : k / Math.max(2.5, c.v); route.body(c.s + k, p); const m = o.v < 0.7 ? 0.05 : 0.25; if (!touch(p, o.x + fx * o.v * t, o.z + fz * o.v * t, fx, fz, h + m, 0.93 + m)) continue; const wall = c.s + k - 1.6; if (wall < this.lead) { this.lead = wall; this.leadV = 0; this.who = o; } break; }
    }
  }
  /** The places the other cars keep off: the bus itself, the road it needs next, and the whole of a junction it swings through. Returns how many of the list are used. */
  claim(l: { x: number; z: number; r: number }[]): number {
    const { c, p } = this, route = c.route; let n = 0; const wait = c.v < 0.05 && this.stuck > 5, r = wait ? 0.7 : 1, put = (k: number): void => { const o = (l[n] ??= { x: 0, z: 0, r }); o.x = p.x + p.tx * k; o.z = p.z + p.tz * k; o.r = r; n++; }, END = HALF - 1.2; route.body(c.s, p); for (let k = -END; k < END + 0.1; k += END / 2) put(k); if (this.turn && !this.beside && this.line - c.bumper < 32) for (let k = -4; k < 3; k += 3) { put(k); const o = l[n - 1]; o.x -= p.tz * 3.2 * this.turn; o.z += p.tx * 3.2 * this.turn; }
    if (this.wide < FAR) { if (c.s - BUS.base - BUS.rear > this.over) this.wide = FAR; else if (!wait) for (let s = Math.max(c.s + 2, this.wide); s < this.over + HALF; s += 2.9) { route.body(s, p); put(END); put(-END); } } if (wait) return n; // two who wait for each other wait forever: one of them makes himself small
    const end = Math.min(c.s + 2 + 1.7 * c.v, c.s + 15, this.gate, this.person, this.cross, this.lead - 1.2, this.halt ?? FAR); for (let s = c.s + 1.6; s < end; s += 2.3) { route.body(s, p); put(END); } return n;
  }
}
