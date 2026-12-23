import { Vector3 } from 'three';
import { Chair, type Doing } from './chair.ts';
import { Mask } from './poses.ts';
import type { Agent, Sim } from './npc.ts';

/**
 * Somebody who is out in a wheelchair: how they follow a way, stand on the ground, stop for the visitor and rest.  What hands, back and wheels do is in chair.ts; which ways
 * they can take, and where on them, was surveyed on the real ground (tools/characters/wheels.mjs).
 */

/** Who has been looked at from all sides in the chair: nothing of their clothes gets between the wheels. */
export const SEATED: ReadonlySet<string> = new Set('f01 f03 f05 f07 f08 f14 f15 f17 f31 f35 f36 m01 m02 m04 m06 m07 m09 m10 m11 m12 m16 m17 m18 m20 m21 m22 m24 m26 m27 m28 m29 p03 p13 p14 p19 p20 p21 p26 p28 p29 p30'.split(' '));
/** Room for so many chairs in the table of things. */
export const CHAIRS = 2;

const SOFT: ReadonlySet<string> = new Set(['grass', 'turf', 'mulch', 'water', 'dirt', 'gravel']), TAU = Math.PI * 2, clamp = (x: number, a: number, b: number) => (x < a ? a : x > b ? b : x), wrap = (a: number) => a - TAU * Math.round(a / TAU), damp = (a: number, b: number, k: number, dt: number) => a + (b - a) * (1 - Math.exp(-k * dt)), soft = (t: number) => t * t * (3 - 2 * t);
/** Places of the wheels: metres to the side and ahead of the middle between the large ones; how much higher a step may be that far from the middle of a wheel before the wheel feels it. */
const SIDE = 0.281, SMALL = 0.207, AHEAD = 0.30, BIG: readonly (readonly [number, number])[] = [[0, 0], [0.06, 0.006], [0.12, 0.0246], [-0.06, 0.006], [-0.12, 0.0246]], LITTLE: readonly (readonly [number, number])[] = [[0, 0], [0.03, 0.0075], [-0.03, 0.0075]];

export class Wheels {
  /** How many may be out at the same time; 0 until the chair has been loaded. */ most = 0;
  /** Those who are out, each with the number of their chair; null: free. */ readonly out: (Agent | null)[] = Array.from({ length: CHAIRS }, () => null);
  /** Measures how far the arms of this body reach on the rims; set by the crowd. */ fit: (a: Agent, c: Chair) => void = () => {};
  private next = 0;
  constructor(private sim: Sim) {}

  /** Another one may set out now. */
  get due(): boolean { let n = 0; for (const a of this.out) if (a) n++; return n < this.most && this.sim.time >= this.next && !!this.sim.graph?.rolling; }
  /** Somebody takes a chair. */
  take(a: Agent): Chair | null {
    const i = this.out.indexOf(null); if (i < 0) return null; const c = new Chair(a.mood); a.chair = c; c.slot = i; c.tired = 30 + this.sim.rnd() * 110; this.out[i] = a; this.fit(a, c); c.start(a.pace); return c;
  }
  /** Gone, or somebody else by now: the chair is free, and after a while another one comes. */
  tidy(): void { for (let i = 0; i < this.out.length; i++) { const a = this.out[i]; if (a && (!a.alive || a.chair?.slot !== i)) { this.out[i] = null; this.next = this.sim.time + 25 + this.sim.rnd() * 60; } } }

  /** Now and then somebody who is alone stops for a while, where the way is wide, and has a look round or at the phone. Whoever cannot get on for long goes back. */
  tire(a: Agent, dt: number): void {
    const s = this.sim, g = s.graph!, c = a.chair!, e = a.edge; c.stuck = a.slow < 0.3 && c.v < 0.05 ? c.stuck + dt : Math.max(0, c.stuck - dt * 2); if (c.stuck > 9) { c.stuck = 0; a.dir = -a.dir; a.next = -a.dir * (e + 1); s.replan(a); }
    if (a.group || (c.tired -= dt) > 0 || g.cross[e] || g.width[e] < 2 || a.s < 4 || g.len[e] - a.s < 4 || Math.abs(c.climb) > 0.02) return; c.tired = 90 + s.rnd() * 160; a.pause = 12 + s.rnd() * 24; c.phone = s.rnd() < 0.6;
  }

  /** No way on: they stop, alone they look about for a while, and go back. Whoever comes to such an end again within a few steps leaves as soon as nobody looks. */
  back(a: Agent): void { const c = a.chair!; if (Math.hypot(a.x - c.endX, a.z - c.endZ) < 12) a.goal = -1; c.endX = a.x; c.endZ = a.z; if (!a.group) a.pause = 5 + this.sim.rnd() * 14; }

