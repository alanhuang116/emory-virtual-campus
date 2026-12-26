import * as THREE from 'three';
import type { EnvironmentState, WorldQuery } from '../core/types.ts';
import type { Spot3 } from '../play/contracts.ts';
import { floorAt } from './climb.ts';
import { Cups } from './cups.ts';
import type { AnimSet, Clip, Gender } from './data.ts';
import { Group, type Agent, type Leader, type Sim, type Wear } from './npc.ts';
import { planeAt } from './things.ts';

/**
 * What people do together out of doors: a football thrown to and fro, a ball kicked from one to the next, yoga on the lawn, a class under the trees, a dance crew with a loudspeaker, the tables of student groups.
 * It belongs to the life of the campus: nobody is asked to join, and none of it claims to be an event that was announced.  Every movement was played by somebody once (tools/characters/clips.json, those marked "late").
 * Their things lie there before anybody can see the place, and so do they stand there; when the hour, the weather or the visitor's way ends it, they pack up as soon as nobody looks, or walk off.
 * This file is what all doings have in common; what each of them is stands in pastimes.ts.
 */
export interface DoingsHost {
  sim: Sim; anim: AnimSet; scene: THREE.Object3D; world(): WorldQuery;
  /** May somebody appear at x, z now: 0 no, 1 yes, 2 yes, but fading in. `open`: also in view, for the visitor has only just come. */ may(x: number, z: number, open: boolean): 0 | 1 | 2; release(a: Agent): void;
  /** A file of movements; from then on `anim` knows them. */ load(file: string): Promise<void>;
  /** So many people who are dressed for it should be there soon. */ need(as: Wear, n: number): void;
  /** A model of the props as a thing that can be moved, front toward -Z; null: there is none. */ thing(type: string, colour?: number): THREE.Object3D | null; drop(o: THREE.Object3D): void;
  /** The grass lies flat under these: x, z, turn, half width, half length. */ press(l: number[][]): void;
  /** A ball is kicked, caught, or comes down: 0 … 1, how hard. */ sound(how: 'kick' | 'catch' | 'bounce', at: Spot3, power: number): void;
  /** Their right palm in the world: origin in its middle, +X to the thumb, +Y along the fingers. */ hand(a: Agent, out: THREE.Matrix4): THREE.Matrix4; /** Paper cups in the hands of some. */ cups?: Cups;
}
/** Where something goes on, where its front looks (radians, the yaw of somebody who looks there), and between which hours. */
export interface Plan { kind: string; x: number; z: number; yaw: number; from: number; to: number; /** At most so many people, if not as many as usual. */ most?: number; colour?: number }
/** Somebody who takes part: metres to the left and ahead of the middle, and where they look (radians from the front). */
export interface Place { x: number; z: number; yaw: number; as?: Wear; g?: Gender; /** Without them there is nothing. */ must?: boolean; role?: number }
export interface Act { a: Agent; stay: number; /** Which of the places it is, −1: one of their own. */ place: number; /** Their place in the world. */ x: number; z: number; yaw: number; role: number; /** Seconds behind the others. */ late: number; /** Until they do something else. */ next: number; /** What they look at. */ look: Spot3 | null; /** A point that only they look at. */ own: Spot3; step: number; /** The recorded movement they are in, since when, and how far from its place and direction they were then. */ clip: Clip | null; since: number; ox: number; oz: number; oy: number }

export const TAU = Math.PI * 2, clamp = (x: number, a: number, b: number): number => (x < a ? a : x > b ? b : x), wrap = (a: number): number => a - TAU * Math.round(a / TAU), mod = (a: number, b: number): number => a - Math.floor(a / b) * b, smooth = (a: number, b: number, x: number): number => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const UP = new THREE.Vector3(0, 1, 0), Q = new THREE.Quaternion(), W = [0, 0, 0];
/** Metres from the visitor within which people come, and beyond which they go; the same for their things, which are there first; seconds between two looks. */
const NEAR = 150, FAR = 200, SET = 235, CLEAR = 290, LOOK = 0.3;
/** Seconds after the start before the movements are fetched that nobody has needed yet, and from one file to the next. */
const EARLY = 12, PAUSE = 2;
/** Head of somebody who stands. */
export const HEAD = 1.58;

