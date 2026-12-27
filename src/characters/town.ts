import type * as THREE from 'three';
import type { GameContext } from '../core/types.ts';
import type { Agent, Seat, Sim } from './npc.ts';
import { CELL, type Floors, type Lanes, type Rolling, type WalkGraph } from './walkGraph.ts';

/** public/assets/characters/life.json, written by tools/characters/build_life.py. */
export interface LifeFile {
  /** Busy places; share of the people there by day, in the evening and late at night. */ spots: { id: string; x: number; z: number; r: number; share: [number, number, number] }[];
  /** x, z, radius, what is left of the usual number. */ quiet: number[][]; /** x, z, heading out of the building: nobody appears near them, see DOORSTEP. */ doors: number[][]; /** The last metres from a way to a door: x, z, x, z, …, width. */ links?: number[][]; /** Heights of ways that the map does not know. */ floors?: Floors; /** The ways for wheelchairs. */ wheels?: Rolling; /** Where people go on stairs. */ stairs?: Lanes; /** x, z, heading to the road. */ stops: number[][];
  /** Where a tour stops: x, z, and the point the guide talks about. */ tour: number[][]; /** Lamps beside benches: x, z. */ lamps?: number[][]; /** Where some people work (x, z, radius): they are met there and seldom elsewhere. */ zones?: Record<string, number[][]>;
}
export type Doing = 'walk' | 'stand' | 'sit' | 'lawn';
const KINDS: Doing[] = ['walk', 'stand', 'sit', 'lawn'], clamp = (x: number, a: number, b: number) => (x < a ? a : x > b ? b : x), smooth = (a: number, b: number, x: number) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const DAY: [number, number][] = [[0, 0.07], [2, 0.03], [5.5, 0.03], [7, 0.18], [8, 0.5], [8.6, 0.76], [9.2, 0.82], [17, 0.82], [18, 0.6], [19, 0.42], [20, 0.32], [22, 0.29], [23, 0.15], [24, 0.07]];

/** 0 … 1: classes are changing. The ways fill up in the ten minutes before each full hour from 9 to 17 o'clock. */
export function rush(hour: number): number { const full = Math.ceil(hour - 0.05), m = (hour - full) * 60; return full < 9 || full > 17 ? 0 : smooth(-12, -8.5, m) * (1 - smooth(-0.5, 3, m)); }
/** Share of the largest crowd that is out: quiet mornings, four fifths of it during the day, all of it (and most of them walking) at class changes, a calm evening, hardly anybody at night. */
export function busy(hour: number): number { const h = ((hour % 24) + 24) % 24; let i = 1; while (DAY[i][0] < h) i++; const [a, x] = DAY[i - 1], [b, y] = DAY[i], v = x + ((y - x) * (h - a)) / (b - a); return v + (1 - v) * rush(h); }

interface Cell { key: number; x: number; z: number; load: number; /** How well the visitor sees it. */ view: number; /** Share of flat grass; −1: nobody has looked yet. */ grass: number; seats: Seat[]; /** Those under a lamp. */ lit: Seat[]; stop: number[] | null; /** Life there in the evening. */ late: number; raw: number; want: number; have: number; plan: number; /** The open middle of a lawn, where no way passes. */ open: boolean }
export interface TownHost {
  /** Nobody can see it if somebody appears here. */ hidden(x: number, y: number, z: number): boolean; inView(x: number, y: number, z: number, r: number): boolean; release(a: Agent): void;
}
/** Metres around the visitor in which most people live. */
const NEAR = 120;
/** Seconds after the start (or a jump to another place) in which campus fills up quickly, also where the visitor looks, but never closer than EAGER_NEAR metres. */
const EAGER = 12, EAGER_NEAR = 45;
/** Later nobody appears in plain view who is closer than this. */
const SIGHT = 90;
/** Metres around a door in which nobody appears who walks, or who stands: the houses have no inside, so nobody shall seem to come out of one. */
const DOORSTEP = 14, PORCH = 7;
/** Metres that are kept free round the place where the visitor comes down out of the map: whoever walks toward it has not reached it by then. */
const CLEAR = 7;