  // ---- can it be done ----------------------------------------------------------------------------------------------------------------------
  private was = new Float32Array(4); private now = new Float32Array(4); private probe = new Vector3();
  private stand(q: Agent, to: Float32Array): boolean { const w = this.sim.world, s = Math.sin(q.yaw), k = Math.cos(q.yaw); for (let i = 0; i < 4; i++) { const l = (i < 2 ? SIDE : SMALL) * (i & 1 ? -1 : 1), f = i < 2 ? 0 : AHEAD, x = q.x + k * l + s * f, z = q.z - s * l + k * f, e = Math.sign(l) * 0.03; to[i] = w.floorHeight(x, z, q.y + 0.45); if (SOFT.has(w.surfaceAt(x + k * e, z - s * e))) return false; } return true; }
  begin(q: Agent): void { this.stand(q, this.was); }
  /** Somebody moves on to this place, in thought: no kerb, no lawn, no post and no steep slope under or beside the wheels. */
  passes(q: Agent, i: number): boolean {
    const { was, now } = this; if (!this.stand(q, now)) return false; for (let j = 0; j < 4; j++) { if (Math.abs(now[j] - was[j]) > 0.024) return false; was[j] = now[j]; } const y = (now[0] + now[1]) / 2; if (Math.abs((now[2] + now[3]) / 2 - y) > 0.036 || Math.abs(now[0] - now[1]) > 0.042) return false; q.y = y; if (i % 3) return true;
    const p = this.probe.set(q.x + Math.sin(q.yaw) * 0.08, y + 0.03, q.z + Math.cos(q.yaw) * 0.08), { x, z } = p; return !this.sim.world.resolveCapsule(p, 0.4, 1.3) || Math.hypot(p.x - x, p.z - z) < 0.02;
  }
  /** Room to turn on the spot. */
  spins(q: Agent): boolean { const p = this.probe.set(q.x, q.y + 0.03, q.z), { x, z } = p; return !this.sim.world.resolveCapsule(p, 0.58, 1.3) || Math.hypot(p.x - x, p.z - z) < 0.02; }

  // ---- other people ------------------------------------------------------------------------------------------------------------------------------
  private slowTo = 1; private readonly them = new Float32Array(12); private n = 0; private far = 0; private fx = 0; private fz = 0; private x0 = 0; private z0 = 0;
  look(a: Agent): void { const g = this.sim.graph!, n = g.start(a.edge, a.dir); this.slowTo = 1; this.n = 0; this.far = 0; this.fx = g.ux[a.edge] * a.dir; this.fz = g.uz[a.edge] * a.dir; this.x0 = g.nx[n]; this.z0 = g.nz[n]; }
  /** One more body near a chair. Whoever is right ahead makes it slower, and it stops half a metre in front of them; whoever stands or dawdles on the way is remembered: how far right of the middle. */
  heed(a: Agent, dx: number, dz: number, vx: number, vz: number): void {
    const s = Math.sin(a.yaw), k = Math.cos(a.yaw), al = dx * s + dz * k, la = Math.abs(dz * s - dx * k); if (al > 0.2 && al < 2.4 && la < 0.6) this.slowTo = Math.min(this.slowTo, clamp((al - 1.3) / 0.8 + (vx * s + vz * k) / Math.max(0.6, a.pace) + Math.max(0, la - 0.42) * 6, 0, 1));
    if (vx * vx + vz * vz > 0.16 || this.n >= this.them.length) return; const x = a.x + dx - this.x0, z = a.z + dz - this.z0, on = x * this.fx + z * this.fz - a.s; if (on > -0.55 && on < 4.5) { this.them[this.n++] = z * this.fx - x * this.fz; this.far = Math.max(this.far, on); }
  }
  /** Where to pass those who stand on the way: on the lane that is nearest to where they are and leaves everybody 80 cm. `own`: the lane they keep otherwise. Without room, and close to a corner, which was tried in thought for the usual lane only, they stop (tire: and turn round after a while). Returns how fast they may go. */
  way(a: Agent, own: number): number {
    const c = a.chair!, g = this.sim.graph!, { them, n } = this, GAP = 0.8, ok = (o: number): boolean => { for (let i = 0; i < n; i++) if (Math.abs(them[i] - o) < GAP - 0.02) return false; return true; }; if (!n || ok(own) || (c.past !== c.past && (a.s < 1.5 || a.s + this.far > g.len[a.edge] - 4.7)) || !g.lane(a.edge, a.dir)) { c.past = NaN; return this.slowTo; }
    const lo = g.lo, hi = g.hi, at = (a.z - this.z0) * this.fx - (a.x - this.x0) * this.fz; let best = NaN, d = 1e9; for (let i = 0; i < n; i++) for (let k = -1; k < 2; k += 2) { const o = them[i] + k * GAP, q = Math.abs(o - at) - (Math.abs(o - c.past) < 0.3 ? 0.5 : 0); if (o >= lo && o <= hi && q < d && ok(o)) { d = q; best = o; } } c.past = best; return this.slowTo;
  }

