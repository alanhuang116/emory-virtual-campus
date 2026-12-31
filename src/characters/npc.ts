import { Face } from './face.ts';
import * as THREE from 'three';
import type { EnvironmentState, PlayerState, WorldQuery } from '../core/types.ts';
import type { AnimSet, Clip, Gender } from './data.ts';
import { Mask, S, STATE } from './poses.ts';
import type { Part } from './stage.ts';
import { heightOn, planeAt, RUG, type Nook, type Things } from './things.ts';
import type { WalkGraph } from './walkGraph.ts';
import { brake, floorAt, onSteps, type Climb, type Climbs } from './climb.ts';
import type { Ahead, Treads } from './treads.ts';
import type { Chair } from './chair.ts';
import type { Wheels } from './wheels.ts';

/** People who walk, meet, sit and talk. This file knows nothing about drawing: it moves them and writes one row of numbers each. */

export interface Seat { x: number; y: number; z: number; heading: number; kind?: string }
export type Prop = '' | 'phone_text' | 'phone_call' | 'umbrella';
/** For what somebody has to be dressed. */
export type Wear = 'visitor' | 'guide' | 'teacher' | 'lawn' | 'chair' | 'soccer' | 'sport' | 'yoga' | 'dance' | 'run';
/** What a group with its own plan (a campus tour) does with one of its people each time they are due. */
export interface Leader { /** Where they stand together, while they do. */ middle: { x: number; z: number } | null; move(a: Agent, dt: number, env: EnvironmentState): void; watching(a: Agent): { x: number; y: number; z: number } | null }
export type Mode = 'walk' | 'stand' | 'sit' | 'lawn';
const UP = new THREE.Vector3(0, 1, 0), TAU = Math.PI * 2, clamp = (x: number, a: number, b: number) => (x < a ? a : x > b ? b : x), wrap = (a: number) => a - TAU * Math.round(a / TAU), frac = (x: number) => x - Math.floor(x), damp = (a: number, b: number, k: number, dt: number) => a + (b - a) * (1 - Math.exp(-k * dt)), soft = (t: number) => t * t * (3 - 2 * t);
/** Metres from the seat's top down to the soles of somebody sitting in the recorded movements. */
export const SEAT = 0.46;
/** Where the friends of the first one walk: metres to the right and behind, on wide ways, usual ones and narrow ones. */
const WIDE = [[0, 0], [-0.86, 0.06], [0.84, 0.18], [-0.44, 1.2], [0.42, 1.32]], PAIRS = [[0, 0], [-0.84, 0.06], [0.04, 1.2], [-0.8, 1.28], [-0.36, 2.4]], FILE = [[0, 0], [-0.22, 1.05], [0.18, 2.05], [-0.16, 3.05], [0.16, 4]];
/** Three abreast only where they stay on their own side of the way, two abreast where there is room for two; one behind the other on a narrow way and while somebody comes towards them. */
const formation = (g: Group, width: number): number[][] => (width < 1.9 || (g.file > 0 && width < 2.9) ? FILE : width < 4.3 || g.members.length < 3 ? PAIRS : WIDE);

/** `soaked` of whoever has been out in this rain for long. */
const LONG = 99, /** What nobody has an umbrella with them for. */ DRESSED_FOR_IT: ReadonlySet<Wear> = new Set<Wear>(['lawn', 'chair', 'soccer', 'sport', 'yoga', 'dance', 'run']);
/** Friends on the lawn: metres from the middle of the circle, for so many of them. */
const CIRCLE = [0, 0, 0.56, 0.66, 0.76, 0.86];
/** Metres up to which lips move. */
export const SPEAKS = 26;
export class Agent {
  alive = false; who = 0; row = 0; gender: Gender = 'm'; runner = false; x = 0; y = 0; z = 0; yaw = 0; speed = 0; scale = 1; mode: Mode = 'walk'; unseen = 0; dist = 0;
  // on the way
  edge = 0; dir = 1; next = 0; s = 0; lane = 0.8; pace = 1.35; dodge = 0; slow = 1; goal = 0; ahead = 0; floor = 0; /** An edge is right in front of them. */ brink = false; gait!: Clip; pause = 0;
  group: Group | null = null; seat: Seat | null = null; rising = false; /** Place beside the first of the group, as it changes with the width of the way. */ right = 0; behind = 0;
  // two clips fading into each other, one laid over
  a!: Clip; at = 0; za = 0; b!: Clip; bt = 0; zb = 0; mix = 1; /** .5 … 1: how much of the second one is there at most. The small steps of a turn on the spot are half a stroll over what they did before. */ cap = 1; fade = 3; back = false; queue: Clip | null = null; over: Clip | null = null; ot = 0; ow = 0; overOn = false; mask: Mask = Mask.None; overBack = false; /** The overlay is a gesture: play it once and let go. */ once = false;
  /** 0 … 1: how solid they are; people who come and go far away fade. */ shade = 1; /** On the way out of this world. */ gone = false; /** Seconds since they last moved, how fast they went then (m/s), and whether they have moved since they were last written down. */ lag = 0; vx = 0; vy = 0; vz = 0; moved = true; /** When their pose was solved last. */ posed = -1e9; /** In the crowd's list of who is there. */ listed = false; tour: Leader | null = null; /** Their leader says at which moment of their movement they are, and where: nobody moves them besides. */ timed = false; /** 0 … 1: they stand, sit or lie at right angles to a mat on sloping ground (`tiltX`, `tiltZ`). */ slant = 0; /** The wheelchair they drive; such people are always in the mode 'walk'. */ chair: Chair | null = null; /** Waits for the shuttle. */ waits = false; /** Late for class. */ late = false;
  /** Seconds in the rain, and whether they do something about it by now: everybody after a moment of their own. */ soaked = 0; minds = false; /** They knew of the rain when they went out: with an umbrella or without one, that is how they are out now. */ packed = false; /** No umbrella: they run for it; and 0 … 1, how much of that haste is there. */ dash = false; duck = 0; /** Under a roof; seconds until they look again, and until they stop there. */ roof = false; roofT = 0; halt = 0; /** 0 … 1: they hold a hand over their head. */ guard = 0;
  /** Their feet stand on the steps they are on. */ climb: Climb | null = null; /** How deep the steps are that they are on, or will be in a moment, metres (0: none), and how much these rise per metre. */ tread = 0; grade = 0; /** The speed they want now, and which share of that on even ground it is. */ wish = 0; ease = 1; /** A wall holds them up: since when, when it was felt last, and where that was. */ wall = 0; felt = -9; wallX = 0; wallZ = 0; /** Seconds for which others have been in their way. */ stuck = 0;
  // head
  look = 0; lookP = 0; /** Shoulders turned towards somebody while the hips stay on the seat. */ twist = 0; /** Seats are not all equally high: the ground under the soles over the plane of the body, metres in the world. */ sole = 0; wantLook = 0; wantLookP = 0; eye = 0; eyeP = 0; eyeT = 0; blinkT = 1; blink = 0; /** Seconds since the eyes and the head were moved last. */ looked = 0; glance = 0; glanceWait = 0; mood = 0; talking = 0; shuffle = 0;
  /** Held by a conversation with the player. */
  hurry = false; held = false; /** Somebody with a role in the game: the stage decides what they do. */ part: Part | null = null; /** Reaction to something the player did: which, and seconds until it shows. */ react = ''; reactIn = 0; aside = 0; asideTo = 1; /** Stepping closer or back in a conversation. */ step = 0;
  /** Goes up whenever this body begins a new life, so that a thing knows whether it is still theirs. */ stay = 0; nook: Nook | null = null; /** Normal of the ground (x, z) they sit or lie on. */ tiltX = 0; tiltZ = 0;
  readonly face = new Face(); greet = false; umbrella = false; act = 5; bag = ''; layer = 0; lod = 3; dressed = false; /** Sits in a vehicle: in nobody's way. */ carried = false; /** Distance to the camera, corrected for zoom. */ far = 1e9;
  /** The vehicle they look at before they cross a street. */ heed: { x: number; y: number; z: number } | null = null;
}
export class Group { /** Seconds for which they walk one behind the other because somebody has to pass. */ file = 0; members: Agent[] = []; x = 0; z = 0; speaker = 0; t = 0; life = 1e9; kind: Mode = 'walk' }
/** One of them is talking to the visitor: the others stay. */
const anyHeld = (g: Group | null): boolean => { if (g) for (const m of g.members) if (m.held || m.part) return true; return false; };

/** They turn on the spot, out of something that is no walking. */
const small = (a: Agent): boolean => a.shuffle > 0 && Math.abs(a.speed) < 0.22 && a.b.name === 'stroll' && a.a.kind !== 'move';

export interface SimHooks { visible(x: number, y: number, z: number, r: number): boolean; /** Give them a body: somebody who is not already near x, z. False when there is nobody left who could be met here. */ dress(a: Agent, x: number, z: number, as?: Wear, gender?: Gender): boolean; /** They have faded away. */ vanish(a: Agent): void }
const CLIPS = ['walk', 'walk2', 'walk3', 'brisk', 'quick', 'stroll', 'trot', 'jog', 'run', 'sprint', 'idle', 'wait', 'look', 'fidget', 'stretch', 'talk', 'talk2', 'listen', 'listen2', 'nod', 'laugh', 'text', 'call', 'umbrella', 'wave', 'sit', 'sit2', 'sitdown', 'standup', 'lawn', 'folded', 'prone', 'rise', 'read', 'cross', 'crossread', 'crosstype'] as const;
export type Clips = Record<(typeof CLIPS)[number], Clip>;

export class Sim {
  readonly agents: Agent[]; /** Those who are there, always in the same order; whoever comes joins at the next step, and somebody who has just left may still be in it. */ here: readonly Agent[] = []; private stale = true; graph: WalkGraph | null = null; world!: WorldQuery; seats: Seat[] = []; readonly taken = new Map<Seat, Agent>(); alive = 0; readonly clips: Record<Gender, Clips>; /** Who has just been put into the world. */ readonly newest: Agent[] = []; private head = new Int32Array(4096).fill(-1); private link: Int32Array; private seed = 20260; private probe = new THREE.Vector3();
  px = 0; py = 0; pz = 0; pvx = 0; pvz = 0; /** The player rides a bicycle, or passes fast enough to turn heads. */ riding = false; hustle = false; private frame = 0; time = 0; private outX = 0; private outZ = 0; private side = 0; private slowTo = 1; private sx = 0; private sz = 0; /** How much faster than usual people walk in this weather. */ private haste = 1; storm = false; private wet = false; /** How hard it rains, 0 … 1. */ private rain = 0; /** Whoever is moved just now has been in this rain for long. */ private long = false; /** Blankets, bags and books. */ things: Things | null = null; /** Those who are out in a wheelchair. */ wheels: Wheels | null = null; /** The steps of the stairs, and those whose feet are put on them. */ treads: Treads | null = null; climbs: Climbs | null = null; private flight: Ahead = { way: 0, steps: 0, deep: 0, grade: 0 }; /** Seconds per metre of distance after which a new step can be told from the old one. */ patience = 0.0015;

  /** Knows the streets: how fast somebody may go who comes to a kerb or is on the road. Set by the game. */ kerb: { heed(a: Agent, want: number): number; street(x: number, z: number, more: number): boolean; toward(x: number, z: number): number } | null = null;

