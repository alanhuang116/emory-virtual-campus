import * as THREE from 'three';
import { clamp, RADIUS, smooth, SPEED, wrap, type Motor } from './motor.ts';
import { Scout } from './scout.ts';

/** How far ahead he looks along the way, and how near to a corner counts as there: on the open walk, and close round an obstacle. */
const AHEAD = 30, WIDE = 0.8, CLOSE = 0.3;

/**
 * "Walk me there": follows a way like somebody who knows it. Aims a little ahead, cuts no corner that matters, slows down for sharp ones. What stands on the way he sees before he is
 * there: he goes round it, or hops over a chain when the way round is long. Whatever the map did not know about (people, a bicycle left there) he steps round when it stops him.
 */
export class Pilot {
  /** Radians, metres per second, and whether a hop wants its full height. */ dir = 0; want = 0; high = false;
  private scout: Scout; private list: THREE.Vector3[] | null = null; /** Corners round an obstacle, before the next one of the way itself. */ private turns: number[] = []; private at = 0; private known: THREE.Vector3 | null = null; private again = -1; private drop = 0; private hops = false; private from = 0; private misses = 0; /** Nobody found a way from here. */ private lost = false; /** Corners left out one after the other. */ private given = 0; /** Where he was stopped last, and how often in a row. */ private sx = 1e9; private sz = 0; private times = 0;
  private best = 1e9; private idle = 0; private rest = 0; private hop = 0; private side = 1; private asked = false; private gx = 0; private gz = 0; private o = new THREE.Vector3(); private d = new THREE.Vector3();
  constructor(private m: Motor) { this.scout = new Scout(m.world, m); }

  /** One frame of the way. What he has behind him is taken from the list. False: he is there, or there is no way. */
  follow(l: THREE.Vector3[], dt: number, run: boolean): boolean {
    const { m, scout: g } = this, p = m.pos; if (l !== this.list) { this.list = l; this.clear(); this.misses = this.given = 0; } this.rest -= dt; this.hop -= dt;
    if (this.at < this.turns.length) { if (this.there(this.turns[this.at], this.turns[this.at + 1], CLOSE)) { this.at += 2; this.fresh(); if (this.at >= this.turns.length) { this.known = null; this.hops = false; } } }
    if (this.at >= this.turns.length) while (l.length > 1 && this.there(l[0].x, l[0].z, WIDE)) { l.shift(); this.known = null; this.lost = false; this.given = 0; this.fresh(); }
    if (!l.length) return false; const own = this.at < this.turns.length, t = l[0], tx = own ? this.turns[this.at] : t.x, tz = own ? this.turns[this.at + 1] : t.z, dx = tx - p.x, dz = tz - p.z, d = Math.hypot(dx, dz); if (!own && l.length === 1 && d < 0.35) return false;
    // look first, then walk
    if (!own && g.state !== 'busy' && m.grounded && (this.known !== t || d < this.again)) { this.known = t; this.again = d > AHEAD ? d - AHEAD * 0.8 : -1; const c = g.clear(p.x, p.y, p.z, tx, tz, AHEAD); if (c < AHEAD * 2) { this.from = c; this.round(l); } }
    if (g.state === 'busy') { const near = this.from < 2.2; g.work(near ? 400 : 200); if (g.state !== 'busy') this.answer(l); if (near) { this.want = 0; return l.length > 0; } }
    // no progress: something the map does not know, or something low
    if (d < this.best - 0.2) { this.best = d; this.idle = 0; this.asked = false; } else this.idle += dt; const ux = dx / (d || 1), uz = dz / (d || 1);
    if (this.rest <= 0 && m.grounded && ((this.hops && own) || this.idle > 0.4)) { if (this.low(ux, uz)) { m.jump(); this.hop = 0.75; this.rest = 1.2; } else if (this.idle > 0.4) { m.sidestep(this.side = -this.side); this.rest = 1.2; } }
    if (this.idle > 2 && !this.asked && !this.lost) { this.asked = true; if (Math.hypot(this.sx - p.x, this.sz - p.z) < 1.5) this.times++; else { this.sx = p.x; this.sz = p.z; this.times = 0; } if (this.times > 2) { this.lost = true; return true; } // the third time at the same spot: the map is wrong here
      this.turns.length = this.at = 0; this.from = 0.2; this.round(l); } else if (this.idle > (this.lost ? 1.3 : 4.5)) { this.clear(); if (l.length > 1 && ++this.given < 4) l.shift(); else return false; }
    let ax = ux, az = uz; const more = own && this.at + 2 < this.turns.length, nx = more ? this.turns[this.at + 2] : own ? t.x : l[1]?.x, nz = more ? this.turns[this.at + 3] : own ? t.z : l[1]?.z, near = own ? 0.9 : 2; if (nx !== undefined && d < near && !this.hops) { const ex = nx - tx, ez = nz - tz, e = Math.hypot(ex, ez) || 1, k = 0.5 * (1 - d / near); ax += (ex / e) * k; az += (ez / e) * k; }
    this.dir = Math.atan2(ax, -az); this.want = (run ? SPEED.run : SPEED.walk * 1.12) * (1 - 0.5 * smooth(0.6, 1.8, Math.abs(wrap(this.dir - m.yaw)))) * (!own && l.length === 1 ? clamp(d / 0.9, 0.35, 1) : 1); this.high = this.hop > 0; if (this.high) this.want = Math.max(this.want, 2.3); return true;
  }
  private clear(): void { this.turns.length = this.at = 0; this.known = null; this.hops = this.lost = false; this.misses = 0; this.scout.state = 'idle'; this.fresh(); }
  private fresh(): void { this.best = 1e9; this.idle = 0; this.asked = false; }
  private there(x: number, z: number, r: number): boolean { const p = this.m.pos; return Math.hypot(x - p.x, z - p.z) < r; }