/** Where somebody is at second `t` of a movement that goes somewhere: x, z and heading in its own axes. */
export function way(c: Clip, t: number, o: number[]): number[] {
  const p = c.path!, n = p.length / 3, s = clamp(t * 10, 0, n - 1.0001), i = Math.floor(s), f = s - i; for (let k = 0; k < 3; k++) o[k] = p[i * 3 + k] * (1 - f) + p[i * 3 + 3 + k] * f; return o;
}

export abstract class Doing implements Leader {
  /** Everybody else goes round this point. */ middle: { x: number; z: number } | null; acts: Act[] = []; protected things: THREE.Object3D[] = []; /** Things that lie flat on the lawn, and how. */ private flat: [THREE.Object3D, number[]][] = []; ready = false; /** Not before so many seconds. */ rest = 0; /** When it began. */ protected t0 = 0;
  constructor(protected h: DoingsHost, readonly plan: Plan) { this.middle = { x: plan.x, z: plan.z }; }
  /** The movements it needs. */ abstract readonly file: string;
  /** Fewest and most people; metres around the middle that are theirs; do they also come on a dry day in winter; what they wear. */ abstract readonly few: number; abstract readonly many: number; abstract readonly room: number; readonly hardy: boolean = false; readonly wear: Wear | null = null; /** For how many of them something has to be found to wear. */ get clad(): number { return this.many; }
  /** Who stands where, for so many. */ protected abstract cast(n: number): Place[];
  /** The things that belong to it. */ protected furnish(): void { /* none */ }
  /** It begins. */ protected start(): void { /* nothing to do */ }
  /** Somebody has just come: in the middle of what they do, as if they had been there for long. */ protected enter(_q: Act): void { /* they stand there */ }
  /** What one of them does, whenever the simulation gets to them. */ protected abstract act(q: Act, dt: number): void;
  /** Every frame, while they are there: what flies and rolls. */ frame(_dt: number): void { /* nothing does */ }

  // ---- places -----------------------------------------------------------------------------------------------------------------------------------
  /** From the axes of the place (x to the left, z ahead) into the world. */
  protected at(x: number, z: number): [number, number] { const { plan: p } = this, c = Math.cos(p.yaw), s = Math.sin(p.yaw); return [p.x + x * c + z * s, p.z + z * c - x * s]; }
  protected clip(a: Agent, name: string): Clip { return this.h.anim.clip(a.gender, name); }
  protected get now(): number { return this.h.sim.time - this.t0; }
  protected rnd = (): number => this.h.sim.rnd();
  protected pick<T>(l: readonly T[]): T { return l[Math.floor(this.rnd() * l.length)]; }
  /** Puts something down; `turn`: where its front looks, from the front of the place. `flat`: it lies on the lawn, as steep as that is. */
  protected put(type: string, colour: number, x: number, z: number, turn: number, flat?: [number, number]): THREE.Object3D | null {
    const o = this.h.thing(type, colour); if (!o) return null; const [X, Z] = this.at(x, z), w = this.h.world(), yaw = this.plan.yaw + turn; o.quaternion.setFromAxisAngle(UP, yaw + Math.PI); this.things.push(o); this.h.scene.add(o);
    if (!flat) { o.position.set(X, w.floorHeight(X, Z, w.groundHeight(X, Z) + 1.5), Z); return o; } const p = planeAt(w, X, Z, Math.max(...flat)); o.position.set(X, p.y + Math.max(0, p.up - 0.004) + 0.012, Z); o.quaternion.premultiply(Q.set(p.nz, 0, -p.nx, 1 + p.ny).normalize()); this.flat.push([o, [X, Z, yaw, ...flat]]); return o;
  }