  constructor(anim: AnimSet, max: number, private hooks: SimHooks) {
    this.agents = Array.from({ length: max }, () => new Agent()); this.link = new Int32Array(max); const get = (g: Gender) => Object.fromEntries(CLIPS.map((n) => [n, anim.clip(g, n)])) as Clips; this.clips = { m: get('m'), f: get('f') }; for (const a of this.agents) { a.a = a.b = this.clips.m.idle; a.gait = this.clips.m.walk; }
  }
  rnd = (): number => { let t = (this.seed = (this.seed + 0x6d2b79f5) | 0); t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  /** Is this inside a building, or right at its wall? */ indoors: (x: number, z: number) => boolean = () => false;
  private pick<T>(l: readonly T[]): T { return l[Math.floor(this.rnd() * l.length)]; }
  addSeats(l: readonly Seat[]): void { for (const s of l) this.seats.push(s); }

  // ---- appearing and leaving ------------------------------------------------------------------------------------------------------------
  blank(a: Agent): void {
    a.alive = true; a.speed = 0; a.group = null; a.seat = null; a.rising = false; a.mix = a.cap = 1; a.queue = null; a.over = null; a.ow = 0; a.overOn = false; a.back = false; a.held = false; a.za = a.zb = 0; a.look = a.lookP = a.twist = a.wantLook = a.wantLookP = 0; a.dodge = 0; a.unseen = 0; a.goal = 0; a.pause = 0; a.brink = false; a.shuffle = 0; a.talking = 0; a.slow = 1; a.part = null; a.react = ''; a.aside = 0; a.step = 0; a.shade = 1; a.gone = false; a.lag = this.rnd() * 0.04; a.moved = true; a.tour = null; a.timed = false; a.slant = 0; a.chair = null; a.waits = false; a.late = false; a.hurry = a.carried = false; a.right = a.behind = 0; a.stay++; a.nook = null; a.tiltX = a.tiltZ = 0; a.tread = a.grade = a.wish = a.stuck = 0; a.ease = 1; a.heed = null;
    a.glanceWait = this.rnd() * 3; a.glance = 0; a.blinkT = this.rnd() * 4; a.mood = this.rnd(); a.act = 4 + this.rnd() * 10; a.lane = 0.55 + this.rnd() * 0.45; a.bag = ''; a.umbrella = this.rnd() < 0.5; a.soaked = this.wet ? LONG : 0; a.minds = a.packed = a.dash = a.roof = false; a.duck = a.halt = a.guard = 0; a.roofT = this.rnd() * 0.4; this.alive++; this.stale = true; this.newest.push(a);
  }
  remove(a: Agent): void {
    if (!a.alive) return; a.alive = false; a.chair = null; this.climbs?.end(a); this.alive--; this.stale = true; if (a.seat) { this.taken.delete(a.seat); a.seat = null; } const g = a.group; a.group = null; if (g) { g.members.splice(g.members.indexOf(a), 1); if (g.members.length === 1) { g.members[0].group = null; g.members.length = 0; } }
  }
  /** Somebody for a group with its own plan, dressed as a visitor of the campus or for what they are going to do. */
  enlist(l: Leader, x: number, z: number, as: Wear = 'visitor', gender?: Gender): Agent | null { const a = this.free(); if (!a) return null; this.blank(a); if (!this.hooks.dress(a, x, z, as, gender)) { this.remove(a); return null; } a.tour = l; a.runner = false; a.mode = 'stand'; a.umbrella = !DRESSED_FOR_IT.has(as) || (as === 'lawn' && this.rnd() < 0.4); /* nobody plays football with an umbrella in the bag */ a.goal = 1e6; this.put(a, x, z); return a; }
  /** Nothing stands there. */
  room(x: number, z: number, r: number): boolean { return this.clear(x, z, r); }
  /** `here` as it is at this moment. A new list whenever somebody has come or gone, so that one may add and remove people while going through it. */
  present(): readonly Agent[] { if (this.stale) { this.stale = false; this.here = this.agents.filter((a) => a.alive); } return this.here; }
  free(): Agent | null { for (const a of this.agents) if (!a.alive) return a; return null; }
  private startWalk(a: Agent, e: number, dir: number, s: number): void {
    const g = this.graph!; a.mode = 'walk'; a.edge = e; a.dir = dir; a.s = s; a.next = this.onward(e, dir, a); const c = this.clips[a.gender]; a.gait = a.runner ? c.jog : a.pace > 1.48 ? c.brisk : a.pace < 1.05 ? c.stroll : a.mood < 0.4 ? c.walk : a.mood < 0.7 ? c.walk2 : c.walk3;
  }
  put(a: Agent, x: number, z: number, y?: number): void { a.x = x; a.z = z; a.y = a.floor = y ?? this.world.floorHeight(x, z, this.world.groundHeight(x, z) + 2.2); a.ahead = 0; }
  snap(a: Agent, c: Clip, t = this.rnd()): void { a.a = a.b = c; a.at = a.bt = t; a.mix = a.cap = 1; a.back = this.rnd() < 0.5; }

  /** One or more people on a path, `s` metres from its start in the direction they walk; `run`: friends who train together. Returns how many were placed. */
  spawnWalkers(e: number, n: number, dir: number, s: number, late = false, run = false): number {
    const g = this.graph!, st = g.start(e, dir), fx = g.ux[e] * dir, fz = g.uz[e] * dir, w = g.room(e, dir, s), P = w < 1.9 ? FILE : w < 4.3 || n < 3 ? PAIRS : WIDE, pace = run ? 2.65 + this.rnd() * 0.4 : 1.22 + this.rnd() * 0.36; let grp: Group | null = null, done = 0, o0 = 0; const W = this.world, high = (b: number): number => { const B = clamp(b, Math.min(0.3, g.len[e] / 2), g.len[e]), x = g.nx[st] + fx * B, z = g.nz[st] + fz * B, k = g.deck(e, dir, B); return W.floorHeight(x, z, k === undefined ? W.groundHeight(x, z) + 2.2 : k + 0.9); };
    if (this.kept(g.nx[st] + fx * s, g.nz[st] + fz * s, 0.5, true)) return 0; let back = 0; for (let i = 0; i < n; i++) back = Math.max(back, P[i][1]); if (s < back) { const b = s - back, y = high(0); if (Math.abs(floorAt(W, g.nx[st] + fx * b, g.nz[st] + fz * b, y) - y) > 0.5) s = Math.min(back + 0.1, g.len[e]); }   // the last ones would stand before its beginning: behind a door nobody sees that, but not beyond the edge of a landing
    for (let i = 0; i < n; i++) {
      const a = this.free(); if (!a) break; this.blank(a); if (n > 1) a.lane = 0.3 + a.lane * 0.4; if (i === 0) o0 = this.offset(w / 2, a.lane, n > 1 && w >= 1.9, n > 1, 0); const b = s - P[i][1], o = g.aisle(e, dir, b) ? clamp((g.lo + g.hi) / 2 + o0 + P[i][0], g.lo, g.hi) : o0 + P[i][0], mx = g.nx[st] + fx * b, mz = g.nz[st] + fz * b; let x = mx - fz * o, z = mz + fx * o; if (!this.hooks.dress(a, x, z, run ? 'run' : undefined)) { this.remove(a); break; }
      if (n > 1) { grp ??= new Group(); grp.members.push(a); a.group = grp; grp.t = 2 + this.rnd() * 4; a.right = P[i][0]; a.behind = P[i][1]; a.runner = run; } a.pace = (a.runner && !run ? 2.45 + this.rnd() * 0.6 : n > 1 ? pace * 0.92 : pace) * (0.4 + 0.6 * a.scale); if (late && n === 1 && !a.runner && this.rnd() < 0.07) { a.late = true; a.pace = 2.3 + this.rnd() * 0.5; }
      const h = high(b); let y = floorAt(W, x, z, h); if (Math.abs(y - h) > 0.2 + 0.4 * Math.abs(o)) { x = mx; z = mz; y = h; }   // not on the wall beside the way, nor below it
      this.startWalk(a, e, dir, s); this.put(a, x, z, y); a.yaw = Math.atan2(fx, fz); a.speed = a.pace; if (a.late) a.hurry = true; this.snap(a, a.late ? this.clips[a.gender].jog : a.gait); if (this.rnd() < 0.2 && n === 1 && !a.runner && !a.late && !this.wet) this.usePhone(a, this.rnd() < 0.7); done++;
    }
    if (run && done < 3) { for (const a of [...(grp?.members ?? [])]) this.hooks.vanish(a); return 0; }   // not enough people who are dressed for it
    this.lone(grp); return done;
  }
  /** Somebody in a wheelchair on one of the ways they can take, alone or with a friend beside them. */
  spawnWheels(e: number, dir: number, s: number, friend: boolean): number {
    const g = this.graph!, W = this.wheels!, a = this.free(); if (!a || !g.lane(e, dir)) return 0; this.blank(a); a.umbrella = false; const st = g.start(e, dir), fx = g.ux[e] * dir, fz = g.uz[e] * dir, X = (o: number, b: number): number => g.nx[st] + fx * b - fz * o, Z = (o: number, b: number): number => g.nz[st] + fz * b + fx * o;
    if (!this.hooks.dress(a, X(0, s), Z(0, s), 'chair')) { this.remove(a); return 0; } a.runner = false; a.pace = 1.02 + this.rnd() * 0.24; a.edge = e; a.dir = dir; const c = W.take(a); if (!c) { this.remove(a); return 0; } const yaw = Math.atan2(fx, fz), o = this.beside(a, e, dir, s), high = (x: number, z: number, b: number): number | undefined => { const d = g.deck(e, dir, b); return d === undefined ? d : this.world.floorHeight(x, z, d + 0.9); };
    this.startWalk(a, e, dir, s); this.put(a, X(o, s), Z(o, s), high(X(o, s), Z(o, s), s)); a.yaw = yaw; a.speed = a.pace; this.snap(a, this.clips[a.gender].sit); W.lie(a, c, 1); if (!friend || g.width[e] < 2.3) return 1;
    const b = this.free(); if (!b) return 1; this.blank(b); const x = X(o - 0.97, s), z = Z(o - 0.97, s); if (!this.hooks.dress(b, x, z)) { this.remove(b); return 1; } const grp = new Group(); grp.members.push(a, b); a.group = b.group = grp; grp.t = 2 + this.rnd() * 4; b.right = -0.97; b.behind = 0.06; b.runner = false; b.pace = a.pace; this.startWalk(b, e, dir, s); this.put(b, x, z, high(x, z, s)); b.yaw = yaw; b.speed = b.pace; this.snap(b, b.gait); return 2;
  }
  /** Friends in a small circle, or somebody alone, next to a path `s` metres from its first node. */
  spawnStanding(e: number, n: number, s: number): number {
    const g = this.graph!, w = this.world, side = this.rnd() < 0.5 ? -1 : 1, off = side * (g.width[e] / 2 + (g.width[e] > 4 ? -this.rnd() * 1.8 : 0.7 + this.rnd() * 1.2)), cx = g.nx[g.a[e]] + g.ux[e] * s - g.uz[e] * off, cz = g.nz[g.a[e]] + g.uz[e] * s + g.ux[e] * off, r = n === 1 ? 0 : 0.3 + n * 0.095, turn = this.rnd() * TAU;
    const t = w.surfaceAt(cx, cz); if (g.steps[e] || g.decks.has(e) || t === 'mulch' || t === 'water' || t === 'asphalt' || t === 'track' || this.kept(cx, cz, r) || !this.clear(cx, cz, r + 0.45)) return 0; let grp: Group | null = null, done = 0;
    for (let i = 0; i < n; i++) {
      const a = this.free(); if (!a) break; this.blank(a); if (!this.hooks.dress(a, cx, cz)) { this.remove(a); break; } a.mode = 'stand'; a.runner = false; a.umbrella ||= this.wet; a.edge = e; a.pace = 1.2 + this.rnd() * 0.3; const an = turn + ((i + (this.rnd() - 0.5) * 0.16) / n) * TAU, x = cx + Math.sin(an) * r, z = cz + Math.cos(an) * r; this.put(a, x, z);
      a.yaw = n === 1 ? Math.atan2(-(cx - (g.nx[g.a[e]] + g.ux[e] * s)), -(cz - (g.nz[g.a[e]] + g.uz[e] * s))) + (this.rnd() - 0.5) * 1.6 : Math.atan2(cx - x, cz - z) + (this.rnd() - 0.5) * 0.35; const c = this.clips[a.gender];
      if (n > 1) { grp = this.join(grp, a, 'stand', cx, cz, 50 + this.rnd() * 160); this.snap(a, c.idle); } else { a.goal = 25 + this.rnd() * 70; this.snap(a, this.rnd() < 0.55 ? c.text : this.rnd() < 0.4 ? c.call : c.idle); }
      done++;
    }
    this.lone(grp); return done;
  }
  private join(g: Group | null, a: Agent, kind: Mode, x: number, z: number, life: number): Group { if (!g) { g = new Group(); g.kind = kind; g.x = x; g.z = z; g.life = life; g.t = this.rnd(); } g.members.push(a); a.group = g; return g; }
  /** People at a shuttle stop, in a loose row along the kerb, looking at the road. `heading`: towards it. */
  spawnWaiting(x: number, z: number, heading: number, n: number): number {
    const yaw = (this.kerb?.toward(x, z) || 0) || Math.PI - (heading * Math.PI) / 180, fx = Math.sin(yaw), fz = Math.cos(yaw); let done = 0;
    for (let i = 0; i < n; i++) {
      const o = (this.rnd() - 0.5) * 5.5, b = 0.5 + this.rnd() * 1.3, px = x - fz * o - fx * b, pz = z + fx * o - fz * b; if (this.kerb?.street(px, pz, 0.3) || !this.clear(px, pz, 0.45) || this.crowded(px, pz, 0.75)) continue; const a = this.free(); if (!a) break; this.blank(a); if (!this.hooks.dress(a, px, pz)) { this.remove(a); break; }
      a.runner = false; a.mode = 'stand'; a.waits = true; a.umbrella ||= this.wet; a.pace = 1.3; a.goal = 80 + this.rnd() * 260; this.put(a, px, pz); a.yaw = yaw + (this.rnd() - 0.5) * 1.1; const c = this.clips[a.gender], r = this.rnd(); this.snap(a, r < 0.5 ? c.text : r < 0.58 ? c.call : r < 0.75 ? c.folded : r < 0.88 ? c.wait : c.idle); done++;
    }
    return done;
  }
  /** Somebody within r metres? Uses the grid of the last step, which is good enough for finding a place. */
  private crowded(x: number, z: number, r: number): boolean { for (const b of this.agents) if (b.alive && !b.carried && (b.x - x) ** 2 + (b.z - z) ** 2 < r * r) return true; return false; }
  /** Nobody else could be found for this group: it is just one person. */
  private lone(g: Group | null): void { if (g && g.members.length === 1) { g.members[0].group = null; if (g.members[0].mode === 'stand') g.members[0].goal = 25 + this.rnd() * 60; g.members.length = 0; } }
  /** Somebody on this seat, often with friends on the seats beside it. `seats`: those in the neighbourhood. */
  spawnSeated(q: Seat, seats: readonly Seat[]): number {
    const chair = q.kind === 'chair', r = this.rnd(), many = chair ? (r < 0.34 ? 1 : r < 0.7 ? 2 : r < 0.9 ? 3 : 4) : r < 0.5 ? 1 : r < 0.86 ? 2 : 3, L = [q], reach = chair ? 2 : 1.7; for (const t of this.taken.keys()) if (Math.hypot(t.x - q.x, t.z - q.z) < 0.9) return 0; if (Math.hypot(this.px - q.x, this.pz - q.z) < 1.1) return 0;   // nobody squeezes in beside a stranger
    while (L.length < many) { let best: Seat | null = null, bd = reach; for (const s of seats) { if (L.includes(s) || Math.abs(s.y - q.y) > 0.5) continue; const d = Math.hypot(s.x - q.x, s.z - q.z); if (d < bd && d > 0.4 && !this.seatTaken(s) && L.every((o) => Math.hypot(o.x - s.x, o.z - s.z) > 0.72)) { bd = d; best = s; } } if (!best) break; L.push(best); }
    let grp: Group | null = null, done = 0; const x = L.reduce((p, s) => p + s.x, 0) / L.length, z = L.reduce((p, s) => p + s.z, 0) / L.length;
    for (const s of L) {
      const a = this.free(); if (!a) break; this.blank(a); if (!this.hooks.dress(a, s.x, s.z)) { this.remove(a); break; } a.runner = false; a.mode = 'sit'; a.seat = s; this.taken.set(s, a); a.scale = Math.min(a.scale, 1.02); a.pace = 1.3; a.yaw = Math.PI - (s.heading * Math.PI) / 180; this.put(a, s.x, s.z, s.y - SEAT * a.scale); this.soles(a, s); const c = this.clips[a.gender]; this.snap(a, this.rnd() < 0.5 ? c.sit : c.sit2);
      if (L.length > 1) { grp = this.join(grp, a, 'sit', x, z, 90 + this.rnd() * 300); a.goal = 1e6; if (this.rnd() < 0.15) this.usePhone(a, true); } else { a.goal = 90 + this.rnd() * 300; if (this.rnd() < 0.6) this.usePhone(a, true); } done++;
      let left = false, right = false; for (const l of [L, seats]) for (const o of l) { const dx = o.x - s.x, dz = o.z - s.z, k = dx * Math.cos(a.yaw) - dz * Math.sin(a.yaw); if (dx * dx + dz * dz > 1 || Math.abs(k) < 0.3 || (l !== L && !this.taken.has(o))) continue; if (k > 0) left = true; else right = true; } a.nook = { ground: null, rug: false, side: left ? (right ? 0 : -1) : right || this.rnd() < 0.5 ? 1 : -1, back: false }; this.furnish(a);
    }
    if (grp && done === 1) grp.members[0].goal = 90 + this.rnd() * 200; this.lone(grp); return done;
  }
  furnish(a: Agent): void { this.things?.furnish(a, this.clips[a.gender]); }
  /** Down on the ground: as high and as steep as it is there. */
  settle(a: Agent, r = 0.45): void { const p = planeAt(this.world, a.x, a.z, r); a.y = a.floor = p.y; a.tiltX = p.nx; a.tiltZ = p.nz; a.nook = { ground: p, rug: false, side: this.rnd() < 0.5 ? 1 : -1, back: false }; }
  /** Their hands hold a book or carry their weight. */
  handsFull(a: Agent): boolean { const c = this.clips[a.gender]; return a.b === c.prone || a.b === c.read || a.b === c.crossread || a.b === c.rise; }
  /** On the grass around x, z: somebody alone with a book, a laptop or nothing to do, two side by side, or friends in a circle; on a blanket where the ground is even. */
  spawnLawn(x: number, z: number, n: number): number {
    const w = this.world, r = n === 1 ? 0 : 0.5 + n * 0.15, turn = this.rnd() * TAU; if (this.kept(x, z, r + 1.2) || this.indoors(x, z)) return 0; for (let i = 0; i < 5; i++) { const qx = x + Math.cos(i * 1.26) * (r + 0.9), qz = z + Math.sin(i * 1.26) * (r + 0.9), t = w.surfaceAt(qx, qz); if ((t !== 'grass' && t !== 'turf') || this.indoors(qx, qz)) return 0; } w.groundNormal(x, z, this.probe); if (this.probe.y < 0.985 || !this.clear(x, z, r + 0.6) || this.crowded(x, z, r + 2.4)) return 0; if (w.raycast(this.probe.set(x, w.groundHeight(x, z) + 1, z), UP, 25)) return 0;
    let grp: Group | null = null, done = 0; const way = this.toWay(x, z), P = planeAt(w, x, z, n < 3 ? 0.85 : 1), rug = this.things !== null && P.up + P.down < 0.055 && this.rnd() < (n === 1 ? 0.5 : 0.75), beside = n === 2 && this.rnd() < 0.55, study = this.rnd() < 0.3, out = way + (this.rnd() - 0.5) * 1.5, base = CIRCLE[n], bags = this.rnd() < 0.5 ? 1 : -1, L: Agent[] = []; let long = out, ahead = 0.1; if (rug) P.y += Math.max(0, P.up - 0.004) + 0.012;   // a blanket lies on what sticks out, and the lawn that is drawn is up to a centimetre higher than the one they walk on
    for (let i = 0; i < n; i++) {
      const a = this.free(); if (!a) break; this.blank(a); if (!this.hooks.dress(a, x, z, 'lawn')) { this.remove(a); break; } a.runner = false; a.mode = 'lawn'; const c = this.clips[a.gender], an = beside ? out + (i ? -0.5 : 0.5) * Math.PI : turn + ((i + (this.rnd() - 0.5) * 0.2) / n) * TAU, q = this.rnd();
      const pose = n === 1 ? (q < 0.24 ? c.read : q < 0.34 ? c.prone : q < 0.56 ? c.crossread : q < 0.76 ? c.crosstype : q < 0.87 ? c.cross : c.lawn) : !beside && q < 0.22 && Math.abs(Math.sin(an - way)) > 0.64 ? (q < 0.09 ? c.read : c.prone) : study ? (q < 0.55 ? c.crosstype : q < 0.8 ? c.crossread : c.cross) : q < 0.62 ? c.cross : q < 0.93 ? c.lawn : c.crosstype, lies = pose === c.read || pose === c.prone;   // somebody who lies there is seen from the side by those who pass: end on, a body is only a lump
      const d = n === 1 ? 0 : beside ? 0.42 : base + (lies ? 0.66 : pose === c.lawn ? 0.22 : 0), px = x + Math.sin(an) * d, pz = z + Math.cos(an) * d; this.put(a, px, pz, 0); this.settle(a, lies ? 0.65 : 0.4); a.yaw = beside ? out + (i ? 0.2 : -0.2) + (this.rnd() - 0.5) * 0.2 : n > 1 ? Math.atan2(x - px, z - pz) + (this.rnd() - 0.5) * 0.36 : lies ? way + (this.rnd() < 0.5 ? -1 : 1) * (0.7 + this.rnd() * 1.74) : way + (this.rnd() - 0.5) * 4;
      if (rug) { a.y = a.floor = heightOn(P, px, pz) + RUG; a.tiltX = P.nx; a.tiltZ = P.nz; } a.nook = { ground: rug ? P : a.nook!.ground, rug, side: beside ? (i ? -1 : 1) : n > 1 ? bags : a.nook!.side, back: n > 1 && !beside }; L.push(a); if (i === 0) { long = n === 1 ? a.yaw : beside ? out + Math.PI / 2 : an; if (n === 1) ahead = pose === c.read ? 0.25 : pose === c.prone ? -0.12 : pose === c.lawn ? 0.24 : 0.12; }
      if (n > 1) { grp = this.join(grp, a, 'lawn', x, z, 200 + this.rnd() * 500); a.goal = 1e6; } else a.goal = 200 + this.rnd() * 500; this.snap(a, pose); if ((pose === c.cross || pose === c.lawn) && this.rnd() < (n === 1 ? 0.7 : 0.12)) this.usePhone(a, true); done++;
    }
    if (rug) { const f = n === 1 ? long : beside ? out : 0, k = n === 1 || beside ? ahead : 0; this.things!.rug(n > 2, L, P, x + Math.sin(f) * k, z + Math.cos(f) * k, long + (this.rnd() - 0.5) * 0.24); } for (const a of L) this.furnish(a);
    if (grp && done === 1) grp.members[0].goal = 200; this.lone(grp); return done;
  }
  /** Direction from here to the nearest way. */
  private toWay(x: number, z: number): number { const g = this.graph, e = g ? g.nearest(x, z, 60) : -1; if (!g || e < 0) return this.rnd() * TAU; const s = clamp((x - g.nx[g.a[e]]) * g.ux[e] + (z - g.nz[g.a[e]]) * g.uz[e], 0, g.len[e]); return Math.atan2(g.nx[g.a[e]] + g.ux[e] * s - x, g.nz[g.a[e]] + g.uz[e] * s - z); }
  private plots: { x: number; z: number; r: number; by: Leader | null }[] = []; /** The same, but whoever comes by may walk through. */ private quiet: { x: number; z: number; r: number; by: Leader | null }[] = [];
  /** A round place where somebody plays: nobody settles down there, and those who stand or sit there leave. r = 0 gives it back. `by`: they are close together there, so nobody walks through either. */
  keepFree(x: number, z: number, r: number, by: Leader | null = null): void { const l = by ? this.plots : this.quiet, i = l.findIndex((p) => p.by === by && Math.hypot(p.x - x, p.z - z) < 1); if (i >= 0) l.splice(i, 1); if (r <= 0) return; l.push({ x, z, r, by }); for (const a of this.agents) if (a.alive && !a.held && (a.mode === 'stand' || a.mode === 'lawn') && this.kept(a.x, a.z, 0.5)) this.soon(a, 3); }
  kept(x: number, z: number, more: number, shut = false): boolean { if (!shut && this.kerb?.street(x, z, more)) return true; for (const l of shut ? [this.plots] : [this.plots, this.quiet]) for (const p of l) if ((p.x - x) ** 2 + (p.z - z) ** 2 < (p.r + more) ** 2) return true; return false; }
  /** Whoever comes along such a place goes round it, on the side on which they are anyway: where to head for (`outX`, `outZ`) instead of tx, tz. */
  private skirt(a: Agent, tx: number, tz: number): void {
    this.outX = tx; this.outZ = tz; for (const p of this.plots) {
      const dx = p.x - a.x, dz = p.z - a.z, R = p.r + 0.4, d = Math.hypot(dx, dz); if (d > R + 5) continue; const hx = this.outX - a.x, hz = this.outZ - a.z, l = Math.hypot(hx, hz) || 0.01, off = (dz * hx - dx * hz) / l; if (dx * hx + dz * hz < 0 || Math.abs(off) > R) continue;
      const turn = d > R ? Math.asin(R / d) : (2 - d / R) * Math.PI * 0.5, now = Math.atan2(hx, hz), yaw = now + wrap(Math.atan2(dx, dz) + (off > 0 ? turn : -turn) - now) * soft(clamp((R + 5 - d) / 3, 0, 1)); this.outX = a.x + Math.sin(yaw) * l; this.outZ = a.z + Math.cos(yaw) * l;
    }
  }
  /** They will be off within so many seconds, the whole group together. */
  private soon(a: Agent, seconds: number): void { if (a.part || a.tour || a.rising) return; const g = a.group; if (g && g.members.length > 1) { if (g.life > seconds) g.life = this.rnd() * seconds; } else if (a.goal > seconds) a.goal = this.rnd() * seconds; }
  /** Benches with a lamp beside them. */ readonly lit = new Set<Seat>(); /** 1: it gets dark, 2: it is dark. */ private dusk = 0;
  private clear(x: number, z: number, r: number): boolean { this.probe.set(x, this.world.groundHeight(x, z), z); return !this.world.resolveCapsule(this.probe, r, 1.7); }
  freeSeat(a: Agent): void { if (a.seat) this.taken.delete(a.seat); a.seat = null; }
  takeSeat(a: Agent, s: Seat): void { this.freeSeat(a); a.seat = s; this.taken.set(s, a); this.soles(a, s); }
  /** Where the feet of somebody on this seat find the ground; on a high wall they dangle. */
  private soles(a: Agent, s: Seat): void { const yaw = Math.PI - (s.heading * Math.PI) / 180, y = this.world.floorHeight(s.x + Math.sin(yaw) * 0.45, s.z + Math.cos(yaw) * 0.45, s.y + 0.2) - (s.y - SEAT * a.scale); a.sole = y < -0.11 || y > 0.2 ? 0 : clamp(y, -0.08, 0.15); }
  /** Somebody leaves the group they were in; the others carry on. */
  leave(a: Agent): void { const g = a.group; a.group = null; if (!g) return; g.members.splice(g.members.indexOf(a), 1); if (g.members.length === 1) { g.members[0].group = null; g.members.length = 0; } }
  /** `him`: a place right beside the visitor counts as taken too, so that nobody sits down on him. */
  seatTaken(s: Seat, him = true): boolean { if (this.taken.has(s)) return true; for (const q of this.taken.keys()) if (Math.abs(q.x - s.x) < 0.3 && Math.abs(q.z - s.z) < 0.3) return true; return him && Math.hypot(this.px - s.x, this.pz - s.z) < 0.55; }

  /** Another body has taken this one's place: carry on with its own version of the same movements. */
  regender(a: Agent): void { const c = this.clips[a.gender] as Record<string, Clip>, was = this.clips[a.gender === 'm' ? 'f' : 'm'] as Record<string, Clip>, swap = (x: Clip): Clip => { for (const k in was) if (was[k] === x) return c[k]; return x; }; a.a = swap(a.a); a.b = swap(a.b); a.gait = swap(a.gait); if (a.queue) a.queue = swap(a.queue); if (a.over) a.over = swap(a.over); }

  // ---- what a body does --------------------------------------------------------------------------------------------------------------------
  /** Fade to another clip. `z`: offset of the pelvis while it plays (sitting down and getting up start from the seat). */
  play(a: Agent, c: Clip, seconds = 0.4, t = -1, z = 0): void {
    if (a.b === c && a.queue === null) return; if (a.cap < 1) { if (c !== a.b) a.shuffle = 0; if (c.kind !== 'move' && a.a.kind === 'loop') { this.halts(a, seconds); if (a.b === c) return; } } if (a.mix < 1 || a.cap < 1) { a.queue = c; return; }
    a.a = a.b; a.at = a.bt; a.za = a.zb; a.b = c; a.bt = t >= 0 ? t : c.kind === 'once' ? 0 : this.rnd(); a.zb = z; a.mix = 0; a.fade = 1 / seconds; a.back = false; if (small(a)) a.cap = 0.5;
  }
  /** The small steps of a turn on the spot are over: they and what lies under them change places, each as strong as it was, and the steps fade out. */
  private halts(a: Agent, seconds: number): void { const w = 1 - soft(a.mix) * a.cap, { b, bt, zb } = a; a.b = a.a; a.bt = a.at; a.zb = a.za; a.a = b; a.at = bt; a.za = zb; a.mix = 0.5 - Math.sin(Math.asin(1 - 2 * w) / 3); /* soft(mix) = w */ a.cap = 1; a.fade = 0.4 / seconds; a.back = false; a.queue = null; }
  overlay(a: Agent, c: Clip | null, mask: Mask = Mask.None): void { if (!c) { a.overOn = false; return; } if (a.over !== c) { if (a.ow > 0.05) { a.overOn = false; return; } a.over = c; a.ot = a.once ? 0 : this.rnd() * 0.6; a.overBack = false; } else if (a.once) a.ot = 0; a.mask = mask; a.overOn = true; }
  usePhone(a: Agent, text: boolean): void { const c = this.clips[a.gender]; this.overlay(a, text ? c.text : c.call, Mask.RightArm); a.act = 8 + this.rnd() * 25; }
  /** What they hold. `under`: whatever is laid over the movement of the body, a phone under an umbrella. */
  prop(a: Agent, under = false): Prop { const c = this.clips[a.gender], o = a.ow > 0.45 && !under ? a.over : a.mix > 0.5 ? a.b : a.a; return o === c.text || o?.name === 'photo' ? 'phone_text' : o === c.call ? 'phone_call' : o === c.umbrella ? 'umbrella' : ''; }

  /** Their way leads through a place where something goes on: then they aim at where it comes out again, on this way or on the next one, and count as being on that. `t`: metres along the way they would aim at; returns those they do. */
  private past(a: Agent, t: number): number {
    const g = this.graph!; for (const p of this.plots) {
      const R = p.r + 0.5; if (!p.by || (p.x - a.x) ** 2 + (p.z - a.z) ** 2 > (R + 4) ** 2) continue;
      for (let i = 0; i < 4; i++) {
        const n = g.start(a.edge, a.dir), fx = g.ux[a.edge] * a.dir, fz = g.uz[a.edge] * a.dir, u = (p.x - g.nx[n]) * fx + (p.z - g.nz[n]) * fz, h = R * R - (p.x - g.nx[n] - fx * u) ** 2 - (p.z - g.nz[n] - fz * u) ** 2; if (h <= 0) break; const half = Math.sqrt(h); if (t < u - half || t > u + half) break;
        if (u + half < g.len[a.edge] || !a.next) { t = u + half; break; } a.edge = Math.abs(a.next) - 1; a.dir = Math.sign(a.next); a.next = this.onward(a.edge, a.dir, a); t = 0;
      }
    } return t;
  }
  /** Point on the way ahead: `t` metres along the current edge, running over into the next, `o` metres right of the middle. */
  private point(a: Agent, t: number, straight: boolean): void {
    const g = this.graph!; let e = a.edge, d = a.dir; if (!straight && a.next && t > g.len[e] + this.cut) { const n = Math.abs(a.next) - 1, whole = this.whole(a, n); if (whole && g.laned(e)) t = Math.min(t, g.len[e] + 0.3); else { t += this.into - this.cut - g.len[e]; d = Math.sign(a.next); e = n; t = Math.min(t, whole ? 0.1 : g.len[e]); } }
    const n = g.start(e, d), fx = g.ux[e] * d, fz = g.uz[e] * d, o = this.beside(a, e, d, t); this.outX = g.nx[n] + fx * t - fz * o; this.outZ = g.nz[n] + fz * t + fx * o;
  }

  /** Metres from the end of a way (negative: before it) where the lane crosses the lane of the next one, and how far along the next that is. */ private cut = 0; private into = 0;
  /** Onto stairs and off them nobody cuts the corner: they would step over the side of the flight. */
  private whole(a: Agent, next: number): boolean { const g = this.graph!; return !a.chair && next !== a.edge && (g.laned(a.edge) || g.laned(next)); }
  /**
   * The bend from this way into the next. At a turn to the right the lanes cross before the end; and where it goes back, sharply or the whole way, the point ahead would lie behind somebody before they reach the end, and they would go round
   * in circles in front of it. Returns from where on they are on the next way; where there is no way on for wheels, that is well before the stairs. `look`: metres they look ahead.
   */
  private bend(a: Agent, look: number): number {
    const g = this.graph!, e = a.edge, n = Math.abs(a.next) - 1; this.cut = this.into = 0; if (n < 0) return g.len[e] - 0.3; if (a.chair && n === e) return g.len[e] - 2.2; const d = Math.sign(a.next), fx = g.ux[e] * a.dir, fz = g.uz[e] * a.dir, hx = g.ux[n] * d, hz = g.uz[n] * d, cos = fx * hx + fz * hz, sin = fx * hz - fz * hx;
    const o = this.beside(a, e, a.dir, g.len[e]), q = this.beside(a, n, d, 0); if (this.whole(a, n)) return g.len[e] - 0.3 - (g.laned(e) ? 0 : clamp(q * sin, -1, 2)); if (sin > 0.3) { this.cut = clamp((o * cos - q) / sin, -2, 0); this.into = Math.max(0, this.cut * cos + o * sin); }
    return g.len[e] + (cos > 0.95 ? 0 : Math.min(0, ((this.into + look - this.cut) * cos - q * sin) / (1 - cos))) - 0.3;
  }
  private ghost: Agent | null = null;
  /** Would a wheelchair get round the corner from this way into that one?  It is taken in thought, a hand's breadth at a time. */
  private rounds(a: Agent, e: number, dir: number, next: number): boolean {
    const g = this.graph!, W = this.wheels!, q = (this.ghost ??= new Agent()); q.edge = e; q.dir = dir; q.next = next; q.lane = a.lane; q.group = a.group; q.chair = a.chair; q.dodge = 0; const s0 = Math.max(0, g.len[e] - 2.7), o = this.beside(q, e, dir, s0), n = g.start(e, dir), fx = g.ux[e] * dir, fz = g.uz[e] * dir, STEP = 0.12, deck = g.deck(e, dir, s0); let on = false;
    q.x = g.nx[n] + fx * s0 - fz * o; q.z = g.nz[n] + fz * s0 + fx * o; q.yaw = Math.atan2(fx, fz); q.y = this.world.floorHeight(q.x, q.z, (deck ?? this.world.groundHeight(q.x, q.z)) + 0.9); W.begin(q);
    for (let i = 0; i < 90; i++) {
      const n = g.start(q.edge, q.dir); q.s = (q.x - g.nx[n]) * g.ux[q.edge] * q.dir + (q.z - g.nz[n]) * g.uz[q.edge] * q.dir; const look = 1.6 - (on ? 0 : this.corner(q) * 0.75); if (!on && q.s >= this.bend(q, look)) { on = true; q.edge = Math.abs(next) - 1; q.dir = Math.sign(next); q.next = 0; continue; } if (on && (q.s > 2.4 || q.s > g.len[q.edge] - 0.2)) return true;
      this.point(q, Math.max(0, q.s) + look, on); const dx = this.outX - q.x, dz = this.outZ - q.z, turn = wrap(Math.atan2(dx, dz) - q.yaw); if (Math.abs(turn) > 1.6) return W.spins(q); q.yaw += (2 * Math.sin(turn) * STEP) / Math.max(0.6, Math.hypot(dx, dz)); q.x += Math.sin(q.yaw) * STEP; q.z += Math.cos(q.yaw) * STEP; if (!W.passes(q, i)) return false;
    } return false;
  }
  /** 0 … 1: a corner is close ahead, and how sharp it is. */
  private corner(a: Agent): number { const g = this.graph!, e = a.edge, n = Math.abs(a.next) - 1; if (n < 0 || n === e) return 0; return clamp(1 - (g.ux[e] * g.ux[n] + g.uz[e] * g.uz[n]) * a.dir * Math.sign(a.next), 0, 1) * clamp((2.8 - (g.len[e] - a.s)) / 1.4, 0, 1); }
  /** Metres right of the middle of a way where they go, `t` metres after its beginning in the direction `dir`. */
  private beside(a: Agent, e: number, dir: number, t: number, plain = false): number {
    const g = this.graph!, half = g.width[e] / 2; if (a.chair && g.lane(e, e === a.edge ? a.dir : Math.sign(a.next))) return !plain && a !== this.ghost && e === a.edge && a.chair.past === a.chair.past ? a.chair.past : clamp(this.offset(half, a.lane, a.group !== null, a.group !== null, 0), Math.min(g.lo + 0.05, (g.lo + g.hi) / 2), Math.max(g.hi - 0.05, (g.lo + g.hi) / 2));
    if (g.aisle(e, dir, t)) { const w = (g.hi - g.lo) / 2; return (g.lo + g.hi) / 2 + clamp(this.offset(w + 0.3, a.lane, a.group !== null && formation(a.group, w * 2 + 0.6) !== FILE, a.group !== null, a.dodge), -w, w); }
    return g.road[e] ? half - 0.4 : this.offset(half, a.lane, a.group !== null && formation(a.group, half * 2) !== FILE, a.group !== null, a.dodge);
  }
  /** On stairs also friends keep to the lane: is this place on the way of the first of them, but beside its lane? Then the nearest one on it is put into `outX`, `outZ`. */
  private inLane(a: Agent, x: number, z: number): boolean {
    const g = this.graph!, e = a.edge, n = g.start(e, a.dir), fx = g.ux[e] * a.dir, fz = g.uz[e] * a.dir, dx = x - g.nx[n], dz = z - g.nz[n], t = dx * fx + dz * fz, o = dz * fx - dx * fz; if (t < 0 || t > g.len[e] || !g.aisle(e, a.dir, t) || (o >= g.lo && o <= g.hi)) return false;
    const q = clamp(o, g.lo, g.hi); this.outX = g.nx[n] + fx * t - fz * q; this.outZ = g.nz[n] + fz * t + fx * q; return true;
  }
  /** Metres right of the middle of a way. With somebody at their left they keep far enough over to leave the other half free. */
  private offset(half: number, lane: number, abreast: boolean, friends: boolean, dodge: number): number { const room = Math.max(0, half - 0.48 - (friends ? 0.2 : 0)); return clamp(Math.max(room * lane, abreast ? Math.min(1.24, half - 0.32) : 0) + dodge, -half + 0.3, half + 0.55); }
  /** The way on after an edge. */
  private onward(e: number, dir: number, a: Agent): number {
    const g = this.graph!; if (a.chair) { const not: number[] = []; for (;;) { const n = g.next(e, dir, this.rnd, not), q = Math.abs(n) - 1; if (q === e || this.rounds(a, e, dir, n)) return n; not.push(q); } }
    return g.next(e, dir, this.rnd);
  }
  /** Another way on for somebody whose direction has changed. */
  replan(a: Agent): void { a.next = this.onward(a.edge, a.dir, a); }
  /** Out of the world, together with the friends. */
  fade(a: Agent): void { if (!a.group) { a.gone = true; return; } for (const m of a.group.members) if (!m.held && !m.part) m.gone = true; }

  /** How fast they run through the rain, m/s: the harder it comes down, the faster. */
  private rush(a: Agent): number { return (2.5 + 0.9 * clamp((this.rain - 0.12) / 0.88, 0, 1) + (a.mood - 0.5) * 0.7) * (0.4 + 0.6 * a.scale); }
  /** In the rain whoever has nothing to hold over their head runs, all but those who are at it anyway or on wheels. Under a roof they walk. Friends do what the first of them does. */
  private flees(a: Agent, lead: Agent | null, dt: number): boolean {
    if (lead && !lead.chair) { a.umbrella = lead.umbrella; a.roof = lead.roof; return lead.dash; } if (lead) a.umbrella ||= this.wet; if (!a.minds || a.umbrella || a.runner || a.chair) { a.roof = false; a.halt = 0; return false; } return !this.roofed(a, dt);
  }
  /** A roof over them and over the next steps, looked for where one can see it. Some wait there for a while, where others get by. */
  private roofed(a: Agent, dt: number): boolean {
    if ((a.roofT -= dt) <= 0) { a.roofT = 0.35 + this.rnd() * 0.2; const was = a.roof, w = this.world, over = (d: number): boolean => !!w.raycast(this.probe.set(a.x + Math.sin(a.yaw) * d, a.y + 2, a.z + Math.cos(a.yaw) * d), UP, 26); a.roof = a.dist < 55 && over(0) && over(1.6); if (a.roof && !was) a.halt = this.rnd() < 0.4 ? 0.4 + this.rnd() * 1.2 : 0; }
    if (a.halt > 0 && (a.halt -= dt) <= 0 && a.roof) { const g = this.graph!, e = a.edge; if (g.width[e] > 2.2 && !g.steps[e] && !g.cross[e] && !a.climb && a.s > 1 && g.len[e] - a.s > 1) a.pause = 4 + this.rnd() * 9; } return a.roof;
  }

  private walk(a: Agent, dt: number): void {
    const g = this.graph!, grp = a.group, lead = grp && grp.members[0] !== a && grp.members[0].mode === 'walk' ? grp.members[0] : null; a.dash = this.flees(a, lead, dt); a.duck = this.long ? +a.dash : damp(a.duck, a.dash ? 1 : 0, 2.2, dt); a.hurry = a.late || a.duck > 0.08; let want = a.pace * (a.roof ? 1 : this.wet && a.chair ? 1.3 : this.wet && !a.umbrella && !grp ? this.haste * 1.14 : this.haste), tx: number, tz: number; if (a.duck > 0.01) want += Math.max(0, this.rush(lead ?? a) - want) * a.duck; else if (a.umbrella && a.minds && !a.runner) want = Math.min(want, 1.95);   // even those who are late: an umbrella is not for running
    if (a.gone) { this.steer(a, a.x + Math.sin(a.yaw) * 2, a.z + Math.cos(a.yaw) * 2, Math.max(0.6, Math.min(want, a.speed)), dt); return; } if (a.held || anyHeld(grp)) want = 0; if (a.pause > 0) { a.pause -= dt; want = 0; if (a.roof && a.speed === 0 && a.mix === 1 && a.b === this.clips[a.gender].idle && !a.held) this.play(a, this.pick([this.clips[a.gender].look, this.clips[a.gender].wait, this.clips[a.gender].folded]), 0.6); } else if (a.chair) this.wheels!.tire(a, dt);
    if (lead) {   // whoever is left far behind, or on another storey, walks on alone, on the ways: straight on to their friends there may be a wall or a sunken yard
      const q = formation(grp!, g.room(lead.edge, lead.dir, lead.s))[clamp(grp!.members.indexOf(a), 0, 4)], quick = grp!.file > 0 ? 2.8 : 1.4, fx = Math.sin(lead.yaw), fz = Math.cos(lead.yaw), runs = a.runner || a.dash, under = a.umbrella && a.minds; /* two umbrellas need more room than two people */ a.right = damp(a.right, q[0] * (under ? 1.28 : lead.chair || runs ? 1.16 : 1), quick, dt); a.behind = damp(a.behind, runs ? q[1] * 1.7 : (lead.chair && q[1] > 0.5 ? q[1] + 0.25 : q[1]) * (under ? 1.15 : 1), quick, dt); const R = a.right + a.dodge; let sx = lead.x - fz * R - fx * a.behind, sz = lead.z + fx * R - fz * a.behind; if (this.inLane(lead, sx, sz)) { sx = this.outX; sz = this.outZ; } const left = Math.hypot(sx - a.x, sz - a.z), rise = Math.abs(lead.y - a.y); if (!a.held && (left > 6.5 || rise > 3 || (left > 2.5 && rise > 1 && !lead.tread && !a.tread))) { this.leave(a); this.setOff(a); return; } const along = (sx - a.x) * fx + (sz - a.z) * fz;
      const over = Math.abs((sz - a.z) * fx - (sx - a.x) * fz); if (want > 0) want = clamp(Math.max(lead.speed + along * 1.3, over > 0.5 ? Math.min(1, over * 0.8) : 0), 0, under ? Math.min(2.1, want * 1.5) : want * 1.5); tx = sx + fx * 1.5; tz = sz + fz * 1.5; a.edge = lead.edge; a.dir = lead.dir; a.next = lead.next; a.s = lead.s;
    } else {
      const k = a.chair ? this.corner(a) : 0, look = a.chair ? 1.15 + a.speed * 0.5 - k * 0.75 : 0.9 + a.speed * 0.6; want *= 1 - 0.5 * k; let straight = false; for (let i = 0; i < 3; i++) {   // where along the path are we now; no bend begins more than 5 m before the end
        const n = g.start(a.edge, a.dir), fx = g.ux[a.edge] * a.dir, fz = g.uz[a.edge] * a.dir, end = g.ends[g.end(a.edge, a.dir)], leaves = end && want > 0 && a.unseen > 0.3; a.s = (a.x - g.nx[n]) * fx + (a.z - g.nz[n]) * fz; straight = !!leaves; if (a.s < g.len[a.edge] - 5 || a.s < (leaves ? g.len[a.edge] - 0.3 : this.bend(a, look))) break;
        if (leaves) { this.fade(a); return; } const nx = a.next; if (a.chair && Math.abs(nx) - 1 === a.edge) this.wheels!.back(a); a.edge = Math.abs(nx) - 1; a.dir = Math.sign(nx); a.next = this.onward(a.edge, a.dir, a);
      }
      let on = Math.max(0, a.s) + look; if (this.plots.length && !a.chair) on = this.past(a, on); this.point(a, on, straight); tx = this.outX; tz = this.outZ; if (this.kerb && a.dist < 200) { const w = this.kerb.heed(a, want); want = w < want && a.stuck > 0.4 ? 0 : w; }   // whoever finds others at the kerb waits behind them
    }
    if (this.plots.length && !a.chair) { this.skirt(a, tx, tz); tx = this.outX; tz = this.outZ; } this.steer(a, tx, tz, want, dt);
  }
  /** Turn towards a point, reach the wanted speed, put the feet down there and choose the gait that belongs to the speed. */
  steer(a: Agent, tx: number, tz: number, want: number, dt: number): void {
    if (a.chair) { this.wheels!.drive(a, tx, tz, want, dt); return; }
    const full = want, turn = wrap(Math.atan2(tx - a.x, tz - a.z) - (a.stuck > 0.3 ? clamp(a.dodge, -1.1, 1.1) : 0) - a.yaw), quick = a.part !== null && want > 2 ? 2.4 : 1; if (want > 0) { a.yaw = wrap(a.yaw + clamp(turn * 4.2 * quick, -2.8 * quick, 2.8 * quick) * dt); want *= 1 - 0.65 * Math.min(1, Math.abs(turn) / 1.6); } want *= a.slow; a.ease = 1; if (a.tread > 0 && full > 0) { const v = onSteps(full, a.tread, a.grade); a.ease = v / full; want = Math.min(want, v); } a.wish = want; a.stuck = full > 0.4 && a.vx * Math.sin(a.yaw) + a.vz * Math.cos(a.yaw) < 0.25 ? a.stuck + dt : Math.max(0, Math.min(a.stuck, 2) - dt);
    a.speed += clamp(want - a.speed, -brake(a) * dt, (a.runner || a.dash ? 2.4 : want > 2.2 ? 4.5 : 1.7) * dt); if (a.speed < 0.02 && want === 0) a.speed = 0;
    if (a.brink) { this.front(a, a.dist < 40 ? 0.35 : 0.9); if (a.brink) { a.speed = Math.min(a.speed, 0.4); a.dodge = damp(a.dodge, 0, 6, dt); if (a.group) a.group.file = 1.7; if (want > 0 && !a.gone) this.held(a); } else a.ahead = 0; }   // on the spot they turn away from it
    const st = a.brink ? 0 : a.speed * dt; if (a.brink) this.push(a, -0.25 * dt * Math.sin(a.yaw), -0.25 * dt * Math.cos(a.yaw), 0.1); else { a.x += Math.sin(a.yaw) * st; a.z += Math.cos(a.yaw) * st; } this.ground(a, st); const c = this.clips[a.gender], gait = a.part || a.hurry ? this.gaitFor(a, c) : a.gait;
    if (a.speed > 0.22) { if (a.b !== gait) { const cyc = a.b.kind === 'move'; this.play(a, gait, cyc ? 0.3 : 0.35, cyc ? a.bt : this.rnd() < 0.5 ? 0.26 : 0.76); } } else if ((want === 0 || (a.speed < 0.1 && a.stuck > 0.3)) && (a.b.kind === 'move' && a.shuffle <= 0)) this.play(a, c.idle, 0.35); if (a.shuffle > 0) a.shuffle = Math.max(0, a.shuffle - 3 * dt);
  }
  /** Gait for somebody whose speed changes: each keeps going a little beyond its range so that it does not flicker at the border. */
  private gaitFor(a: Agent, c: Clips): Clip {
    const v = a.speed / a.scale, b = a.b, on = (x: Clip, from: number): boolean => v > (b.kind === 'move' && b.speed >= x.speed ? from - 0.15 : from); if (on(c.trot, 2.2)) return on(c.sprint, 5.1) ? c.sprint : on(c.run, 3.5) ? c.run : on(c.jog, 2.6) ? c.jog : c.trot;
    return on(c.quick, 1.82) ? c.quick : on(c.brisk, 1.52) ? c.brisk : a.gait.kind === 'move' && a.gait.speed < 1.9 ? a.gait : c.walk;
  }
  /**
   * The floor `d` metres ahead. Whoever makes room for somebody on a bridge may look past its edge: they do not go down there. And where it is further down than stairs lead, or higher up, there is an edge or a wall:
   * nobody of the crowd goes on there (`brink`), whoever turns round on a landing or steps aside beside a drop.
   */
  private front(a: Agent, d: number): number {
    const w = this.world, X = a.x + Math.sin(a.yaw) * d, Z = a.z + Math.cos(a.yaw) * d, most = 0.25 + 0.95 * d; let h = floorAt(w, X, Z, a.y); a.brink = false;
    if (a.mode === 'walk' && !a.part && !a.tour) { const k = this.graph?.deck(a.edge, a.dir, a.s + d); if (k !== undefined && h < k - 0.6 && k < a.y + 1.5) { const q = floorAt(w, X, Z, k - 0.3); if (q > h + 0.3 && q < k + 0.4) h = q; } }   // far away they look so far ahead that a steep flight is already above their heads there, and what lies under it is not where they are going
    if (Math.abs(h - a.y) < most || a.mode !== 'walk' || a.part || a.tour) return h;
    if (h < a.y - 0.8) { const k = this.graph?.deck(a.edge, a.dir, a.s + d); if (k !== undefined && h < k - 1 && a.y > k - 1) return k; } const u = floorAt(w, a.x, a.z, a.y); if (Math.abs(h - u) < most) return h; a.brink = true; return u;
  }
  /** Height is looked up a step ahead and approached in a straight line, so stairs and ramps are smooth and queries are few. */
  ground(a: Agent, step: number): void {
    if (a.climb) { if ((a.ahead -= step) <= 0) { a.ahead = 0.35; this.front(a, 0.35); this.stairs(a); } return; }   // the rest is done by `Climb`
    if (a.ahead > step) { a.y += ((a.floor - a.y) * step) / a.ahead; a.ahead -= step; return; } if (step <= 0) { a.y = damp(a.y, a.floor, 6, 0.016); return; }
    a.y = a.floor; const d = Math.max(a.dist < 40 ? 0.35 : 0.9, step * 1.6); a.ahead = d; a.floor = this.front(a, d);   // whoever is far away and moves in big steps looks further
    if (this.treads && a.dist < 40) this.stairs(a);
  }
  /** Are there stairs under them or in front of them? There everybody goes slower, and near the visitor each foot is put on a step. */
  private stairs(a: Agent): void {
    const f = this.flight; a.tread = 0; if (a.climb) a.climb.near = false; if (!this.treads!.ahead(a.x, a.z, a.y, Math.sin(a.yaw), Math.cos(a.yaw), 1.5, f)) return; if (f.steps > 2 && f.way < 0.36 + Math.max(0, a.speed ** 2 - onSteps(Math.max(a.pace, a.speed), f.deep, f.grade) ** 2) / 3.2) { a.tread = f.deep; a.grade = f.grade; }
    if (f.way < 1.2) { if (a.climb) a.climb.near = true; else this.climbs?.begin(a); }
  }
  /** Somebody who stays where they are stands on what is under them, not on what was ahead. */
  level(a: Agent, dt: number): void { if (a.ahead > 0) { a.ahead = 0; a.floor = floorAt(this.world, a.x, a.z, a.y); } if (Math.abs(a.floor - a.y) > 0.002) a.y = damp(a.y, a.floor, 8, dt); }

  /** One more body in the way: adds to the wish to step aside (`side`), to slow down (`slowTo`) and to keep apart (`sx`, `sz`). `round`: on this side (1: right) because the body belongs to several who stand together, 0: on the nearer one. */
  private meet(a: Agent, dx: number, dz: number, ovx: number, ovz: number, reach: number, friend: boolean, body: number, round = 0): void {
    const fx = Math.sin(a.yaw), fz = Math.cos(a.yaw), d2 = dx * dx + dz * dz, d = Math.sqrt(d2) || 0.01; if (d < body) { const p = (body - d) / d; this.sx -= dx * p; this.sz -= dz * p; const la = dz * fx - dx * fz; if (a.speed > 0.15 && a.tour === null && a.part === null && dx * fx + dz * fz > Math.abs(la)) { const q = (la > 0.06 ? -0.8 : 0.8) * (body - d); this.sx -= fz * q; this.sz += fx * q; } } if (friend) return; if (a.chair) { this.wheels!.heed(a, dx, dz, ovx, ovz); return; }
    if (a.speed < (a.stuck > 0.3 ? 0.15 : 0.05)) { const ah = dx * fx + dz * fz, si = dz * fx - dx * fz; if (a.mode === 'walk' && ah > 0 && ah < 1.25 && Math.abs(si) < 0.5) this.side += round || (si > 0 ? -1.1 : 1.1); return; }   // somebody stands right in front: round them
    const rx = ovx - fx * a.speed, rz = ovz - fz * a.speed, r2 = rx * rx + rz * rz, t = r2 > 0.01 ? -(dx * rx + dz * rz) / r2 : 0, al = dx * fx + dz * fz, la = -dx * fz + dz * fx; if (al < -0.1) return;
    if (t > 0 && t < 2.8) { const qx = dx + rx * t, qz = dz + rz * t, m = Math.hypot(qx, qz); if (m < reach) { const l = -qx * fz + qz * fx; this.side += (round || (l > 0.1 ? -1 : 1)) * (reach - m) * (1 - t / 2.8) * 1.9; } }
    if (al > 0 && al < 1.25 && Math.abs(la) < 0.42) { const v = ovx * fx + ovz * fz; this.slowTo = Math.min(this.slowTo, clamp((al - 0.55) / 0.7 + v / Math.max(0.6, a.pace) + Math.max(0, Math.abs(la) - 0.22) * 5, 0, 1)); }
  }
  /** Several who stand together are passed as one, not through their middle: which side of them is nearer to somebody on their way. */
  private round(a: Agent, b: Agent): number {
    let x = 0, z = 0; const g = b.group; if (g) { if (g.kind !== 'stand' || g.members.length < 2) return 0; for (const m of g.members) { x += m.x; z += m.z; } x /= g.members.length; z /= g.members.length; } else { const m = b.tour?.middle; if (!m) return 0; x = m.x; z = m.z; }
    return (z - a.z) * Math.sin(a.yaw) - (x - a.x) * Math.cos(a.yaw) > 0 ? -1 : 1;
  }
  private avoid(a: Agent, dt: number): void {
    const cx = Math.floor(a.x / 4), cz = Math.floor(a.z / 4), L = this.agents; this.side = this.sx = this.sz = 0; this.slowTo = 1; if (a.chair) this.wheels!.look(a);
    for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) for (let k = this.head[((cx + i) & 63) * 64 + ((cz + j) & 63)]; k >= 0; k = this.link[k]) { const b = L[k]; if (b === a || Math.abs(b.y - a.y) > 1.5) continue; const dx = b.x - a.x, dz = b.z - a.z; const c = a.chair || b.chair ? 0.13 : 0; if (dx * dx + dz * dz < (a.duck > 0.5 || b.duck > 0.5 ? 34 : 12)) this.meet(a, dx, dz, Math.sin(b.yaw) * b.speed, Math.cos(b.yaw) * b.speed, 0.98 + c * 1.6, (b.group !== null && b.group === a.group) || (b.tour !== null && b.tour === a.tour), this.reach(a, b) + c, a.mode === 'walk' && b.mode === 'stand' ? this.round(a, b) : 0); if (a.wish < 0.05 && b.wish > 0.4 && dx * dx + dz * dz < 2) this.letBy(a, b, dt); }
    const dx = this.px - a.x, dz = this.pz - a.z, far = 5.5 + (this.hustle ? 2.2 * Math.hypot(this.pvx, this.pvz) : 0); if (dx * dx + dz * dz < far * far && Math.abs(this.py - a.y) < 1.6) this.meet(a, dx, dz, this.pvx, this.pvz, this.riding ? 1.5 : 1.05, a.part !== null && a.tour === null, 0.56); if (a.aside > 0) { a.aside -= dt; this.side += a.asideTo * 1.5; }
    if (a.chair) this.slowTo = this.wheels!.way(a, this.beside(a, a.edge, a.dir, a.s, true)); const { side, sx, sz } = this, slow = this.slowTo; if (a.group && a.mode === 'walk' && Math.abs(side) > 0.4) a.group.file = 1.7; a.dodge = damp(a.dodge, clamp(side, -1.6, 1.6), side ? 4 : 1.1, dt); a.slow = damp(a.slow, slow, slow < a.slow ? 10 : 3, dt);
    if (!a.chair && (a.mode === 'walk' || a.mode === 'stand')) { const l = Math.hypot(sx, sz); if (l > 0.001) { const m = Math.min(l, 1.3 * dt) / l; this.push(a, sx * m, sz * m); if (a.mode === 'walk' && !a.part && !a.tour) a.speed = Math.max(0, a.speed + 16 * m * Math.min(0, sx * Math.sin(a.yaw) + sz * Math.cos(a.yaw))); } }   // nobody walks on the spot in front of others
    if (a.dist < 30 && a.mode === 'walk' && !a.gone && !a.chair && ((this.frame + a.row) & 7) === 0) { this.probe.set(a.x, a.y, a.z); if (this.world.resolveCapsule(this.probe, 0.26, 1.7)) { this.push(a, clamp(this.probe.x - a.x, -0.12, 0.12), clamp(this.probe.z - a.z, -0.12, 0.12)); if (a.wish > 0.4 && !a.part && !a.tour) this.held(a); }
      if (!a.climb && !a.part && !a.brink) { const h = floorAt(this.world, a.x, a.z, a.y), off = Math.abs(h - a.y); if (off > 0.3 && off < 0.6 && Math.abs(h - a.floor) > 0.3) { a.floor = h; a.ahead = 0.15; } } }   // whoever has been pushed aside stands on what is there
  }
  /** Metres between two people: those who walk together or towards each other need more than somebody who passes others that stand, and whoever has been held up for a while squeezes through. */
  private reach(a: Agent, b: Agent): number { return (a.mode === 'walk' && b.mode === 'walk' ? 0.74 - 0.19 * clamp(Math.abs(a.wish - b.wish) / 0.6, 0, 1) : 0.55) - clamp((Math.max(a.stuck, b.stuck) - 1.5) * 0.12, 0, 0.3); }
  /** Those who stand on the way, at a kerb for instance, let somebody through: a small step to the side on which they are, never onto the road. */
  private letBy(a: Agent, b: Agent, dt: number): void {
    if (a.mode !== 'walk' || a.held || a.part || a.tour || a.chair || a.climb) return; const fx = Math.sin(b.yaw), fz = Math.cos(b.yaw), dx = a.x - b.x, dz = a.z - b.z, al = dx * fx + dz * fz, la = dz * fx - dx * fz, k = la > 0 ? 1 : -1, d = Math.min(0.6 - Math.abs(la), 0.7 * dt); if (al < -0.1 || al > 1.3 || d <= 0) return;
    const x = -fz * k * d, z = fx * k * d; if (this.kerb?.street(a.x + x * 20, a.z + z * 20, 0.2)) return; this.push(a, x, z, 0.1); const c = this.clips[a.gender]; a.shuffle = 1; if (a.b !== c.stroll) this.play(a, c.stroll, 0.25, 0.26); else a.bt = (a.bt + d * 1.6) % 1;
  }
  /** Moves somebody aside, but not over an edge. */
  private push(a: Agent, dx: number, dz: number, most = 0.5): void { if (a.dist > 60 || Math.abs(floorAt(this.world, a.x + dx, a.z + dz, a.y) - a.y) < most) { a.x += dx; a.z += dz; } }
  /** A wall is in their way. Whoever gets no further for a while turns round; a friend who has lost the others there goes on alone. */
  private held(a: Agent): void {
    const t = this.time; if (t - a.felt > 0.6 || Math.hypot(a.x - a.wallX, a.z - a.wallZ) > 0.5) { a.wall = t; a.wallX = a.x; a.wallZ = a.z; } a.felt = t; if (t - a.wall < 1.6) return; a.felt = -9; a.dodge = 0;
    if (a.group && a.group.members[0] !== a) this.leave(a); else { a.dir = -a.dir; a.s = this.graph!.len[a.edge] - a.s; this.replan(a); }
  }
  /** Calls `f` for everybody within r metres of x, z (at most about 120). Stops when it returns true. */
  within(x: number, z: number, r: number, f: (a: Agent, d2: number) => boolean | void): void {
    const L = this.agents, x0 = Math.floor((x - r) / 4), x1 = Math.min(x0 + 63, Math.floor((x + r) / 4)), z0 = Math.floor((z - r) / 4), z1 = Math.min(z0 + 63, Math.floor((z + r) / 4)); for (let i = x0; i <= x1; i++) for (let j = z0; j <= z1; j++) for (let k = this.head[(i & 63) * 64 + (j & 63)]; k >= 0; k = this.link[k]) { const a = L[k]; if (!a.alive) continue; const d2 = (a.x - x) ** 2 + (a.z - z) ** 2; if (d2 < r * r && f(a, d2) === true) return; }
  }
  private outs: Float32Array | null = null; private outN = 0; private outY = 0; private note = (a: Agent): boolean | void => { const o = this.outs!, n = this.outN * 4; if (n + 4 > o.length) return true; if (Math.abs(a.y - this.outY) > 2.5) return; const v = a.speed; o[n] = a.x; o[n + 1] = a.z; o[n + 2] = Math.sin(a.yaw) * v; o[n + 3] = Math.cos(a.yaw) * v; this.outN++; };
  /** x, z and velocity of the people around a point, four numbers each. Returns how many. */
  around(x: number, y: number, z: number, r: number, out: Float32Array): number { this.outs = out; this.outN = 0; this.outY = y; this.within(x, z, r, this.note); this.outs = null; return this.outN; }

