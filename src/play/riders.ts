import type { CrowdSystem } from '../characters/crowd.ts';
import type { Outfit } from '../characters/data.ts';
import type { Agent } from '../characters/npc.ts';
import type { Helm, Part, Ride } from '../characters/stage.ts';
import { Mask } from '../characters/poses.ts';
import { rush } from '../characters/town.ts';
import type { GameContext, GameSystem, QualitySettings, QualityTier } from '../core/types.ts';
import type { Car, Traffic } from '../world/props/traffic.ts';

/** A place in a vehicle's own frame (−Z ahead, +X to the right): x, height of the cushion, z, and where one looks from there, degrees clockwise from straight ahead. */
export type Place = readonly [number, number, number, number];
/** A driver's place: seat; middle of the steering wheel, its radius, and how far its axis leans back from upright; how much further back than on a bench he sits; how far below the cushion and ahead of the hips his heels rest; how big he may be; what he wears. */
export interface Cab { seat: Place; wheel: readonly [number, number, number]; rim: number; lean: number; lie?: number; heels: readonly [number, number]; most?: number; look?: Outfit }
export type Casting = Pick<CrowdSystem, 'passenger' | 'sim'>;
type V = [number, number, number];
interface Rider { part: Part; seat: Ride; at: Place; /** Number of the seat. */ k: number; /** Who sits beside them and belongs to them, and which of the two decides what both do. */ mate: Rider | null; first: boolean; /** Seconds until they do something else; how often it is somebody's turn to speak before they fall silent. */ wait: number; turns: number; /** What they look at: in the vehicle's frame, and in the world. */ spot: V | null; eye: { x: number; y: number; z: number } }

/** The one who drives a campus shuttle, in the shirt all of them wear (numbers of tools/props/shuttle.py). */
export const SHUTTLE: Cab = { seat: [-0.66, 0.79, -4.17, 0], wheel: [-0.66, 1.1, -4.585], rim: 0.225, lean: 0.44, lie: 0.05, heels: [0.43, 0.56], most: 1, look: { top: '#9fb4cc', bottom: '#1c2331' } };
/** The front seats of the cars (`FRONT` and `interior` in tools/props/vehicles.py): height of the cushion, the hips, the wheel, how far the back rest leans. */
const car = (y: number, z: number, h: number, lie: number): Cab => ({ seat: [-0.36, y, z, 0], wheel: [-0.37, h, z - 0.37], rim: 0.18, lean: 1.135, lie, heels: [0.16, 0.74], most: 0.95 });
const CARS: Record<string, Cab> = { sedan: car(0.46, -0.13, 0.93, 0.2), csuv: car(0.66, -0.01, 1.1, 0.13), ev: car(0.56, -0.01, 1, 0.17), pickup: car(0.86, -0.42, 1.3, 0.11) };
/** Over the cushion: the eyes. Under it: the floor. The row behind the rear door has a panel half a metre in front of it: there one draws the feet back. */
const EYE = 0.78, FLOOR = 0.455, DOOR = 1.13, TUCKED: readonly [number, number] = [FLOOR, 0.2];
/** People are wider than the seats of a bus: beside a wall one sits a little towards the aisle, and whoever is beside them does too. */
const inward = ([x, y, z, h]: Place): Place => { const a = Math.abs(x); return [h ? x : x - Math.sign(x) * (a > 0.96 || (a > 0.5 && a < 0.7) ? 0.1 : a > 0.9 ? 0.05 : 0.02), y, z, h]; };

/**
 * Who sits where when `n` people ride: first of all beside a window, most of them alone, some two and two. Pairs of numbers: the seat, and the seat of the one they belong to or −1.
 * `free`: seats that stay empty, and with them those one would have to climb over.
 */
export function seating(seats: readonly Place[], n: number, rnd: () => number, free: ReadonlySet<number> = new Set()): [number, number][] {
  const units: { w: number; i: number; k: number }[] = []; seats.forEach(([x, , z, h], w) => {
    if (h === 0 && Math.abs(x) < 0.85 && x !== 0) return; let i = -1; if (h === 0 && x !== 0) seats.forEach((q, j) => { if (j !== w && q[3] === 0 && q[0] * x > 0 && Math.abs(q[2] - z) < 0.15) i = j; }); if (!free.has(w) && !(i >= 0 && free.has(i))) units.push({ w, i, k: rnd() + (h ? 0.45 : x === 0 ? 0.6 : 0) }); // benches along the wall fill last
  });
  units.sort((a, b) => a.k - b.k); const out: [number, number][] = [], later: number[] = []; for (const u of units) { if (out.length >= n) break; if (u.i >= 0 && n - out.length > 1 && rnd() < 0.34) out.push([u.w, u.i], [u.i, u.w]); else { out.push([u.w, -1]); if (u.i >= 0) later.push(u.i); } }
  while (out.length < n && later.length) out.push([later.shift()!, -1]); return out;
}