  // ---- coming and going -------------------------------------------------------------------------------------------------------------------------
  get people(): number { return this.acts.length; }
  /** The grass under these is pressed flat. */
  get pressed(): number[][] { return this.flat.filter(([o]) => o.visible).map(([, l]) => l); }
  /** The things are there. */
  set(): void { if (this.ready) return; this.ready = true; this.h.sim.keepFree(this.plan.x, this.plan.z, this.room, this); this.furnish(); }
  clear(): void { if (!this.ready) return; this.ready = false; this.h.sim.keepFree(this.plan.x, this.plan.z, 0, this); for (const o of this.things) { o.removeFromParent(); this.h.drop(o); } this.things.length = 0; this.flat.length = 0; }
  /** Is nobody else in the way of anybody? */
  private vacant(l: readonly (readonly number[])[]): boolean { let free = true; for (const [x, z] of l) this.h.sim.within(x, z, 0.7, (a) => { if (a.tour !== this) free = false; return !free; }); return free; }
  private places: Place[] = []; get missing(): number { return this.places.length - this.acts.length; } /** Some are still missing. */ get lack(): boolean { return this.missing > 0; }
  /** `open`: the visitor has only just come, or something covers the campus; `fresh`: everybody else is being placed anew as well. */
  begin(n: number, open: boolean, fresh: boolean): boolean {
    const l = this.cast(clamp(n, this.few, this.many)), at = l.map((p) => this.at(p.x, p.z)); let fade = open && !fresh; for (const [x, z] of at) { const m = this.h.may(x, z, open); if (!m) return false; if (m === 2) fade = true; } if (!fresh && !this.vacant(at)) return false;
    this.t0 = this.h.sim.time; this.places = l; let ok = true; l.forEach((p, i) => { if (ok && !this.come(i, fade) && p.must) ok = false; }); if (!ok || this.acts.length < this.few) { this.vanish(); this.rest = open ? LOOK : 5; return false; } this.start(); for (const q of this.acts) this.enter(q); return true;
  }
  private come(i: number, fade: boolean): Act | null {
    const { sim } = this.h, p = this.places[i], [x, z] = this.at(p.x, p.z), a = sim.enlist(this, x, z, p.as ?? this.wear ?? 'visitor', p.g); if (!a) return null; a.yaw = wrap(this.plan.yaw + p.yaw); if (this.wear && p.as !== 'visitor') a.bag = ''; if (fade) a.shade = 0; const q = this.join(a, x, z, p.role ?? 0); q.place = i; sim.snap(a, sim.clips[a.gender].idle); return q;
  }
  /** One of those who are missing, as soon as nobody sees them come, or while the visitor has only just come: not everybody who could take part had been loaded. */
  fill(open: boolean, fresh: boolean): boolean { for (let i = 0; i < this.places.length; i++) { if (this.acts.some((q) => q.place === i)) continue; const p = this.places[i], at = this.at(p.x, p.z), m = this.h.may(...at, open); if (!m || !this.vacant([at])) continue; const q = this.come(i, m === 2 || (open && !fresh)); if (!q) continue; this.enter(q); return true; } return false; }
  /** From now on they belong to it. */
  protected join(a: Agent, x: number, z: number, role: number): Act { const c = this.h.sim.clips[a.gender], r = this.rnd(), q: Act = { a, stay: a.stay, place: -1, x, z, yaw: a.yaw, role, late: 0, next: this.rnd() * 4, look: null, own: { x: 0, y: 0, z: 0 }, step: 0, clip: null, since: 0, ox: 0, oz: 0, oy: 0 }; a.tour = this; a.gait = r < 0.4 ? c.walk : r < 0.7 ? c.walk2 : c.walk3; a.pace = 1.3; this.acts.push(q); return q; }
  /** Everybody is gone at once: nobody sees it. */
  vanish(): void { const l = this.acts; this.acts = []; this.places = []; for (const q of l) if (q.a.alive && q.a.tour === this) { q.a.tour = null; this.h.release(q.a); } }
  /** That was it: they go their ways in twos and threes; whoever sits gets up first. */
  disband(): void {
    const { sim } = this.h, l = this.acts.filter((q) => this.is(q)).map((q) => q.a); this.acts = []; this.places = []; this.rest = 90; for (const a of l) { a.tour = null; a.timed = false; a.goal = this.rnd() * 3; a.overOn = false; a.umbrella &&= this.rnd() < 0.5; if (a.mode === 'stand') sim.play(a, sim.clips[a.gender].idle, 0.6); }
    const up = l.filter((a) => a.mode !== 'lawn'); for (let k = 0; k < up.length; ) { const n = Math.min(up.length - k, this.rnd() < 0.7 ? 2 : 3), m = up.slice(k, k + n); k += n; if (n > 1) { const g = new Group(); g.t = 2 + this.rnd() * 3; for (const a of m) { g.members.push(a); a.group = g; } } for (const a of m) sim.setOff(a, m[0]); }
  }
  private is(q: Act): boolean { return q.a.alive && q.a.tour === this && q.a.stay === q.stay; }
  /** Somebody may be missing: another part needed them. False: without them it is over. */
  whole(): boolean { let ok = true; for (let i = this.acts.length - 1; i >= 0; i--) if (!this.is(this.acts[i])) { this.acts.splice(i, 1); ok = false; } return ok || this.acts.length >= this.few; }