  /** The player did something people notice. Those who can see (or hear) it answer after a moment, each in their own way. */
  noticed(what: 'wave' | 'cheer' | 'bell' | 'frisbee' | 'fall', x: number, y: number, z: number): void {
    const near: { a: Agent; k: number }[] = []; const v = Math.hypot(this.pvx, this.pvz);
    for (const a of this.agents) {
      if (!a.alive || a.held || a.timed || Math.abs(a.y - y) > 4) continue; const dx = a.x - x, dz = a.z - z, d = Math.hypot(dx, dz), turn = Math.abs(wrap(Math.atan2(-dx, -dz) - a.yaw));
      if (what === 'bell') { const al = v > 0.5 ? (dx * this.pvx + dz * this.pvz) / v : d; if (d > 18 || al < -1) continue; if (a.mode === 'walk' && v > 0.5) { const la = (-dx * this.pvz + dz * this.pvx) / v; if (Math.abs(la) < 2.2) { const k = la >= 0 ? 1 : -1, wx = (-this.pvz / v) * k, wz = (this.pvx / v) * k; a.aside = 1.6 + this.rnd() * 0.8; a.asideTo = -wx * Math.cos(a.yaw) + wz * Math.sin(a.yaw) >= 0 ? 1 : -1; } } if (d < 12) { a.react = 'look'; a.reactIn = 0.12 + this.rnd() * 0.3; } continue; }
      if (d > (what === 'cheer' ? 18 : 14) || turn > (what === 'cheer' || what === 'fall' ? 2.6 : 1.8) || this.prop(a) === 'phone_call') continue; near.push({ a, k: d + turn * 3 + this.rnd() * 3 });
    }
    near.sort((p, q) => p.k - q.k).slice(0, what === 'wave' ? 3 : what === 'cheer' ? 6 : 8).forEach(({ a }, i) => { a.react = what === 'wave' && i > 0 && this.rnd() < 0.35 ? 'look' : what; a.reactIn = 0.3 + this.rnd() * 0.6 + i * 0.25; });
  }
  private respond(a: Agent): void {
    const c = this.clips[a.gender], w = a.react; a.react = ''; a.reactIn = 0; if (!a.alive || a.held) return; a.glance = w === 'wave' ? 2.4 : w === 'look' ? 1.1 : 1.8; a.glanceWait = a.glance + 3; if (a.part || this.prop(a) === 'umbrella' || a.runner || a.dash || (a.chair && a.chair.free < 0.6)) return;
    if (w === 'wave') { if (a.over?.name === 'drink') return; a.once = true; this.overlay(a, c.wave, Mask.RightArm); } else if (w === 'cheer' && this.rnd() < 0.6) { a.once = true; this.overlay(a, c.laugh, Mask.Upper); }
  }