/** Everybody in one vehicle: the driver, and passengers who look about, look out of the window, read their phone, or talk to whom they are with. */
export class Crew {
  readonly list: Rider[] = []; private helm: Helm = { x: 0, y: 0, z: 0, rim: 0, lean: 0, turn: 0 }; private driver: Rider | null = null; /** Somebody in front of the bumper: he looks at them. */ private who: { x: number; y: number; z: number } | null = null; private mirror = 4; private side = 0; private no = 0;
  constructor(readonly id: string, private crowd: Casting, private seats: readonly Place[], private cab: Cab | null) {}
  private add(at: Place, k: number, helm: Helm | null, o: Parameters<Casting['passenger']>[3], lie?: number, heels?: Cab['heels']): Rider | null {
    const seat: Ride = { x: 0, y: 0, z: 0, heading: 0, nx: 0, nz: 0, lie, drop: heels ? heels[0] : FLOOR, ahead: heels?.[1] }, r: Rider = { part: null as unknown as Part, seat, at, k, mate: null, first: true, wait: this.crowd.sim.rnd() * 3, turns: 0, spot: null, eye: { x: 0, y: 0, z: 0 } }; if (!this.m) return null; this.put(r); const part = this.crowd.passenger(`${this.id}-${this.no++}`, seat, helm, o); if (!part) return null; r.part = part; this.list.push(r); return r;
  }
  /** Somebody at the wheel. */
  drive(staff: boolean): boolean { const c = this.cab; if (!c || this.driver) return false; this.helm.rim = c.rim; this.helm.lean = c.lean; this.steer(0); const r = (this.driver = this.add(c.seat, -1, this.helm, { staff, look: c.look, most: c.most }, c.lie, c.heels)); if (r) { r.spot = [0, 1.4, -30]; r.part.face(r.eye); } return r !== null; }
  /** Beside the driver of a car. */
  beside(): boolean { const c = this.cab; return !!c && this.add([-c.seat[0], c.seat[1], c.seat[2], 0], -2, null, { most: c.most }, c.lie, c.heels) !== null; }
  /** Somebody on seat k, together with the one on seat `mate`, if they are there already. */
  sit(k: number, mate: number): boolean {
    const at = inward(this.seats[k]), r = this.add(at, k, null, { legs: at[3] !== 0 || at[0] === 0 }, 0, !at[3] && at[0] > 0 && Math.abs(at[2] - DOOR) < 0.1 ? TUCKED : undefined); if (!r) return false; if (!at[3] && at[0]) r.part.free = at[0] > 0 ? Mask.LeftArm : Mask.RightArm; const m = mate < 0 ? undefined : this.list.find((q) => q.k === mate); if (m) { r.mate = m; m.mate = r; r.first = false; m.wait = 0; } return true;
  }