  // ---- what they do -----------------------------------------------------------------------------------------------------------------------------
  move(a: Agent, dt: number, _env: EnvironmentState): void { const q = this.acts.find((p) => p.a === a); if (!q) { a.tour = null; a.timed = false; this.h.sim.setOff(a); return; } q.next -= dt; this.act(q, dt); }
  watching(a: Agent): Spot3 | null { return this.acts.find((p) => p.a === a)?.look ?? null; }
  /** Second `t` of a recorded movement: the moment comes from the clock of all, so that nobody falls out of step however seldom they are looked at. x, z, turn: where the axes of the movement lie; whoever moves about in it is carried along. */
  protected tape(q: Act, c: Clip, t: number, x: number, z: number, turn: number, fade = 0.5): void {
    const s = this.h.sim, a = q.a, d = c.duration, u = c.kind === 'once' ? clamp(t, 0, d) : mod(t, d); if (a.b !== c) s.play(a, c, fade, 0); if (a.b === c) a.bt = u / d; if (c.path) { way(c, u, W); const k = a.scale, cs = Math.cos(turn) * k, sn = Math.sin(turn) * k; x += W[0] * cs + W[1] * sn; z += W[1] * cs - W[0] * sn; turn += W[2]; }
    if (q.clip !== c || !a.timed) { q.clip = c; q.since = s.time; q.ox = a.x - x; q.oz = a.z - z; q.oy = wrap(a.yaw - turn); } const k = 1 - smooth(0, 0.8, s.time - q.since); if (k > 0) { x += q.ox * k; z += q.oz * k; turn += q.oy * k; }   // nobody jumps to where it begins
    a.timed = true; a.mode = 'stand'; a.speed = 0; if (a.slant > 0) { a.x = x; a.z = z; } else if (x !== a.x || z !== a.z) { a.x = x; a.z = z; a.y = a.floor = floorAt(this.h.world(), x, z, a.y); a.ahead = 0; } a.yaw = wrap(turn);
  }
  /** The same from the first moment on, as if it had been going on for long. */
  protected amid(q: Act, c: Clip, t: number, x: number, z: number, turn: number): void { const a = q.a; this.h.sim.snap(a, c, 0); a.back = false; q.clip = c; q.since = -9; a.timed = true; this.tape(q, c, t, x, z, turn); }
  /** Their eyes, for somebody who looks at them. */
  protected eyes(a: Agent, o: Spot3): Spot3 { o.x = a.x; o.y = a.y + (a.mode === 'lawn' ? 0.8 : HEAD) * a.scale; o.z = a.z; return o; }
  /** Who speaks now, to whom, and for how long. */ protected says: Act | null = null; private heard: Act | null = null; private word = 0;
  /** They have something to say to each other: one speaks, the others look there and listen. */
  protected chat(dt: number, l: readonly Act[], words: readonly string[], ears: readonly string[]): void {
    const s = this.says, h = this.heard; if (s && h && l.includes(s) && l.includes(h)) for (const q of l) { this.eyes(q === s ? h.a : s.a, q.own); q.look ??= q.own; } else this.word = 0; if ((this.word -= dt) > 0 || l.length < 2) return; this.word = 3 + this.rnd() * 6; let q = this.pick(l); if (q === s) q = l[(l.indexOf(q) + 1) % l.length]; this.says = q; this.heard = this.pick(l.filter((p) => p !== q)); q.a.talking = this.word * (0.7 + this.rnd() * 0.2);
    for (const p of l) { if (p.a.mode !== 'stand' || p.a.speed > 0 || p.a.timed) continue; if (p === q || this.rnd() < 0.5) this.h.sim.play(p.a, this.clip(p.a, this.pick(p === q ? words : ears)), 0.5, this.rnd() * 0.6); p.next = this.word + this.rnd() * 3; }
  }
  /** Somebody who stands there: turns to what there is to see and does one thing after the other. True while they are turning. */
  protected stand(q: Act, dt: number, to: Spot3 | null, l: readonly string[], every = 9): boolean {
    const s = this.h.sim, a = q.a; a.timed = false; if (a.speed > 0) { s.steer(a, a.x + Math.sin(a.yaw), a.z + Math.cos(a.yaw), 0, dt); return true; } a.mode = 'stand'; s.level(a, dt); if (to && s.turnTo(a, Math.atan2(to.x - a.x, to.z - a.z), dt, 0.5)) return true;
    if (q.next < 0 || a.b.kind === 'move') { q.next = every * (0.6 + this.rnd() * 0.8); s.play(a, this.clip(a, this.pick(l)), 0.6); } return false;
  }
  /** On foot to a point; true as soon as they are there. */
  protected go(q: Act, dt: number, x: number, z: number, pace = 1.35, near = 0.12): boolean {
    const s = this.h.sim, a = q.a, d = Math.hypot(x - a.x, z - a.z); a.timed = false; if (d < near + a.speed * 0.12) { if (a.speed > 0) { s.steer(a, a.x + Math.sin(a.yaw), a.z + Math.cos(a.yaw), 0, dt); return false; } a.mode = 'stand'; return true; } a.mode = 'walk'; a.hurry = pace > 1.9; s.steer(a, x, z, Math.min(pace, Math.sqrt(2.6 * d) * 0.8 + 0.1), dt); return false;
  }
}