  /** Conversations: one speaks, the others listen, now and then somebody laughs. */
  private chat(g: Group, dt: number, env: EnvironmentState): void {
    if (g.file > 0) g.file -= dt; if (g.members.length < 2 || g.members[0].runner || g.members[0].dash) return; const held = anyHeld(g), bad = g.members[0].minds || env.snowfall > 0.4; if (held) return; g.t -= dt;
    if (g.kind !== 'walk') { g.life -= dt; if (g.life < 0 || bad) { this.breakUp(g); return; } }
    if (g.t > 0) return; g.t = 3.5 + this.rnd() * 7; let s = Math.floor(this.rnd() * g.members.length); if (s === g.speaker) s = (s + 1) % g.members.length; g.speaker = s;
    for (let i = 0; i < g.members.length; i++) {
      const m = g.members[i], c = this.clips[m.gender], r = this.rnd(); if (m.part || m.rising) continue; if (i === s) m.talking = g.t * (0.7 + r * 0.4); if (m.chair) continue;   // their hands are busy
      if (m.mode === 'stand') this.play(m, i === s ? (r < 0.5 ? c.talk : c.talk2) : r < 0.12 ? c.laugh : r < 0.32 ? c.nod : r < 0.46 ? c.folded : r < 0.73 ? c.listen : c.listen2, 0.5, this.rnd() * 0.6); else if (m.over === c.umbrella || this.handsFull(m) || (m.over === c.text && m.overOn && r < 0.7)) continue;
      else if (m.mode !== 'walk' && i !== s && r < 0.2) { m.once = true; this.overlay(m, r < 0.1 ? c.laugh : c.nod, Mask.Upper); } else this.overlay(m, i === s && r < 0.75 ? (r < 0.4 ? c.talk : c.talk2) : null, Mask.Arms);
    }
  }
  /** Time to go: whoever sits gets up, and when all of them stand they set off together. */
  private breakUp(g: Group): void { let up = true; for (const m of g.members) if (m.mode !== 'stand') { up = false; if (!m.rising && m.goal > 3) m.goal = this.rnd() * 2.5; } if (!up) return; g.kind = 'walk'; g.life = 1e9; for (const m of g.members) this.setOff(m, g.members[0]); }
  /** The nearest way that somebody can walk straight to, with no wall and no bank in between: what lies nearest may be a storey higher. If there is none, just the nearest. */
  private within40(a: Agent): number {
    const g = this.graph!, w = this.world, l = new Map<number, [number, number, number]>(); g.around(a.x, a.z, 40, (e, d, x, z) => { if (g.taste[e] > 0) l.set(e, [d, x, z]); }); const near = [...l].sort((p, q) => p[1][0] - q[1][0]); let left = 200;
    for (const [e, [d, x, z]] of near) { let y = a.y, i = 1; const n = Math.ceil(d / 0.45); for (; i <= n && left-- > 0; i++) { const X = a.x + ((x - a.x) * i) / n, Z = a.z + ((z - a.z) * i) / n, h = floorAt(w, X, Z, y); if (Math.abs(h - y) > 0.42 || w.groundHeight(X, Z) > y + 1) break; y = h; this.probe.set(X, y, Z); if (i > 2 && w.resolveCapsule(this.probe, 0.2, 1.7)) break; } if (i > n) return e; if (left <= 0) break; }
    const same = near.find(([, [, x, z]]) => Math.abs(w.floorHeight(x, z, w.groundHeight(x, z) + 2.2) - a.y) < 1.2) ?? near[0]; return same ? same[0] : -1;
  }
  /** Stop standing about and join the nearest path. */
  setOff(a: Agent, lead: Agent = a): void {
    const g = this.graph; a.waits = false; if (!g) return; if (lead !== a && lead.mode === 'walk') { this.startWalk(a, lead.edge, lead.dir, lead.s); return; } const e = this.within40(a); if (e < 0) { a.goal = -1; return; } const d = g.out[e] || (Math.cos(a.yaw - Math.atan2(g.ux[e], g.uz[e])) > 0 ? 1 : -1); this.startWalk(a, e, d, 0);
  }