  // ---- every frame ------------------------------------------------------------------------------------------------------------------------------
  private m: ArrayLike<number> | null = null; private o = 0; private h = 0;
  private world(x: number, y: number, z: number, out: { x: number; y: number; z: number }): void { const m = this.m!, o = this.o; out.x = m[o] * x + m[o + 1] * y + m[o + 2] * z + m[o + 3]; out.y = m[o + 4] * x + m[o + 5] * y + m[o + 6] * z + m[o + 7]; out.z = m[o + 8] * x + m[o + 9] * y + m[o + 10] * z + m[o + 11]; }
  private put(r: Rider): void { const s = r.seat, a = r.at; this.world(a[0], a[1], a[2], s); s.heading = this.h + a[3]; s.nx = this.m![this.o + 1]; s.nz = this.m![this.o + 9]; if (r.spot) this.world(r.spot[0], r.spot[1], r.spot[2], r.eye); }
  private steer(turn: number): void { const w = this.cab!.wheel; this.world(w[0], w[1], w[2], this.helm); this.helm.turn = turn; }
  /** Where the vehicle is now: three rows of four numbers in `m`, from number `o` on. `turn`: of its steering wheel, radians to the left. `bend`: of the front wheels, to the right. */
  place(m: ArrayLike<number>, o: number, turn: number, bend: number): void {
    this.m = m; this.o = o; this.h = (Math.atan2(-m[o + 2], m[o + 10]) * 180) / Math.PI; const d = this.driver; if (d?.spot) { const g = bend * 1.5 + this.side; d.spot[0] = 30 * Math.sin(g); d.spot[2] = -30 * Math.cos(g); } for (const r of this.list) this.put(r); if (d) { this.steer(turn); const w = this.who; if (w) { d.eye.x = w.x; d.eye.y = w.y + 1.45; d.eye.z = w.z; } }
  }
  /** He lets them pass, and looks at them meanwhile. */
  heed(who: { x: number; y: number; z: number } | null): void { this.who = who; }
  live(dt: number): void {
    if (this.driver && (this.mirror -= dt) < 0) { const r = this.crowd.sim.rnd; this.side = this.side ? 0 : r() < 0.6 ? -0.62 : 0.8; this.mirror = this.side ? 0.6 + r() * 0.5 : 5 + r() * 12; } // now and then a look into a mirror
    for (const r of this.list) if (r !== this.driver && (r.wait -= dt) < 0) { if (!r.mate) this.alone(r); else if (r.first) this.pair(r, r.mate); else r.wait = 1e9; }
  }
  private look(r: Rider, at: V | null): void { r.spot = at; if (at) this.put(r); r.part.face(at ? r.eye : null); }
  private alone(r: Rider): void {
    const s = this.crowd.sim, a = r.part.a, q = s.rnd(), [x, y, z, h] = r.at, out = x > 0 ? 1 : -1; r.wait = 9 + s.rnd() * 30; a.overOn = false; this.look(r, null); if (q < 0.45) s.usePhone(a, true); else if (q < 0.76) this.look(r, h ? [x - 9, y + EYE, z + (s.rnd() - 0.5) * 7] : [x + out * 7, y + EYE - 0.1, z - 2.5 - s.rnd() * 6]); else r.wait *= 0.6;
  }
  private pair(r: Rider, m: Rider): void {
    const s = this.crowd.sim; if (r.turns <= 0 && r.turns > -1) { r.turns = -1; this.alone(r); this.alone(m); r.wait = Math.min(r.wait, 22); return; } if (r.turns < 0) { r.turns = 3 + Math.floor(s.rnd() * 7); for (const p of [r, m]) if (s.prop(p.part.a).startsWith('phone')) p.part.a.overOn = false; }
    const t = 1.6 + s.rnd() * 4.4, [who, other] = r.turns-- & 1 ? [r, m] : [m, r], to = (a: Rider, b: Rider): void => this.look(a, [b.at[0], b.at[1] + EYE, b.at[2] - 0.05]); if (s.rnd() < 0.75) to(who, other); else this.look(who, null); to(other, who); who.part.speak(t); if (s.rnd() < 0.3) void other.part.move(s.rnd() < 0.7 ? 'nod' : 'laugh'); r.wait = t + 0.2 + s.rnd() * 0.9;
  }
  leave(): void { for (const r of this.list) r.part.release(); this.list.length = 0; this.driver = this.who = null; }
}

/** What a tier can afford: people in vehicles at once, passengers of a full shuttle, metres from the lens within which there is somebody in a shuttle and in a car (a little farther than one can look through their panes), and cars at once. */
const MOST: Record<QualityTier, readonly [number, number, number, number, number]> = { mini: [5, 4, 22, 0, 0], low: [9, 6, 34, 0, 0], medium: [20, 10, 52, 15, 3], high: [34, 14, 74, 21, 5], ultra: [54, 18, 100, 29, 8] };
/** How full a shuttle is, 0 … 1: with the hour, more when classes change, and never two alike. */
export const crowded = (busy: number, hour: number, rnd: () => number): number => Math.min(1, busy * (0.3 + 0.6 * rnd()) + 0.45 * rush(hour));
interface Load { crew: Crew; bus: boolean; stay: number; /** Who is still to come, the driver first (seat −1); seconds until the next try when nobody was free. */ todo: [number, number][]; rest: number; look: number }