export class Doings {
  readonly all: Doing[]; private wait = 0; private files = new Map<string, 0 | 1 | 2>(); private clock = 0; private pressed = 0; /** Something covers the campus: nobody sees who comes. */ covered = true; /** Until then the visitor has only just come. */ private until = 0; /** Everybody was being placed anew a moment ago. */ private anew = false; /** When the next file is fetched ahead; never: somebody saves data. */ private early = (navigator as { connection?: { saveData?: boolean } }).connection?.saveData ? Infinity : EARLY;
  readonly cups: Cups; private wet = false;
  constructor(private h: DoingsHost, all: Doing[]) { this.all = all; this.cups = h.cups = new Cups(h); }
  /** Is it over, for now? `k`: more than 1 for what has begun: that ends later than it could begin. */
  private fine(d: Doing, e: EnvironmentState, k: number): boolean {
    const p = d.plan, late = (k - 1) * 0.6; return e.hour > p.from && e.hour < p.to + late && e.rain < 0.1 * k && e.snowfall < 0.08 * k && e.wetness < 0.3 * k && e.snowCover < 0.08 * k && e.night < 0.12 * k && e.weather !== 'storm' && (k > 1 || (e.weather !== 'rain' && e.weather !== 'snow')) && (d.hardy || e.season !== 'winter');
  }
  private fetch(f: string): boolean { const s = this.files.get(f); if (s === undefined) { this.files.set(f, 1); this.h.load(f).then(() => { this.files.set(f, 2); this.wait = 0; }, (e) => { console.warn(`doings: ${f}`, e); setTimeout(() => this.files.delete(f), 30e3); }); } return s === 2; }
  /** How many take part now. */
  get people(): number { let n = 0; for (const d of this.all) n += d.people; return n; }
  /** x, z: where the visitor is; `room`: so many people may take part in all; `fresh`: the whole campus is being filled anew. */
  update(dt: number, e: EnvironmentState, x: number, z: number, room: number, fresh: boolean): void {
    this.cups.update(dt, e, room, this.files.get('talk') === 2); this.wet = e.rain > 0.08 || e.snowfall > 0.08; this.clock += dt; if (this.clock > this.early) this.ahead(); if (fresh) { this.until = this.clock + 2.5; if (!this.anew) for (const d of this.all) d.rest = Math.min(0, d.rest); } this.anew = fresh; if ((this.wait -= dt) > 0 && !fresh) return; this.wait = LOOK; const open = fresh || this.covered || this.clock < this.until; const l: { d: Doing; r: number }[] = []; const l2: number[][] = []; let there = 0; for (const d of this.all) {
      const r = Math.hypot(d.plan.x - x, d.plan.z - z); d.rest -= LOOK; if (d.people) { if (!d.whole() || !this.fine(d, e, 2)) { if (r > 110 || fresh) d.vanish(); else d.disband(); } else if (r > FAR || (room < 1 && fresh)) d.vanish(); there += d.people; }
      const ok = this.fine(d, e, 1), hid = open || r > 130 || this.h.may(d.plan.x, d.plan.z, false) === 1; if (d.ready && !d.people && hid && (r > CLEAR || (!ok && !this.fine(d, e, 2)))) d.clear(); if (!d.ready && ok && r < SET && hid && room >= d.few && !this.all.some((o) => o.ready && Math.hypot(o.plan.x - d.plan.x, o.plan.z - d.plan.z) < o.room + d.room)) d.set(); if (d.ready && ok && r < NEAR && d.rest < 0 && (d.lack || !d.people)) l.push({ d, r }); l2.push(...d.pressed);
    }
    const flat = l2.reduce((n, p) => n + p[0] * 1.37 + p[1] + 1e3, 0); if (flat !== this.pressed) { this.pressed = flat; this.h.press(l2); }
    l.sort((p, q) => p.r - q.r); for (const { d } of l) { const left = room - there; if (d.people) { if (d.wear && left > 0) this.h.need(d.wear, Math.min(d.missing, left)); for (let k = left; k > 0 && d.fill(open, fresh); k--) { there++; if (!open) break; } continue; } if (left < d.few) continue; if (d.wear) this.h.need(d.wear, Math.min(d.clad, left)); if (!this.fetch(d.file)) continue; if (d.begin(Math.min(left, d.plan.most ?? d.many), open, fresh)) there += d.people; if (!open) break; }   // one a time
  }
  /** One file after the other, while the visitor is still looking round: whoever comes to such a place finds them there. */
  private ahead(): void { this.early = Infinity; for (const d of this.all) if (!this.files.has(d.file)) { this.fetch(d.file); this.early = this.clock + PAUSE; return; } }
  frame(dt: number): void { for (const d of this.all) if (d.people) d.frame(dt); this.cups.frame(this.wet); }
  /** Another season, as from one moment to the next: they are all somebody else, dressed for it. */
  renew(): void { for (const d of this.all) if (d.people) { d.vanish(); d.rest = 0; } this.until = this.clock + 2.5; this.wait = 0; }
  dispose(): void { for (const d of this.all) { d.vanish(); d.clear(); } this.cups.dispose(); }
}