  private gaze(a: Agent, dt: number, env: EnvironmentState): void {
    const to = (x: number, z: number): number => wrap(Math.atan2(x - a.x, z - a.z) - a.yaw); let look = 0, pitch = 0, fast = 4.5; const pd = Math.hypot(this.px - a.x, this.pz - a.z), pr = to(this.px, this.pz), eyes = (a.chair ? 1.2 : 1.6) * a.scale;
    if (a.group && a.group.members.length > 1) { const s = a.group.members[a.group.speaker % a.group.members.length], o = s === a ? a.group.members[(a.group.speaker + 1 + (Math.floor(Math.max(0, a.group.t) * 0.45) % (a.group.members.length - 1))) % a.group.members.length] : s; const r = to(o.x, o.z), k = a.mode === 'walk' ? (Math.sin(a.act * 0.9 + a.mood * 9) > 0.1 ? 0.75 : 0) : 0.9; look = clamp(r, -1.15, 1.15) * k; if (a.b === this.clips[a.gender].prone) pitch = -0.1; else if (a.chair !== o.chair) pitch = (a.chair ? -0.24 : 0.3) * k; }
    else if (a.mode === 'walk') { look = Math.sin(a.act * 0.37 + a.mood * 20) * 0.16; pitch = a.umbrella || env.rain < 0.2 ? 0.02 : 0.24; } else look = Math.sin(a.act * 0.23 + a.mood * 20) * 0.45; if (a.duck > 0.3 && a.mode === 'walk') { look = Math.sin(a.act * 0.37 + a.mood * 20) * 0.1; pitch = 0.2; }
    if (a.part || a.tour) { const w = a.part ? a.part.watching() : a.tour!.watching(a); if (w) { const d = Math.max(0.5, Math.hypot(w.x - a.x, w.z - a.z)); look = clamp(to(w.x, w.z), -1.25, 1.25); pitch = clamp(Math.atan2(a.y + (a.mode === 'sit' ? 1.16 : a.mode === 'lawn' ? 0.78 : 1.6) * a.scale - w.y, d), -0.55, 0.6); fast = 6; } }
    const c = this.clips[a.gender], page = a.mode === 'lawn' && (a.b === c.read || a.b === c.crossread || a.b === c.crosstype) && a.talking <= 0 && Math.sin(a.act * 0.43 + a.mood * 40) < (a.group ? 0.45 : 0.86); let down = 0; if (page && !(a.part && a.part.watching())) { look = Math.sin(a.act * 1.3 + a.mood * 9) * 0.05; pitch = a.b === c.read ? 0.30 : 0.42; down = 0.26; fast = 3.2; }
    const p = this.prop(a); if (p === 'phone_text') { look = a.mode === 'walk' ? -0.12 : -0.05; pitch = a.b === this.clips[a.gender].text ? 0.06 : 0.46; }
    if (a.heed && a.mode === 'walk') { const w = a.heed; look = clamp(to(w.x, w.z), -1.3, 1.3); pitch = clamp(Math.atan2(a.y + eyes - w.y, Math.max(1, Math.hypot(w.x - a.x, w.z - a.z))), -0.3, 0.3); fast = 6; }
    a.glanceWait -= dt; if (a.glance > 0) a.glance -= dt; else if (a.glanceWait <= 0 && pd < (this.hustle ? 9 : 5.5) && Math.abs(pr) < (this.hustle ? 1.9 : 1.35) && Math.abs(this.py - a.y) < 2) { if (this.rnd() < (p === 'phone_text' ? 0.25 : this.hustle ? 0.95 : 0.7)) a.glance = 0.7 + this.rnd() * 1.6; a.glanceWait = a.glance + 2.5 + this.rnd() * 7; }
    if (a.held || a.glance > 0) { look = clamp(pr, -1.2, 1.2); pitch = clamp(Math.atan2(a.y + eyes - (this.py + 1.62), Math.max(0.6, pd)), -0.5, 0.5); fast = a.held ? 10 : 7; if (a.mode === 'sit' || a.mode === 'lawn') pitch = clamp(Math.atan2(a.y + (a.mode === 'sit' ? 1.16 : 0.78) - (this.py + 1.62), Math.max(0.6, pd)), -0.6, 0.4); }
    const low = a.mode === 'sit' || a.mode === 'lawn' || a.chair !== null, aim = a.held ? pr : a.part && a.talking > 0 ? look : 0, most = a.chair ? 0.4 * a.chair.free : !low || a.b === c.prone || a.b === c.read ? 0 : a.b === c.crossread || a.b === c.crosstype ? 0.16 : 0.6, twist = clamp(aim * 0.42, -most, most); a.twist = damp(a.twist, twist, 3.2, dt); if (low) look = clamp((a.held ? pr : look) - a.twist, -1.2, 1.2);
    if (a.timed) look = pitch = 0;   // the recording knows where they look
    a.look = damp(a.look, look, fast, dt); a.lookP = damp(a.lookP, pitch, fast, dt); a.eyeT -= dt; if (a.eyeT < 0) { a.eyeT = 0.5 + this.rnd() * 2.6; a.wantLook = (this.rnd() - 0.5) * 0.26; a.wantLookP = (this.rnd() - 0.5) * 0.1; } const calm = a.held || a.glance > 0 ? 0.25 : 1; a.eye = damp(a.eye, a.wantLook * calm + clamp((look - a.look) * 0.6, -0.4, 0.4), 22, dt); a.eyeP = damp(a.eyeP, a.wantLookP * calm + (a.held || a.glance > 0 ? 0 : down), 22, dt);
    a.blinkT -= dt; if (a.blinkT < 0) { a.blinkT = 1.6 + this.rnd() * 5; a.blink = 1; } if (a.blink > 0) a.blink = Math.max(0, a.blink - dt / 0.17); if (a.talking > 0) a.talking -= dt;
  }