/**
 * Somebody at every wheel, and passengers in the shuttles. They are people of the crowd on seats that move: they get in while the vehicle is still too far away to look through its panes,
 * and leave it when it is that far away again, so nobody is seen to come or go.
 */
export class RidersSystem implements GameSystem {
  readonly name = 'riders'; /** How many there are, and in how many vehicles. */ readonly stats = { people: 0, vehicles: 0, ms: 0 }; private loads = new Map<Car, Load>(); private ctx!: GameContext; private no = 0; private cars = 0; private found: Agent | null = null; private best = 0; private hx = 0; private hz = 0;
  constructor(private traffic: Traffic, private crowd: Casting) {}
  async init(ctx: GameContext): Promise<void> { this.ctx = ctx; }
  setQuality(_q: QualitySettings): void { for (const [c, l] of this.loads) this.end(c, l); }
  private end(c: Car, l: Load): void { l.crew.leave(); c.crew = 0; if (!l.bus) this.cars--; this.loads.delete(c); }
  private begin(c: Car, bus: boolean): void {
    const T = this.traffic, M = MOST[this.ctx.quality.tier], rnd = this.crowd.sim.rnd, room = M[0] - this.stats.people - 1; if (room < 0 || (!bus && (this.cars >= M[4] || !CARS[c.k.name]))) return; const crew = new Crew(`ride-${this.no++}`, this.crowd, bus ? T.cushions : [], bus ? SHUTTLE : CARS[c.k.name]); if (!bus) this.cars++; c.crew = 1; // from now on it has its exact place
    this.loads.set(c, { crew, bus, stay: c.stay, look: rnd() * 0.4, rest: 0, todo: [[-1, -1], ...(bus ? seating(T.cushions, Math.min(room, Math.round(M[1] * crowded(T.busy, this.ctx.env.hour, rnd))), rnd) : rnd() < 0.3 && room > 0 ? ([[-2, -1]] as [number, number][]) : [])] }); this.stats.people += 1;
  }
  update(dt: number): void {
    const t0 = performance.now(), T = this.traffic, D = T.drawn, M = MOST[this.ctx.quality.tier], cam = this.ctx.camera.position; let make = 3, people = 0;
    for (const c of T.list) {
      const bus = c.k.name === 'bus', far = bus ? M[2] : M[3]; if (!far && !this.loads.size) continue; const d = c.on && c.y > -900 ? Math.hypot(c.x - cam.x, c.z - cam.z) : 1e9, l = this.loads.get(c); if (!l) { if (d < far) this.begin(c, bus); continue; }
      if (d > far * 1.2 + 6 || c.stay !== l.stay) { this.end(c, l); continue; } const w = l.crew; w.place(D, c.slot * 16, -c.steer * 15, c.steer);
      l.rest -= dt; while (make > 0 && l.rest <= 0 && l.todo.length) { const [k, m] = l.todo[0]; make--; if (k === -1 ? w.drive(bus) : k < 0 ? w.beside() : w.sit(k, m)) l.todo.shift(); else l.rest = 0.6; } c.crew = Math.max(1, w.list.length); people += c.crew; w.live(dt);
      if ((l.look -= dt) < 0) { l.look = 0.35; w.heed(d < 45 && c.why === 'people' && c.v < 6 ? this.front(c) : null); }
    }
    for (const [c, l] of this.loads) if (!T.list.includes(c)) this.end(c, l); this.stats.people = people; this.stats.vehicles = this.loads.size; this.stats.ms += (performance.now() - t0 - this.stats.ms) * 0.05;
  }
  /** The one before the bumper: whom it stands for. */
  private front(c: Car): { x: number; y: number; z: number } | null {
    const k = c.k.len / 2 + 3, p = this.ctx.player; this.hx = c.x + c.fx * k; this.hz = c.z + c.fz * k; this.found = null; this.best = 64; this.crowd.sim.within(this.hx, this.hz, 8, this.nearer); const d = (p.position.x - this.hx) ** 2 + (p.position.z - this.hz) ** 2; return d < this.best && p.mode !== 'sit' ? p.position : this.found;
  }
  private nearer = (a: Agent, d2: number): void => { if (d2 < this.best && a.speed > 0.05) { this.best = d2; this.found = a; } };
}