/**
 * Who is where.  Campus is divided into cells of 24 m; each gets a wanted number of people from the ways through it, how well the visitor sees it, the hour,
 * and whether it belongs to a busy place.  Cells that lack people get some, out of sight or far away, but never at a door; surplus people leave the same way.
 */
export class Town {
  private cells = new Map<number, Cell>(); private list: Cell[] = []; private spotCells: Cell[][] = []; /** The doors in each cell. */ private steps = new Map<number, [number, number][]>(); /** The cell in which the middle of each way lies. */ private under: (Cell | null)[] = []; private planned = 0; private x = 1e9; private z = 1e9; private wait = 0; private age = 1e9; private looks = 0; private at = { e: 0, s: 0 }; private count: Record<Doing, number> = { walk: 0, stand: 0, sit: 0, lawn: 0 }; private mix: Record<Doing, number> = { walk: 1, stand: 0, sit: 0, lawn: 0 }; private sum = 0;
  private eye: THREE.Vector3; private from: THREE.Vector3; private dir: THREE.Vector3; /** Fill everything at once, in view as well: the start, or somewhere else on campus. */ fresh = true; private since = 0; private target = 0; /** There the visitor will stand in a moment. */ land: THREE.Vector3 | null = null;
  constructor(private sim: Sim, private graph: WalkGraph, private life: LifeFile, private ctx: GameContext, private host: TownHost, v: THREE.Vector3) {
    this.eye = v.clone(); this.from = v.clone(); this.dir = v.clone(); const g = graph; for (const [key, l] of g.cells) { const x = (Math.floor(key / 4096) - 2048 + 0.5) * CELL, z = ((key % 4096) - 2048 + 0.5) * CELL; if (l.some((e) => !g.road[e])) this.cells.set(key, { key, x, z, load: 0, view: 1, grass: -1, seats: [], lit: [], stop: null, late: 0.18, raw: 0, want: 0, have: 0, plan: 0, open: false }); }
    const door = (x: number, z: number): void => { const key = g.cell(x, z), l = this.steps.get(key); if (l) l.push([x, z]); else this.steps.set(key, [[x, z]]); }, wall = (x: number, z: number): boolean => { for (let k = 0; k < 9; k++) if (sim.indoors(x + (k ? Math.cos(k * 0.785) * 1.6 : 0), z + (k ? Math.sin(k * 0.785) * 1.6 : 0))) return true; return false; };
    for (const d of life.doors) door(d[0], d[1]); for (let n = 0; n < g.ends.length; n++) if (g.ends[n] === 1 && wall(g.nx[n], g.nz[n])) door(g.nx[n], g.nz[n]);   // and where a way ends at a wall, for there would be one
    this.weigh();
    for (const c of [...this.cells.values()]) if (c.load > 8) for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) { const x = c.x + i * CELL, z = c.z + j * CELL, key = g.cell(x, z); if (!this.cells.has(key)) this.cells.set(key, { key, x, z, load: 0, view: 1, grass: -1, seats: [], lit: [], stop: null, late: 0, raw: 0, want: 0, have: 0, plan: 0, open: true }); }
    for (let e = 0; e < g.count; e++) this.under.push(this.cells.get(g.cell((g.nx[g.a[e]] + g.nx[g.b[e]]) / 2, (g.nz[g.a[e]] + g.nz[g.b[e]]) / 2)) ?? null);
    for (const s of life.stops) { const c = this.cells.get(g.cell(s[0], s[1])); if (c) c.stop = s; }
    for (const s of life.spots) { const l: Cell[] = []; for (const c of this.cells.values()) { const d = Math.hypot(c.x - s.x, c.z - s.z); if (d < s.r + 8) l.push(c); if (s.share[1] >= 0.1) c.late = Math.max(c.late, 1 - smooth(s.r, s.r * 2.2, d) * 0.82); } this.spotCells.push(l); }
  }
  /** How many people each cell likes to have, from the ways in it: again when some of them were shut. */
  weigh(): void {
    const g = this.graph; for (const c of this.cells.values()) c.load = 0;
    for (let e = 0; e < g.count; e++) { if (g.road[e]) continue; const n = Math.max(1, Math.ceil(g.len[e] / 6)); for (let i = 0; i < n; i++) { const s = ((i + 0.5) / n) * g.len[e], x = g.nx[g.a[e]] + g.ux[e] * s, z = g.nz[g.a[e]] + g.uz[e] * s, c = this.cells.get(g.cell(x, z)); if (c && !this.porch(x, z)) c.load += (g.load[e] * g.len[e]) / n; } }
  }
  addSeats(l: readonly Seat[]): void { const L = this.life.lamps ?? []; for (const s of l) { const c = this.cells.get(this.graph.cell(s.x, s.z)); if (!c) continue; c.seats.push(s); if (L.some((q) => (q[0] - s.x) ** 2 + (q[1] - s.z) ** 2 < 56)) { c.lit.push(s); this.sim.lit.add(s); } } }
  /** Is a door so near that somebody who appears here seems to come out of it? */
  private doorstep(x: number, z: number, r = DOORSTEP): boolean { for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) for (const d of this.steps.get(this.graph.cell(x + i * CELL, z + j * CELL)) ?? []) if ((d[0] - x) ** 2 + (d[1] - z) ** 2 < r * r) return true; return false; }
  private readonly porch = (x: number, z: number): boolean => this.doorstep(x, z, PORCH);
  /** After dark only the benches under a lamp. */
  private benches(c: Cell): Seat[] { return this.ctx.env.night > 0.35 ? c.lit : c.seats; }

  // ---- how many, and where ------------------------------------------------------------------------------------------------------------------
  /** `total`: how many people there should be in all. Works through cells for at most a few milliseconds a call. */
  update(dt: number, eye: THREE.Vector3, x: number, z: number, total: number): void {
    this.eye.copy(eye); this.age += dt; this.since += dt; this.target = total; const h = this.ctx.env.hour, step = Math.abs(h - this.hour); this.hour = h; if (step > 0.2 && step < 23.8) this.renew(); if (this.age > 1.5 || Math.hypot(x - this.x, z - this.z) > 8) { this.age = 0; this.plan(x, z, total); } if (this.fresh) { this.refill(); return; } this.look(6); if ((this.wait -= dt) > 0) return; const quick = this.since < EAGER; this.wait = quick ? 0.06 : total < 50 ? 0.25 : 0.1; this.tally(); this.leave(this.wait);
    const lack = total - this.crowd; if (lack <= 0) this.full = true; else if (lack > this.slack) this.full = false; if (!this.full) for (let i = 0, n = 0; i < (quick ? 12 : lack > 25 ? 8 : 4) && n < 2; i++) if (this.arrive(false, quick)) n++;
  }
  /** Everybody new: people beyond reach are let go, then places are filled for some milliseconds a frame until there are enough. */
  private refill(): void {
    const t0 = performance.now(); if (this.since >= 0) { this.since = -1e9; for (const a of this.sim.agents) if (a.alive && !a.held && !a.part && !a.tour && (!this.home(a) || (a.mode !== 'walk' && this.mix[a.mode] <= 0) || (a.seat && this.ctx.env.night > 0.35 && !this.sim.lit.has(a.seat)) || (a.mode !== 'sit' && this.landing(a.x, a.z)))) this.host.release(a); this.tally(); }
    this.look(40); for (let i = 0; i < 400 && this.crowd < this.target; i++) { this.arrive(true); if (performance.now() - t0 > 6) break; } if (this.crowd >= this.target * 0.96 || ++this.tries > 40) { this.fresh = false; this.tries = 0; this.since = 0; }
  }
  /** There are enough people. A few more or less than that are left alone, or somebody would come and go all the time. */ private full = false; private get slack(): number { return Math.max(2, 0.04 * this.target); }
  /** Those who have a part, belong to the tour or do something together: they come on top. */ private busy = 0; private get crowd(): number { return this.sim.alive - this.busy; }
  private tries = 0; private hour = -99;
  renew(): void { this.fresh = true; this.since = 0; this.tries = 0; this.age = 1e9; }
  private home(a: Agent): boolean { const c = this.cells.get(this.graph.cell(a.x, a.z)); return !!c && c.plan === this.planned && c.want > 0.02; }

  private plan(x: number, z: number, total: number): void {
    const far = Math.hypot(x - this.x, z - this.z) > 8; this.x = x; this.z = z; this.planned++; const L = this.list, g = this.graph, h = this.ctx.env.hour, eve = h < 7.5 ? 1 : smooth(17.5, 19.5, h), n = Math.ceil((NEAR + 20) / CELL); L.length = 0; let sum = 0; this.habits(); if (far) this.looks = 0;
    for (let i = -n; i <= n; i++) for (let j = -n; j <= n; j++) { const c = this.cells.get(g.cell(x + i * CELL, z + j * CELL)); if (!c) continue; const d = Math.hypot(c.x - x, c.z - z); if (d > NEAR + 17) continue; c.plan = this.planned; c.raw = (c.open ? (c.grass > 0.6 ? this.green(c) : 0) : c.load + 0.6 * this.green(c)) * (0.25 + 0.75 * c.view) * (0.4 + 1.7 * Math.exp(-(((d - 30) / 30) ** 2))) * (1 + (c.late - 1) * eve); c.want = 0; sum += c.raw; L.push(c); }
    const near = 0.76 * total, most = (0.11 * total) / 140; let left = near; for (let k = 0; k < 2 && sum > 0 && left > 0.5; k++) { let next = 0, used = 0; for (const c of L) { if (c.raw <= 0) continue; const w = Math.min((c.raw / sum) * left, (c.open ? 45 : c.load + this.green(c)) * most - c.want); if (w <= 0) continue; c.want += w; used += w; next += c.raw; } left -= used; sum = next; }   // no way is fuller than people would find pleasant
    const S = this.life.spots, day = 1 - eve, night = smooth(22, 23.5, h) + (h < 6 ? 1 : 0), W = S.map((s) => (s.share[0] * day + (s.share[1] * (1 - night) + s.share[2] * night) * eve) * Math.exp(-(((s.x - x) ** 2 + (s.z - z) ** 2) / 170 ** 2))); let all = 0; for (let i = 0; i < S.length; i++) if (Math.hypot(S[i].x - x, S[i].z - z) < 430) all += W[i]; if (all <= 0) return;
    const rest = Math.min(total - (near - left), 0.45 * total); S.forEach((s, i) => { if (Math.hypot(s.x - x, s.z - z) >= 430) return; const l = this.spotCells[i]; let q = 0; for (const c of l) q += c.load; if (q <= 0) return; for (const c of l) { if (c.plan !== this.planned) { c.plan = this.planned; c.want = 0; L.push(c); } c.want += ((rest * W[i]) / all) * (c.load / q); } });
  }
  /** What its grass adds to a cell, as if it were ways. */
  private green(c: Cell): number { return this.mix.lawn > 0 && c.grass > 0.3 ? 26 * c.grass * (this.sim.kept(c.x, c.z, -5) ? 0.12 : 1) : 0; }
  /** What people do, for this weather and hour. */
  private habits(): void {
    const e = this.ctx.env, m = this.mix, r = rush(e.hour), dry = e.rain < 0.12 && e.snowfall < 0.2, warm = e.season !== 'winter' && e.snowCover < 0.05 && e.wetness < 0.3, dark = smooth(0.05, 0.6, e.night); m.sit = dry ? (0.2 - 0.14 * dark) * (1 - 0.4 * r) * (warm ? 1 : 0.4) : 0; m.lawn = dry && warm && e.night < 0.08 ? 0.17 * (1 - 0.4 * r) : 0; m.stand = (dry ? 0.17 : 0.06) * (1 - 0.25 * r); m.walk = 1 - m.sit - m.lawn - m.stand;
  }
  /** A few looks per call from the visitor's eyes to the cells around: people belong where they are seen. */
  private look(n: number): void {
    const L = this.list, w = this.ctx.world, p = this.eye; for (; n > 0 && this.looks < L.length; n--, this.looks++) { const c = L[this.looks], y = w.groundHeight(c.x, c.z) + 1.3; if (c.grass < 0) this.lawn(c); this.from.copy(p); this.dir.set(c.x - p.x, y - p.y, c.z - p.z); const d = this.dir.length(); if (d < 18) { c.view = 1; continue; } const h = w.raycast(this.from, this.dir.multiplyScalar(1 / d), d, true); c.view = !h || h.distance > d - 6 ? 1 : 0; }
  }
  private turn = 0;
  private tally(): void {
    const n = this.count, pull = this.graph.pull; for (const c of this.list) c.have = 0; n.walk = n.stand = n.sit = n.lawn = this.busy = 0; for (const a of this.sim.present()) { if (!a.alive || a.gone) continue; if (a.part || a.tour) { this.busy++; continue; } n[a.mode]++; const c = this.cells.get(this.graph.cell(a.x, a.z)); if (c) c.have++; } this.sum = 0; for (const c of this.list) this.sum += Math.max(0, c.want - c.have);
    if ((this.turn = (this.turn + 1) % 8) === 0) for (let e = 0; e < pull.length; e++) { const c = this.under[e]; pull[e] = !c || c.plan !== this.planned ? 0.35 : clamp((c.want + 0.3) / (c.have + 0.3), 0.3, 4); }
  }

  // ---- leaving --------------------------------------------------------------------------------------------------------------------------------
  private leave(dt: number): void {
    let over = this.crowd - this.target; if (over <= this.slack) over = 0; const R = NEAR * 1.12; for (const a of this.sim.present()) {
      if (!a.alive || a.held || a.part || a.tour || a.gone) continue; const d = Math.hypot(a.x - this.x, a.z - this.z), seen = this.host.inView(a.x, a.y, a.z, 1.5); a.unseen = seen ? 0 : a.unseen + dt; const c = this.cells.get(this.graph.cell(a.x, a.z)), wanted = !!c && c.plan === this.planned;
      if (a.goal < 0 && a.mode !== 'sit') { if (a.unseen > 0.4 || d > SIGHT || a.goal === -2) this.away(a); } else if ((!wanted || (d > R && c.want < 0.3)) && (a.unseen > 1 || d > R + 15)) this.away(a);
      else if (a.chair) continue; else if (over > 0 && ((a.unseen > 1.5 && d > 20) || d > 85)) { this.away(a); over -= a.group ? a.group.members.length : 1; } else if (wanted && c.have > c.want * 1.7 + 2.5 && ((a.unseen > 1.5 && d > 25) || d > 95) && this.sim.rnd() < 0.12) this.away(a);
    }
  }
  /** Friends go together, and not while the visitor sees one of them near by; whoever is seen from afar fades instead of vanishing. */
  private away(a: Agent): void { const l = a.group && a.group.members.length > 1 ? a.group.members.slice() : [a]; if (a.goal !== -2) for (const m of l) if (m.unseen <= 0.2 && (m.x - this.eye.x) ** 2 + (m.z - this.eye.z) ** 2 < SIGHT * SIGHT && this.host.inView(m.x, m.y, m.z, 1.5)) return; for (const m of l) { if (m.held || m.part) continue; if (m.unseen > 0.2) this.host.release(m); else m.gone = true; } }

  // ---- arriving -------------------------------------------------------------------------------------------------------------------------------
  /** `open`: anywhere, because nobody has looked yet. `quick`: also in sight, from a certain distance on, and there first of all. */
  private arrive(open: boolean, quick = false): boolean {
    if (this.sum <= 0) return false; const s = this.sim, rnd = s.rnd, first = (q: Cell): number => { if (!quick) return 1; const d = Math.hypot(q.x - this.eye.x, q.z - this.eye.z); return d > EAGER_NEAR && d < 90 && q.view > 0 && this.host.inView(q.x, this.eye.y - 1.6, q.z, CELL / 2) ? 4 : 1; }; let all = this.sum; if (quick) { all = 0; for (const q of this.list) if (q.want > q.have) all += (q.want - q.have) * first(q); }
    let t = rnd() * all, c: Cell | null = null; for (const q of this.list) { if (q.want <= q.have) continue; t -= (q.want - q.have) * first(q); if (t <= 0) { c = q; break; } } if (!c) return false;
    let doing: Doing = c.open ? 'lawn' : 'walk', top = -1e9; for (const k of KINDS) { if (this.mix[k] <= 0 || (c.open && k !== 'lawn') || (k === 'sit' && !this.benches(c).length) || (k === 'lawn' && this.lawn(c) < 0.3)) continue; const v = this.mix[k] * this.target - this.count[k] + rnd() * 4; if (v > top) { top = v; doing = k; } }
    const n = this.place(c, doing, open, quick); if (n) { c.have += n; this.count[doing] += n; this.sum = Math.max(0, this.sum - n); } return n > 0;
  }
  private landing(x: number, z: number): boolean { const p = this.land; return !!p && (p.x - x) ** 2 + (p.z - z) ** 2 < CLEAR * CLEAR; }
  /** How far from the visitor, and how, somebody may appear at x, z: 0 not at all, 1 at once, 2 fading in. */
  may(x: number, z: number, open = this.fresh, near = this.since < EAGER ? EAGER_NEAR : SIGHT): 0 | 1 | 2 { if (this.landing(x, z)) return 0; const p = this.eye, y = this.ctx.world.groundHeight(x, z), d = Math.hypot(x - p.x, y + 1 - p.y, z - p.z); if (open) return d > 4 ? 1 : 0; if (d < 12) return 0; if (this.host.hidden(x, y, z)) return 1; return d > near ? 2 : 0; }
  /** Somebody in a wheelchair, if there is a way for them in this cell; not in the wet, and not at night. */
  private roll(c: Cell, open: boolean, quick: boolean): { n: number; how: 0 | 1 | 2 } | null {
    const s = this.sim, g = this.graph, e0 = this.ctx.env, rnd = s.rnd; if (e0.rain > 0.1 || e0.snowfall > 0.1 || e0.snowCover > 0.12 || e0.hour < 7.2 || e0.hour > 21.5) return null; const l = (g.cells.get(c.key) ?? []).filter((e) => g.len[e] > 4 && !g.out[e] && g.lane(e, 1)); if (!l.length) return null;
    const e = l[Math.floor(rnd() * l.length)], q = 1.5 + rnd() * (g.len[e] - 3), dir = rnd() < 0.5 ? 1 : -1, x = g.nx[g.a[e]] + g.ux[e] * q, z = g.nz[g.a[e]] + g.uz[e] * q, how = this.doorstep(x, z) ? 0 : this.may(x, z, open, quick ? EAGER_NEAR : SIGHT); return { n: how ? s.spawnWheels(e, dir, dir > 0 ? q : g.len[e] - q, rnd() < 0.4) : 0, how };
  }
  /** May friends who run together come along this way today? One such group is enough. */
  private friends(e: number): boolean { const v = this.ctx.env, g = this.graph; if (v.rain > 0.1 || v.snowfall > 0.1 || v.snowCover > 0.05 || v.hour < 6.5 || v.hour > 20 || g.steps[e] || g.width[e] < 2.4) return false; for (const a of this.sim.present()) if (a.alive && a.runner && a.group) return false; return true; }
  private place(c: Cell, k: Doing, open: boolean, quick: boolean): number {
    const s = this.sim, g = this.graph, rnd = s.rnd, r = rush(this.ctx.env.hour), at = this.at, near = quick ? EAGER_NEAR : SIGHT; s.newest.length = 0; let n = 0, how: 0 | 1 | 2 = 0;
    const w = k === 'walk' && s.wheels?.due ? this.roll(c, open, quick) : null; if (w) { n = w.n; how = w.how; } else if (k === 'walk') {
      if (!g.within(c.key, rnd, at, (x, z) => this.doorstep(x, z) || !!s.kerb?.street(x, z, 1.2))) return 0; how = this.may(g.nx[g.a[at.e]] + g.ux[at.e] * at.s, g.nz[g.a[at.e]] + g.uz[at.e] * at.s, open, near); if (how) { const q = rnd(), dir = g.out[at.e] || (rnd() < 0.5 ? 1 : -1); n = this.friends(at.e) && rnd() < 0.05 ? s.spawnWalkers(at.e, 3 + Math.floor(rnd() * 3), dir, dir > 0 ? at.s : g.len[at.e] - at.s, false, true) : s.spawnWalkers(at.e, q < 0.46 ? 1 : q < 0.78 ? 2 : q < 0.92 ? 3 : q < 0.98 ? 4 : 5, dir, dir > 0 ? at.s : g.len[at.e] - at.s, r > 0.5); }
    } else if (k === 'stand') {
      if (c.stop && rnd() < 0.7) { how = this.may(c.stop[0], c.stop[1], open, near); if (how) n = s.spawnWaiting(c.stop[0], c.stop[1], c.stop[2], 1 + Math.floor(rnd() * 4)); }
      else { if (!g.within(c.key, rnd, at, this.porch)) return 0; how = this.may(g.nx[g.a[at.e]] + g.ux[at.e] * at.s, g.nz[g.a[at.e]] + g.uz[at.e] * at.s, open, near); if (how) { const q = rnd(); n = s.spawnStanding(at.e, q < 0.24 ? 1 : q < 0.56 ? 2 : q < 0.82 ? 3 : q < 0.95 ? 4 : 5, at.s); } }
    } else if (k === 'sit') { const l = this.benches(c), q = l[Math.floor(rnd() * l.length)]; if (s.seatTaken(q)) return 0; how = this.may(q.x, q.z, open, near); if (how) n = s.spawnSeated(q, l); }
    else { const x = c.x + (rnd() - 0.5) * CELL, z = c.z + (rnd() - 0.5) * CELL; how = this.may(x, z, open, near); if (how) { const q = rnd(); n = s.spawnLawn(x, z, q < 0.42 ? 1 : q < 0.64 ? 2 : q < 0.82 ? 3 : q < 0.94 ? 4 : 5); } }
    if (n && !open) for (const a of s.newest) { const m = this.may(a.x, a.z, false, near); if (m === 2) how = 2; else if (!m) { for (const b of s.newest.slice()) this.host.release(b); return 0; } }   // no friend of theirs may be seen appearing either
    if (how === 2) for (const a of s.newest) a.shade = 0; return n;
  }
  private lawn(c: Cell): number {
    if (c.grass < 0) { const w = this.ctx.world; let n = 0; for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) { const x = c.x + ((i + 0.5) / 4 - 0.5) * CELL, z = c.z + ((j + 0.5) / 4 - 0.5) * CELL, t = w.surfaceAt(x, z); if ((t === 'grass' || t === 'turf') && !this.sim.indoors(x, z) && w.groundNormal(x, z, this.dir).y > 0.985) n++; } c.grass = n / 16; } return c.grass;
  }
}