  /** People in a standing or sitting mode, minding their own business. */
  private rest(a: Agent, dt: number, env: EnvironmentState): void {
    const c = this.clips[a.gender], bad = a.minds || env.snowfall > 0.4; a.act += dt; if (a.held) { this.face(a, dt); return; } if (a.speed !== 0) a.speed = 0; if (this.dusk > 0 && (a.mode === 'lawn' || (a.mode === 'sit' && a.seat !== null && !this.lit.has(a.seat)))) this.soon(a, this.dusk > 1 ? 12 : 90);   // nobody stays on the grass or on a bench without a lamp
    if (a.mode === 'sit') {
      if (a.rising) { if (a.b === c.standup && a.bt > 0.985) { const d = c.standup.travel[1] * a.scale; a.x += Math.sin(a.yaw) * d; a.z += Math.cos(a.yaw) * d; a.zb -= c.standup.travel[1]; a.rising = false; this.freeSeat(a); a.ahead = 0; a.floor = this.world.floorHeight(a.x, a.z, a.y + 0.8); this.onFeet(a, c); } return; }
      a.goal -= dt; if (a.goal < 0 || bad) { a.goal = 1e6; a.rising = true; this.overlay(a, null); this.play(a, c.standup, 0.45, 0); if (a.b !== c.standup) { a.rising = false; a.goal = 0.2; } } return;
    }
    if (a.mode === 'lawn') {
      if (a.rising) { if (a.b === c.rise && a.bt > 0.97) { a.rising = false; this.onFeet(a, c); } return; } a.goal -= dt; if (a.goal < 0 && !bad && a.dist < 45 && a.unseen < 0.4 && a.act < 900 && !this.dusk && !this.kept(a.x, a.z, 0.5)) a.goal = 4 + this.rnd() * 8; if (a.goal < 0 || bad) { a.goal = 1e6; a.rising = true; this.overlay(a, null); this.play(a, c.rise, a.b === c.lawn ? 0.7 : 1.1, 0); if (a.b !== c.rise) { a.rising = false; a.goal = 0.2; } } return;
    }
    this.level(a, dt); if (a.group?.kind === 'stand' && this.turnTo(a, Math.atan2(a.group.x - a.x, a.group.z - a.z), dt, 0.7)) return;
    if (!a.group) { a.goal -= dt; if (a.goal < 0 || (bad && !(a.umbrella && (a.waits || a.minds)))) { this.setOff(a); a.goal = 0; return; } if (a.bt >= 0.999 && a.b.kind === 'once' && a.b !== c.text && a.b !== c.call) this.play(a, c.idle, 0.6); if (a.act > 16) { a.act = this.rnd() * 5; const r = this.rnd(); this.play(a, r < 0.4 ? c.text : r < 0.5 ? c.look : r < 0.62 ? c.fidget : r < 0.75 ? c.wait : r < 0.85 ? c.folded : c.idle, 0.6); } }
  }
  /** Just got up: alone they walk on, with friends they wait for the others. */
  private onFeet(a: Agent, c: Clips): void { a.mode = 'stand'; a.goal = 0.5; if (a.nook?.ground) { a.floor = this.world.floorHeight(a.x, a.z, a.y + 0.5); a.ahead = 0; } a.nook = null; if (a.group) this.play(a, c.idle, 0.5); else this.setOff(a); }
  /** Somebody the player talks to: turn round at once, step up or back to the distance people keep, then stand and gesture. */
  private face(a: Agent, dt: number): void {
    if (a.chair) { this.wheels!.face(a, dt); return; }
    const c = this.clips[a.gender], dx = this.px - a.x, dz = this.pz - a.z, d = Math.hypot(dx, dz), yaw = Math.atan2(dx, dz); if (a.mode === 'sit' || a.mode === 'lawn') return;
    const still = Math.hypot(this.pvx, this.pvz) < 0.4, off = Math.abs(wrap(yaw - a.yaw)), move = still && off < 0.5 && (d < 0.85 || d > 2 || (a.step !== 0 && (d < 1.1 || d > 1.45))) ? (d < 1.25 ? -0.5 : Math.min(1.1, (d - 1.25) * 1.5 + 0.25)) : 0; a.step = a.wish = move;
    if (move !== 0 || a.speed !== 0) {
      a.speed += clamp(move - a.speed, -3.5 * dt, 2.4 * dt); if (move === 0 && Math.abs(a.speed) < 0.05) a.speed = 0; a.yaw = wrap(a.yaw + clamp(wrap(yaw - a.yaw) * 5, -3.8, 3.8) * dt); a.x += Math.sin(a.yaw) * a.speed * dt; a.z += Math.cos(a.yaw) * a.speed * dt; a.ahead = 0; a.floor = this.world.floorHeight(a.x, a.z, a.y + 0.6); a.y = damp(a.y, a.floor, 10, dt);
      if (Math.abs(a.speed) > 0.15) { if (a.b.kind !== 'move') this.play(a, c.stroll, 0.25, this.rnd() < 0.5 ? 0.26 : 0.76); } else if (move === 0 && a.b.kind === 'move' && a.shuffle <= 0) this.play(a, c.idle, 0.3); return;
    }
    if (!this.turnTo(a, yaw, dt, 0.22, 1.5)) { if (a.talking > 0.6 && a.b !== c.talk && a.b !== c.talk2) this.play(a, this.rnd() < 0.5 ? c.talk : c.talk2, 0.45, this.rnd() * 0.5); else if (a.talking <= 0 && (a.b === c.talk || a.b === c.talk2 || a.b.kind === 'move')) this.play(a, a.b.kind === 'move' ? c.idle : c.listen, 0.6); }
  }
  /** Small steps on the spot until the body looks along `yaw`. True while turning. */
  turnTo(a: Agent, yaw: number, dt: number, slack = 0.6, quick = 1): boolean {
    const c = this.clips[a.gender], r = wrap(yaw - a.yaw);
    if (a.shuffle > 0 ? Math.abs(r) > 0.1 : Math.abs(r) > slack) { const d = clamp(r * 3.4 * quick, -2.6 * quick, 2.6 * quick) * dt; a.yaw = wrap(a.yaw + d); a.shuffle = 1; if (a.b !== c.stroll) this.play(a, c.stroll, 0.25, 0.26); if (a.b === c.stroll) a.bt = (a.bt + Math.abs(d) * 0.32) % 1; return true; }
    if (a.shuffle > 0) { a.shuffle = 0; this.play(a, c.idle, 0.3); } return false;
  }