  // ---- on the way ---------------------------------------------------------------------------------------------------------------------------
  /** Towards a point a little ahead. Nobody turns a corner of more than a right angle in one go: they stop and turn on the spot. */
  drive(a: Agent, tx: number, tz: number, want: number, dt: number): void {
    const c = a.chair!, dx = tx - a.x, dz = tz - a.z, L = Math.max(0.6, Math.hypot(dx, dz)), turn = wrap(Math.atan2(dx, dz) - a.yaw), off = Math.abs(turn), still = c.v < 0.05; let bend = 0, spin = 0;
    if (want > 0) {
      if (off > 1.6 || (still && off > (a.slow < 0.25 ? 0.1 : 0.5))) { if (still) spin = turn; want = 0; } else { bend = clamp((2 * Math.max(c.v, 0.4) * Math.sin(turn)) / L, -1.3, 1.3); want *= (1 - 0.5 * Math.min(1, off / 1.2)) * (1 - 0.4 * clamp(c.climb / 0.08, 0, 1)); }
    }
    want *= a.slow; if (want > 0 && want < 0.3) want = a.slow < 0.25 ? 0 : 0.3; this.go(a, c, want, bend, spin, dt);
  }
  /** The visitor talks to them: they stop, turn to him, and their hands are free. */
  face(a: Agent, dt: number): void {
    const s = this.sim, c = a.chair!, turn = wrap(Math.atan2(s.px - a.x, s.pz - a.z) - a.yaw), C = s.clips[a.gender]; this.go(a, c, 0, 0, c.v < 0.02 && Math.abs(turn) > 0.45 ? turn : 0, dt);
    if (c.free > 0.5 && a.talking > 0.6) { if (a.over !== C.talk && a.over !== C.talk2) s.overlay(a, s.rnd() < 0.5 ? C.talk : C.talk2, Mask.Arms); } else if (a.talking <= 0 && (a.over === C.talk || a.over === C.talk2)) a.overOn = false;
  }
  private go(a: Agent, c: Chair, want: number, bend: number, spin: number, dt: number): void {
    const was: Doing = c.doing; for (let left = dt; left > 1e-6; left -= 1 / 30) { const t = Math.min(left, 1 / 30); c.step(t, want, bend, c.climb, spin); a.yaw = wrap(a.yaw + c.w * t); a.x += Math.sin(a.yaw) * c.v * t; a.z += Math.cos(a.yaw) * c.v * t; if (was === 'rest') spin = 0; }
    a.speed = c.v === 0 && a.speed < 0.04 ? 0 : damp(a.speed, c.v, 3.5, dt); this.lie(a, c, dt);
    if (c.doing !== 'rest') a.overOn = false; else if (c.phone && c.free > 0.85 && a.pause > 4 && !a.held) { c.phone = false; this.sim.usePhone(a, this.sim.rnd() < 0.8); } else if (a.pause <= 0.6 && !a.held) a.overOn = false; const w = a.over ? soft(a.ow) * (a.mask === Mask.Arms ? 0.8 : 1) : 0; c.away[1] = w; c.away[0] = a.mask === Mask.RightArm ? 0 : w;
  }
  /** On its four wheels: how high the middle is, how the chair leans, how steep it is ahead. A wheel does not feel a gap, and it climbs a small step before its middle is there. */
  lie(a: Agent, c: Chair, dt: number): void {
    const w = this.sim.world, s = Math.sin(a.yaw), k = Math.cos(a.yaw), top = a.y + 0.45, near = a.dist < 45, at = (l: number, f: number, R: typeof BIG): number => { let y = -1e9; const n = near ? R.length : 1; for (let i = 0; i < n; i++) { const g = f + R[i][0], h = w.floorHeight(a.x + k * l + s * g, a.z - s * l + k * g, top) - R[i][1]; if (h > y) y = h; } return y; };
    const l = at(SIDE, 0, BIG), r = at(-SIDE, 0, BIG), f = (at(SMALL, AHEAD, LITTLE) + at(-SMALL, AHEAD, LITTLE)) / 2, y = (l + r) / 2, side = clamp((l - r) / (2 * SIDE), -0.25, 0.25), up = clamp((f - y) / AHEAD, -0.3, 0.3), q = c.laid ? 1 - Math.exp(-24 * dt) : 1; c.laid = true; c.side += (side - c.side) * q; c.up += (up - c.up) * q;
    a.y += (y - a.y) * q; a.floor = a.y; c.climb = c.up / Math.sqrt(1 + c.up * c.up); const gx = k * c.side + s * c.up, gz = -s * c.side + k * c.up, n = 1 / Math.sqrt(1 + gx * gx + gz * gz); a.tiltX = -gx * n; a.tiltZ = -gz * n;
  }
}