  /** Asks for a way to the first place behind the obstacle where one can stand and go on. `from`: metres along the way to where it begins. */
  private round(l: THREE.Vector3[]): void {
    const { m, scout: g } = this, w = m.world, p = m.pos; let x = p.x, z = p.z, y = p.y, s = 0, free = 0; for (let i = 0; i < l.length && s < this.from + 40; i++) {
      const dx = l[i].x - x, dz = l[i].z - z, n = Math.hypot(dx, dz); for (let u = 0.5; u < n + 0.49; u += 0.5) { const k = Math.min(1, u / n), ax = x + dx * k, az = z + dz * k; y = w.floorHeight(ax, az, y + 1.2); if (s + u < this.from + 0.6) continue; if (!g.open(ax, az, y)) { free = 0; continue; } if (++free < 2 && !(i === l.length - 1 && k === 1)) { this.gx = ax; this.gz = az; this.drop = i; continue; } if (free === 1) { this.gx = ax; this.gz = az; this.drop = i; } g.ask(p.x, p.y, p.z, this.gx, this.gz); return; }
      s += n; x = l[i].x; z = l[i].z;
    } g.state = 'none'; this.answer(l);
  }
  private answer(l: THREE.Vector3[]): void {
    const { scout: g } = this; if (g.state === 'found') { this.turns.length = 0; for (const v of g.way) this.turns.push(v); this.at = 0; this.hops = g.hops; l.splice(0, Math.min(this.drop, l.length - 1)); this.known = l[0]; this.misses = this.given = 0; this.lost = false; this.fresh(); g.state = 'idle'; return; }
    g.state = 'idle'; if (++this.misses < 3) { this.from += 7; this.round(l); return; } this.misses = 0; this.lost = true; this.fresh(); this.known = l[0]; // straight on then, as far as it goes
  }
  /** Something up to the hip in front of him and nothing above it. */
  private low(x: number, z: number): boolean {
    const { m } = this, p = m.pos, w = m.world, near = RADIUS + 0.03 + 0.22 * m.speed; this.d.set(x, 0, z); const h = w.raycast(this.o.set(p.x, p.y + 0.5, p.z), this.d, near); if (!h || h.surface === 'wood') return false; return !w.raycast(this.o.set(p.x, p.y + 1, p.z), this.d, near + 0.9);
  }
}