  // ---- one frame ------------------------------------------------------------------------------------------------------------------------------
  /** People far away move only every few hundredths of a second, by as much as they are behind. */
  step(dt: number, player: PlayerState, env: EnvironmentState): void {
    this.frame++; this.px = player.position.x; this.py = player.position.y; this.pz = player.position.z; this.pvx = player.velocity.x; this.pvz = player.velocity.z; this.riding = player.mode === 'ride'; this.hustle = Math.hypot(this.pvx, this.pvz) > 4.3; this.time += dt; const leap = env.rain - this.rain; this.rain = env.rain; this.wet = env.rain > 0.12; this.storm = env.weather === 'storm' && env.rain > 0.3; this.dusk = env.night > 0.6 ? 2 : env.night > 0.12 ? 1 : 0; this.haste = 1 + 0.16 * Math.min(1, env.rain * 2) + (this.storm ? 0.1 : 0); const L = this.present(); this.head.fill(-1); if (Math.abs(leap) > 0.1) for (const a of L) { a.soaked = this.wet ? LONG : 0; if (!this.wet && a.over === this.clips[a.gender].umbrella) { a.overOn = false; a.ow = 0; } }   // another weather all of a sudden: as if it had been so for long
    for (const a of L) { a.dist = Math.hypot(a.x - this.px, a.z - this.pz); if (a.carried) continue; const i = a.row, h = (Math.floor(a.x / 4) & 63) * 64 + (Math.floor(a.z / 4) & 63); this.link[i] = this.head[h]; this.head[h] = i; }
    for (const a of L) {
      if (!a.alive) continue; a.lag += dt; if (!a.part && !a.held && !a.chair && !a.climb && a.lag < (a.unseen > 0 ? Math.min(0.1, a.dist * 0.006) : Math.min(0.07, a.far * this.patience))) continue; const h = a.lag, { x, y, z } = a; a.lag = 0; a.moved = true;
      if (a.gone) { a.shade -= h / 0.7; if (a.shade <= 0) { this.hooks.vanish(a); continue; } } else if (a.shade < 1) a.shade = Math.min(1, a.shade + h / 0.9);
      try { this.live(a, h, env); } catch (e) { this.trouble(a, e); }   // one of them in trouble must not stop everybody
      if (h > 1e-4) { a.vx = (a.x - x) / h; a.vy = (a.y - y) / h; a.vz = (a.z - z) / h; if (a.vx * a.vx + a.vz * a.vz > 64) a.vx = a.vy = a.vz = 0; }
    }
  }
  private told = 0;
  /** Something went wrong with one person: say who, once in a while, and let them start afresh. People with a part keep it. */
  private trouble(a: Agent, e: unknown): void {
    if (this.told++ < 5) console.error(`person ${a.row} (${a.mode}, ${a.part ? `part ${a.part.id}` : a.tour ? 'tour' : a.group ? `group of ${a.group.members.length}` : 'alone'}, ${a.b.name})`, e); if (!a.alive || a.part) return; if (a.held) { a.held = false; } this.leave(a); a.seat && this.freeSeat(a); a.tour = null; this.hooks.vanish(a);
  }
  private live(a: Agent, dt: number, env: EnvironmentState): void {
    // It begins to rain: one after the other they put up their umbrellas, get up from the lawn, or run. When it stops, it takes them a moment too.
    const late = 0.3 + 4.7 * frac(a.mood * 7.3); this.long = a.soaked >= LONG; a.soaked = clamp(a.soaked + (this.wet ? 0.5 + this.rain : -0.8) * dt, 0, late + 0.5 + 3 * frac(a.mood * 17.1)); a.minds = a.soaked > late;
    const c = this.clips[a.gender], g = a.group; if (g) { if (g.members.length < 2) a.group = null; else if (g.members[0] === a) this.chat(g, dt, env); }
    if (a.dash && (a.mode !== 'walk' || a.held || a.part || a.tour)) a.dash = false; if (!a.dash && a.duck > 0 && (a.mode !== 'walk' || a.held || a.part || a.tour)) a.duck = a.duck < 0.01 ? 0 : damp(a.duck, 0, 4, dt);
    if (a.reactIn > 0 && (a.reactIn -= dt) <= 0) this.respond(a); if (a.part) { a.act += dt; a.part.think(dt, env); } else if (a.tour) { a.act += dt; a.tour.move(a, dt, env); }
    else if (a.mode === 'walk') {
      a.act += dt; if (a.held) this.face(a, dt); else if (this.graph) { if (a.speed < 0) a.speed = 0; this.walk(a, dt); }
      if (a.over && a.overOn && (a.dash ? !a.once : (a.over === c.text || a.over === c.call) && (a.act > 45 || a.held))) { a.overOn = false; a.act = 0; } else if (!a.overOn && !a.group && !a.runner && !a.held && !a.hurry && !a.chair && a.act > 30) { a.act = 0; if (this.rnd() < 0.26) this.usePhone(a, this.rnd() < 0.7); }
    } else this.rest(a, dt, env);
    if (a.mode === 'walk' || a.mode === 'stand') { if (a.minds && a.umbrella && !a.runner) { if (a.over !== c.umbrella) this.overlay(a, a.over && a.ow > 0 ? null : c.umbrella, Mask.LeftArm); else a.overOn = true; if (this.long && a.over === c.umbrella) a.ow = 1; } else if (a.over === c.umbrella) a.overOn = false; } const covers = a.dash && a.mode === 'walk' && this.rain > 0.3 && !a.over && frac(a.mood * 31.7) < 0.45; a.guard = this.long ? +covers : clamp(a.guard + (covers ? 1.5 : -2) * dt, 0, 1);
    if (a.dist < 85) { if (!a.timed && (!a.part || a.speed > 0.05 || a.mode === 'walk')) this.avoid(a, dt); if (a.dist < 60 && ((a.looked += dt) > Math.min(0.2, (a.far - 6) * 0.006) || a.held)) { this.gaze(a, a.looked, env); a.looked = 0; } } else { a.slow = 1; a.dodge = 0; }
    this.advance(a, dt);
  }
  private advance(a: Agent, dt: number): void {
    const go = (c: Clip, t: number, who: boolean): number => {
      if (c.kind === 'move') { t += (a.speed * dt) / (c.speed * c.duration * a.scale); return t - Math.floor(t); } if (c.kind === 'loop') { t += dt / c.duration; return t - Math.floor(t); } if (!who) return t;
      const hold = c.name !== 'standup' && c.name !== 'nod' && c.name !== 'laugh' && c.name !== 'wave'; t += ((a.back ? -1 : 1) * dt) / c.duration; if (t > 0.9999) { t = 0.9999; if (hold) a.back = true; } else if (t < 0) { t = 0; a.back = false; } return t;
    };
    const C = a.climb; if (C) C.advance(dt); if (!a.timed || a.queue) a.bt = C && a.b.kind === 'move' ? C.gait.phase : go(a.b, a.bt, true); const l = a.group?.members[0]; if (!C && l && l !== a && a.b.kind === 'move' && l.b.kind === 'move' && a.speed > 0.6 && a.mix === 1) { const d = l.bt - a.bt, e = d - Math.round(d * 2) / 2; a.bt += clamp(e * 0.8, -0.05, 0.05) * dt; a.bt -= Math.floor(a.bt); }   // friends fall into step
    if (a.mix < 1 || a.cap < 1) { a.at = go(a.a, a.at, false); a.mix = Math.min(1, a.mix + a.fade * dt); } else if (a.shuffle > 0 && Math.abs(a.speed) < 0.22 && a.b.name === 'stroll') { a.a = this.clips[a.gender].idle; a.at = this.rnd(); a.za = a.zb; } /* they come from walking: now something may lie under the steps */ a.cap = clamp(small(a) ? 0.5 : 1, a.cap - 2 * dt, a.cap + 2 * dt); if (a.queue && a.mix === 1 && a.cap === 1) { const q = a.queue; a.queue = null; this.play(a, q, 0.4); }
    const haste = a.over === this.clips[a.gender].umbrella ? 1.1 : 2.6; a.ow = clamp(a.ow + (a.overOn ? dt * haste : -dt * haste), 0, 1); if (a.over && a.ow > 0) { a.ot += ((a.overBack ? -1 : 1) * dt) / a.over.duration; if (a.ot > (a.once ? 0.9 : 0.98)) { if (a.once) a.overOn = false; else a.overBack = true; } else if (a.ot < 0.02) a.overBack = false; a.ot = clamp(a.ot, 0, 0.999); } else if (!a.overOn) { a.over = null; a.once = false; }
  }
  write(a: Agent, d: Float32Array): void {
    const o = a.row * STATE, f = (c: Clip, t: number) => c.start + Math.min(t, 0.9999) * (c.frames - 1), one = a.mix >= 1 && a.cap >= 1;
    d[o + S.FA] = f(one ? a.b : a.a, one ? a.bt : a.at); d[o + S.FB] = f(a.b, a.bt); d[o + S.MIX] = one ? 0 : soft(a.mix) * a.cap; d[o + S.ROOT_A] = one ? a.zb : a.za; d[o + S.ROOT_B] = a.zb;
    d[o + S.OVER] = a.over ? f(a.over, a.ot) : 0; d[o + S.OVERW] = a.over ? soft(a.ow) * (a.mask === Mask.Arms ? 0.8 : 1) : 0; d[o + S.MASK] = a.mask; d[o + S.FEMALE] = a.gender === 'f' ? 1 : 0; d[o + S.LOOK_YAW] = a.look; d[o + S.LOOK_PITCH] = a.lookP; d[o + S.EYE_YAW] = a.eye; d[o + S.EYE_PITCH] = a.eyeP; d[o + S.BLINK] = a.blink > 0 ? Math.sin(Math.PI * a.blink) : 0; d[o + S.JAW] = a.far < SPEAKS ? a.face.jaw : 0; d[o + S.LEAN] = (a.runner ? 0.05 : 0) + 0.09 * a.duck * Math.min(1, a.speed / 2) + (a.climb ? a.climb.bend : 0); d[o + S.TWIST] = a.twist; d[o + S.ROLL] = 0; const slope = a.chair || a.carried ? 1 : a.mode !== 'lawn' ? a.slant : a.rising ? 1 - soft(Math.min(1, a.bt * 1.4)) : soft(a.mix); const cy = Math.cos(a.yaw), sy = Math.sin(a.yaw); d[o + S.TILT_X] = (a.tiltX * cy - a.tiltZ * sy) * slope; d[o + S.TILT_Z] = (a.tiltX * sy + a.tiltZ * cy) * slope;
    const up = a.far > 18 || a.climb ? 0 : a.mode === 'sit' ? (a.seat || a.carried ? a.sole : 0) : a.mode === 'stand' && a.speed === 0 ? clamp(a.floor - a.y, -0.08, 0.15) : 0; d[o + S.SOLE] = Math.abs(up) < 0.004 ? 0 : up / a.scale;
  }
}
