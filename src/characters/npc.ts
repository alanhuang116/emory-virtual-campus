import * as THREE from 'three';
import type { EnvironmentState, PlayerState, WorldQuery } from '../core/types.ts';
import type { AnimSet, Clip, Gender } from './data.ts';
import { Mask, S, STATE_FLOATS } from './posePass.ts';
import type { Part } from './stage.ts';
import type { WalkGraph } from './walkGraph.ts';

/** People who walk, meet, sit and talk. This file knows nothing about drawing: it moves them and writes one row of numbers each. */

export interface Seat { x: number; y: number; z: number; heading: number; kind?: string }
export type Prop = '' | 'phone_text' | 'phone_call' | 'umbrella';
/** What a group with its own plan (a campus tour) does with one of its people each time they are due. */
export interface Leader { move(a: Agent, dt: number, env: EnvironmentState): void; watching(a: Agent): { x: number; y: number; z: number } | null }
export type Mode = 'walk' | 'stand' | 'sit' | 'lawn';
const UP = new THREE.Vector3(0, 1, 0), TAU = Math.PI * 2, clamp = (x: number, a: number, b: number) => (x < a ? a : x > b ? b : x), wrap = (a: number) => a - TAU * Math.round(a / TAU), damp = (a: number, b: number, k: number, dt: number) => a + (b - a) * (1 - Math.exp(-k * dt)), soft = (t: number) => t * t * (3 - 2 * t);
/** Metres from the seat's top down to the soles of somebody sitting in the recorded movements. */
export const SEAT = 0.46;
/** Where the friends of the first one walk: metres to the right and behind, on wide ways, usual ones and narrow ones. */
const WIDE = [[0, 0], [-0.86, 0.06], [0.84, 0.18], [-0.44, 1.2], [0.42, 1.32]], PAIRS = [[0, 0], [-0.84, 0.06], [0.04, 1.2], [-0.8, 1.28], [-0.36, 2.4]], FILE = [[0, 0], [-0.22, 1.05], [0.18, 2.05], [-0.16, 3.05], [0.16, 4]];
/** Three abreast only where they stay on their own side of the way, two abreast where there is room for two; one behind the other on a narrow way and while somebody comes towards them. */
const formation = (g: Group, width: number): number[][] => (width < 1.9 || (g.file > 0 && width < 2.9) ? FILE : width < 4.3 || g.members.length < 3 ? PAIRS : WIDE);

export class Agent {
  alive = false; who = 0; row = 0; gender: Gender = 'm'; runner = false; x = 0; y = 0; z = 0; yaw = 0; speed = 0; scale = 1; mode: Mode = 'walk'; unseen = 0; dist = 0;
  // on the way
  edge = 0; dir = 1; next = 0; s = 0; lane = 0.8; pace = 1.35; dodge = 0; slow = 1; goal = 0; ahead = 0; floor = 0; gait!: Clip; pause = 0;
  group: Group | null = null; seat: Seat | null = null; rising = false; /** Place beside the first of the group, as it changes with the width of the way. */ right = 0; behind = 0;
  // two clips fading into each other, one laid over
  a!: Clip; at = 0; za = 0; b!: Clip; bt = 0; zb = 0; mix = 1; fade = 3; back = false; queue: Clip | null = null; over: Clip | null = null; ot = 0; ow = 0; overOn = false; mask: Mask = Mask.None; overBack = false; /** The overlay is a gesture: play it once and let go. */ once = false;
  /** 0 … 1: how solid they are; people who come and go far away fade. */ shade = 1; /** On the way out of this world. */ gone = false; /** Seconds since they last moved, and whether they have moved since they were last written down. */ lag = 0; moved = true; tour: Leader | null = null; /** Waits for the shuttle. */ waits = false; /** Late for class. */ late = false;
  // head
  look = 0; lookP = 0; /** Shoulders turned towards somebody while the hips stay on the seat. */ twist = 0; wantLook = 0; wantLookP = 0; eye = 0; eyeP = 0; eyeT = 0; blinkT = 1; blink = 0; glance = 0; glanceWait = 0; mood = 0; talking = 0; shuffle = 0;
  /** Held by a conversation with the player. */
  hurry = false; held = false; /** Somebody with a role in the game: the stage decides what they do. */ part: Part | null = null; /** Reaction to something the player did: which, and seconds until it shows. */ react = ''; reactIn = 0; aside = 0; asideTo = 1; /** Stepping closer or back in a conversation. */ step = 0;
  greet = false; umbrella = false; act = 5; bag = ''; layer = 0; lod = 3; dressed = false; /** Sits in a vehicle: in nobody's way. */ carried = false; /** Distance to the camera, corrected for zoom. */ far = 1e9;
}
export class Group { /** Seconds for which they walk one behind the other because somebody has to pass. */ file = 0; members: Agent[] = []; x = 0; z = 0; speaker = 0; t = 0; life = 1e9; kind: Mode = 'walk' }
/** One of them is talking to the visitor: the others stay. */
const anyHeld = (g: Group | null): boolean => { if (g) for (const m of g.members) if (m.held || m.part) return true; return false; };

export interface SimHooks { visible(x: number, y: number, z: number, r: number): boolean; /** Give them a body: somebody who is not already near x, z. False when there is nobody left who could be met here. */ dress(a: Agent, x: number, z: number, as?: 'visitor' | 'guide'): boolean; /** They have faded away. */ vanish(a: Agent): void }
const CLIPS = ['walk', 'walk2', 'walk3', 'brisk', 'stroll', 'jog', 'run', 'sprint', 'idle', 'wait', 'look', 'fidget', 'stretch', 'talk', 'talk2', 'listen', 'listen2', 'nod', 'laugh', 'text', 'call', 'umbrella', 'wave', 'sit', 'sit2', 'sitdown', 'standup', 'lawn', 'folded', 'prone', 'rise'] as const;
export type Clips = Record<(typeof CLIPS)[number], Clip>;

export class Sim {
  readonly agents: Agent[]; graph: WalkGraph | null = null; world!: WorldQuery; seats: Seat[] = []; readonly taken = new Map<Seat, Agent>(); alive = 0; readonly clips: Record<Gender, Clips>; /** Who has just been put into the world. */ readonly newest: Agent[] = []; private head = new Int32Array(4096).fill(-1); private link: Int32Array; private seed = 20260; private probe = new THREE.Vector3();
  px = 0; py = 0; pz = 0; pvx = 0; pvz = 0; /** The player rides a bicycle, or passes fast enough to turn heads. */ riding = false; hustle = false; private frame = 0; private time = 0; private outX = 0; private outZ = 0; private side = 0; private slowTo = 1; private sx = 0; private sz = 0; /** How much faster than usual people walk in this weather. */ private haste = 1; private storm = false; private wet = false;

  constructor(anim: AnimSet, max: number, private hooks: SimHooks) {
    this.agents = Array.from({ length: max }, () => new Agent()); this.link = new Int32Array(max); const get = (g: Gender) => Object.fromEntries(CLIPS.map((n) => [n, anim.clip(g, n)])) as Clips; this.clips = { m: get('m'), f: get('f') }; for (const a of this.agents) { a.a = a.b = this.clips.m.idle; a.gait = this.clips.m.walk; }
  }
  rnd = (): number => { let t = (this.seed = (this.seed + 0x6d2b79f5) | 0); t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  /** Is this inside a building, or right at its wall? */ indoors: (x: number, z: number) => boolean = () => false;
  private pick<T>(l: readonly T[]): T { return l[Math.floor(this.rnd() * l.length)]; }
  addSeats(l: readonly Seat[]): void { for (const s of l) this.seats.push(s); }

  // ---- appearing and leaving ------------------------------------------------------------------------------------------------------------
  blank(a: Agent): void {
    a.alive = true; a.speed = 0; a.group = null; a.seat = null; a.rising = false; a.mix = 1; a.queue = null; a.over = null; a.ow = 0; a.overOn = false; a.back = false; a.held = false; a.za = a.zb = 0; a.look = a.lookP = a.twist = a.wantLook = a.wantLookP = 0; a.dodge = 0; a.unseen = 0; a.goal = 0; a.pause = 0; a.shuffle = 0; a.talking = 0; a.slow = 1; a.part = null; a.react = ''; a.aside = 0; a.step = 0; a.shade = 1; a.gone = false; a.lag = this.rnd() * 0.04; a.moved = true; a.tour = null; a.waits = false; a.late = false; a.hurry = a.carried = false; a.right = a.behind = 0;
    a.glanceWait = this.rnd() * 3; a.glance = 0; a.blinkT = this.rnd() * 4; a.mood = this.rnd(); a.act = 4 + this.rnd() * 10; a.lane = 0.55 + this.rnd() * 0.45; a.bag = ''; a.umbrella = this.rnd() < 0.5; this.alive++; this.newest.push(a);
  }
  remove(a: Agent): void {
    if (!a.alive) return; a.alive = false; this.alive--; if (a.seat) { this.taken.delete(a.seat); a.seat = null; } const g = a.group; a.group = null; if (g) { g.members.splice(g.members.indexOf(a), 1); if (g.members.length === 1) { g.members[0].group = null; g.members.length = 0; } }
  }
  free(): Agent | null { for (const a of this.agents) if (!a.alive) return a; return null; }
  private startWalk(a: Agent, e: number, dir: number, s: number): void {
    const g = this.graph!; a.mode = 'walk'; a.edge = e; a.dir = dir; a.s = s; a.next = this.onward(e, dir); const c = this.clips[a.gender]; a.gait = a.runner ? c.jog : a.pace > 1.48 ? c.brisk : a.pace < 1.05 ? c.stroll : a.mood < 0.4 ? c.walk : a.mood < 0.7 ? c.walk2 : c.walk3;
  }
  put(a: Agent, x: number, z: number, y?: number): void { a.x = x; a.z = z; a.y = a.floor = y ?? this.world.floorHeight(x, z, this.world.groundHeight(x, z) + 2.2); a.ahead = 0; }
  snap(a: Agent, c: Clip, t = this.rnd()): void { a.a = a.b = c; a.at = a.bt = t; a.mix = 1; a.back = this.rnd() < 0.5; }

  /** One or more people on a path, `s` metres from its start in the direction they walk. Returns how many were placed. */
  spawnWalkers(e: number, n: number, dir: number, s: number, late = false): number {
    const g = this.graph!, st = g.start(e, dir), fx = g.ux[e] * dir, fz = g.uz[e] * dir, w = g.width[e], P = w < 1.9 ? FILE : w < 4.3 || n < 3 ? PAIRS : WIDE, pace = 1.22 + this.rnd() * 0.36; let grp: Group | null = null, done = 0, o0 = 0;
    for (let i = 0; i < n; i++) {
      const a = this.free(); if (!a) break; this.blank(a); if (n > 1) a.lane = 0.3 + a.lane * 0.4; if (i === 0) o0 = this.offset(w / 2, a.lane, n > 1 && w >= 1.9, n > 1, 0); const o = o0 + P[i][0], b = s - P[i][1], x = g.nx[st] + fx * b - fz * o, z = g.nz[st] + fz * b + fx * o; if (!this.hooks.dress(a, x, z)) { this.remove(a); break; }
      if (n > 1) { grp ??= new Group(); grp.members.push(a); a.group = grp; grp.t = 2 + this.rnd() * 4; a.right = P[i][0]; a.behind = P[i][1]; a.runner = false; } a.pace = (a.runner ? 2.45 + this.rnd() * 0.6 : n > 1 ? pace * 0.92 : pace) * (0.4 + 0.6 * a.scale); if (late && n === 1 && !a.runner && this.rnd() < 0.07) { a.late = true; a.pace = 2.3 + this.rnd() * 0.5; }
      this.startWalk(a, e, dir, s); this.put(a, x, z); a.yaw = Math.atan2(fx, fz); a.speed = a.pace; if (a.late) a.hurry = true; this.snap(a, a.late ? this.clips[a.gender].jog : a.gait); if (this.rnd() < 0.2 && n === 1 && !a.runner && !a.late) this.usePhone(a, this.rnd() < 0.7); done++;
    }
    this.lone(grp); return done;
  }
  /** Friends in a small circle, or somebody alone, next to a path `s` metres from its first node. */
  spawnStanding(e: number, n: number, s: number): number {
    const g = this.graph!, w = this.world, side = this.rnd() < 0.5 ? -1 : 1, off = side * (g.width[e] / 2 + (g.width[e] > 4 ? -this.rnd() * 1.8 : 0.7 + this.rnd() * 1.2)), cx = g.nx[g.a[e]] + g.ux[e] * s - g.uz[e] * off, cz = g.nz[g.a[e]] + g.uz[e] * s + g.ux[e] * off, r = n === 1 ? 0 : 0.3 + n * 0.095, turn = this.rnd() * TAU;
    const t = w.surfaceAt(cx, cz); if (g.steps[e] || t === 'mulch' || t === 'water' || t === 'asphalt' || t === 'track' || this.kept(cx, cz, r) || !this.clear(cx, cz, r + 0.45)) return 0; let grp: Group | null = null, done = 0;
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
    const yaw = Math.PI - (heading * Math.PI) / 180, fx = Math.sin(yaw), fz = Math.cos(yaw); let done = 0;
    for (let i = 0; i < n; i++) {
      const o = (this.rnd() - 0.5) * 5.5, b = 0.5 + this.rnd() * 1.3, px = x - fz * o - fx * b, pz = z + fx * o - fz * b; if (!this.clear(px, pz, 0.45) || this.crowded(px, pz, 0.75)) continue; const a = this.free(); if (!a) break; this.blank(a); if (!this.hooks.dress(a, px, pz)) { this.remove(a); break; }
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
      const a = this.free(); if (!a) break; this.blank(a); if (!this.hooks.dress(a, s.x, s.z)) { this.remove(a); break; } a.runner = false; a.mode = 'sit'; a.seat = s; this.taken.set(s, a); a.scale = Math.min(a.scale, 1.02); a.pace = 1.3; a.yaw = Math.PI - (s.heading * Math.PI) / 180; this.put(a, s.x, s.z, s.y - SEAT * a.scale); const c = this.clips[a.gender]; this.snap(a, this.rnd() < 0.5 ? c.sit : c.sit2);
      if (L.length > 1) { grp = this.join(grp, a, 'sit', x, z, 90 + this.rnd() * 300); a.goal = 1e6; if (this.rnd() < 0.15) this.usePhone(a, true); } else { a.goal = 90 + this.rnd() * 300; if (this.rnd() < 0.6) this.usePhone(a, true); } done++;
    }
    if (grp && done === 1) grp.members[0].goal = 90 + this.rnd() * 200; this.lone(grp); return done;
  }
  /** On the grass around x, z: somebody alone sitting or lying on their front, or friends in a circle. */
  spawnLawn(x: number, z: number, n: number): number {
    const w = this.world, r = n === 1 ? 0 : 0.5 + n * 0.15, turn = this.rnd() * TAU; if (this.kept(x, z, r + 1.2) || this.indoors(x, z)) return 0; for (let i = 0; i < 5; i++) { const qx = x + Math.cos(i * 1.26) * (r + 0.9), qz = z + Math.sin(i * 1.26) * (r + 0.9), t = w.surfaceAt(qx, qz); if ((t !== 'grass' && t !== 'turf') || this.indoors(qx, qz)) return 0; } w.groundNormal(x, z, this.probe); if (this.probe.y < 0.985 || !this.clear(x, z, r + 0.6) || this.crowded(x, z, r + 2.4)) return 0; if (w.raycast(this.probe.set(x, w.groundHeight(x, z) + 1, z), UP, 25)) return 0;
    let grp: Group | null = null, done = 0; const way = this.toWay(x, z);
    for (let i = 0; i < n; i++) {
      const a = this.free(); if (!a) break; this.blank(a); if (!this.hooks.dress(a, x, z)) { this.remove(a); break; } a.runner = false; a.mode = 'lawn'; const c = this.clips[a.gender], an = turn + ((i + (this.rnd() - 0.5) * 0.2) / n) * TAU, side = Math.abs(Math.sin(an - way)) > 0.64, lie = this.rnd() < (n === 1 ? 0.45 : side ? 0.26 : 0), d = n === 1 ? 0 : r + (lie ? 0.75 : 0), px = x + Math.sin(an) * d, pz = z + Math.cos(an) * d; this.put(a, px, pz, w.groundHeight(px, pz));   // somebody who lies there is seen from the side by those who pass: end on, a body is only a lump
      a.yaw = n > 1 ? Math.atan2(x - px, z - pz) + (this.rnd() - 0.5) * 0.4 : lie ? way + (this.rnd() < 0.5 ? -1 : 1) * (0.7 + this.rnd() * 1.74) : this.rnd() * TAU;
      if (n > 1) { grp = this.join(grp, a, 'lawn', x, z, 200 + this.rnd() * 500); a.goal = 1e6; } else a.goal = 200 + this.rnd() * 500; this.snap(a, lie ? c.prone : c.lawn); if (!lie && this.rnd() < (n === 1 ? 0.6 : 0.12)) this.usePhone(a, true); done++;
    }
    if (grp && done === 1) grp.members[0].goal = 200; this.lone(grp); return done;
  }
  /** Direction from here to the nearest way. */
  private toWay(x: number, z: number): number { const g = this.graph, e = g ? g.nearest(x, z, 60) : -1; if (!g || e < 0) return this.rnd() * TAU; const s = clamp((x - g.nx[g.a[e]]) * g.ux[e] + (z - g.nz[g.a[e]]) * g.uz[e], 0, g.len[e]); return Math.atan2(g.nx[g.a[e]] + g.ux[e] * s - x, g.nz[g.a[e]] + g.uz[e] * s - z); }
  private plots: { x: number; z: number; r: number }[] = [];
  /** A round place where somebody plays: nobody settles down there, and those who stand or sit there leave. r = 0 gives it back. */
  keepFree(x: number, z: number, r: number): void { const l = this.plots, i = l.findIndex((p) => Math.hypot(p.x - x, p.z - z) < 1); if (i >= 0) l.splice(i, 1); if (r <= 0) return; l.push({ x, z, r }); for (const a of this.agents) if (a.alive && !a.held && (a.mode === 'stand' || a.mode === 'lawn') && this.kept(a.x, a.z, 0.5)) this.soon(a, 3); }
  kept(x: number, z: number, more: number): boolean { for (const p of this.plots) if ((p.x - x) ** 2 + (p.z - z) ** 2 < (p.r + more) ** 2) return true; return false; }
  /** They will be off within so many seconds, the whole group together. */
  private soon(a: Agent, seconds: number): void { if (a.part || a.tour || a.rising) return; const g = a.group; if (g && g.members.length > 1) { if (g.life > seconds) g.life = this.rnd() * seconds; } else if (a.goal > seconds) a.goal = this.rnd() * seconds; }
  /** Benches with a lamp beside them. */ readonly lit = new Set<Seat>(); /** 1: it gets dark, 2: it is dark. */ private dusk = 0;
  private clear(x: number, z: number, r: number): boolean { this.probe.set(x, this.world.groundHeight(x, z), z); return !this.world.resolveCapsule(this.probe, r, 1.7); }
  freeSeat(a: Agent): void { if (a.seat) this.taken.delete(a.seat); a.seat = null; }
  takeSeat(a: Agent, s: Seat): void { this.freeSeat(a); a.seat = s; this.taken.set(s, a); }
  /** Somebody leaves the group they were in; the others carry on. */
  leave(a: Agent): void { const g = a.group; a.group = null; if (!g) return; g.members.splice(g.members.indexOf(a), 1); if (g.members.length === 1) { g.members[0].group = null; g.members.length = 0; } }
  seatTaken(s: Seat): boolean { if (this.taken.has(s)) return true; for (const q of this.taken.keys()) if (Math.abs(q.x - s.x) < 0.3 && Math.abs(q.z - s.z) < 0.3) return true; return Math.hypot(this.px - s.x, this.pz - s.z) < 0.55; }

  /** Another body has taken this one's place: carry on with its own version of the same movements. */
  regender(a: Agent): void { const c = this.clips[a.gender] as Record<string, Clip>, was = this.clips[a.gender === 'm' ? 'f' : 'm'] as Record<string, Clip>, swap = (x: Clip): Clip => { for (const k in was) if (was[k] === x) return c[k]; return x; }; a.a = swap(a.a); a.b = swap(a.b); a.gait = swap(a.gait); if (a.queue) a.queue = swap(a.queue); if (a.over) a.over = swap(a.over); }

  // ---- what a body does --------------------------------------------------------------------------------------------------------------------
  /** Fade to another clip. `z`: offset of the pelvis while it plays (sitting down and getting up start from the seat). */
  play(a: Agent, c: Clip, seconds = 0.4, t = -1, z = 0): void {
    if (a.b === c && a.queue === null) return; if (a.mix < 1) { a.queue = c; return; }
    a.a = a.b; a.at = a.bt; a.za = a.zb; a.b = c; a.bt = t >= 0 ? t : c.kind === 'once' ? 0 : this.rnd(); a.zb = z; a.mix = 0; a.fade = 1 / seconds; a.back = false;
  }
  overlay(a: Agent, c: Clip | null, mask: Mask = Mask.None): void { if (!c) { a.overOn = false; return; } if (a.over !== c) { if (a.ow > 0.05) { a.overOn = false; return; } a.over = c; a.ot = a.once ? 0 : this.rnd() * 0.6; a.overBack = false; } else if (a.once) a.ot = 0; a.mask = mask; a.overOn = true; }
  usePhone(a: Agent, text: boolean): void { const c = this.clips[a.gender]; this.overlay(a, text ? c.text : c.call, Mask.RightArm); a.act = 8 + this.rnd() * 25; }
  prop(a: Agent): Prop { const c = this.clips[a.gender], o = a.ow > 0.45 ? a.over : a.mix > 0.5 ? a.b : a.a; return o === c.text ? 'phone_text' : o === c.call ? 'phone_call' : o === c.umbrella ? 'umbrella' : ''; }

  /** Point on the way ahead: `t` metres along the current edge, running over into the next, `o` metres right of the middle. */
  private point(a: Agent, t: number, lane: number): void {
    const g = this.graph!; let e = a.edge, d = a.dir; if (t > g.len[e] && a.next) { t -= g.len[e]; d = Math.sign(a.next); e = Math.abs(a.next) - 1; t = Math.min(t, g.len[e]); }
    const n = g.start(e, d), fx = g.ux[e] * d, fz = g.uz[e] * d, half = g.width[e] / 2, o = g.road[e] ? half - 0.4 : this.offset(half, lane, a.group !== null && formation(a.group, half * 2) !== FILE, a.group !== null, a.dodge); this.outX = g.nx[n] + fx * t - fz * o; this.outZ = g.nz[n] + fz * t + fx * o;
  }

  /** Metres right of the middle of a way. With somebody at their left they keep far enough over to leave the other half free. */
  private offset(half: number, lane: number, abreast: boolean, friends: boolean, dodge: number): number { const room = Math.max(0, half - 0.48 - (friends ? 0.2 : 0)); return clamp(Math.max(room * lane, abreast ? Math.min(1.24, half - 0.32) : 0) + dodge, -half + 0.3, half + 0.55); }
  /** The way on after an edge; not into a door right in front of the visitor, who would see them dissolve. */
  private onward(e: number, dir: number): number { const g = this.graph!; let n = g.next(e, dir, this.rnd); for (let i = 0; i < 4; i++) { const q = g.end(Math.abs(n) - 1, Math.sign(n)); if (!g.ends[q] || Math.hypot(g.nx[q] - this.px, g.nz[q] - this.pz) > 24) break; n = g.next(e, dir, this.rnd); } return n; }
  /** Out of the world, together with the friends. */
  fade(a: Agent): void { if (!a.group) { a.gone = true; return; } for (const m of a.group.members) if (!m.held && !m.part) m.gone = true; }

  private walk(a: Agent, dt: number): void {
    const g = this.graph!, grp = a.group, lead = grp && grp.members[0] !== a && grp.members[0].mode === 'walk' ? grp.members[0] : null, run = this.storm && !a.umbrella && !a.runner; a.hurry = a.late || run; let want = run ? 2.5 + a.mood * 0.5 : a.pace * (this.wet && !a.umbrella && !grp ? this.haste * 1.14 : this.haste), tx: number, tz: number;
    if (a.gone) { this.steer(a, a.x + Math.sin(a.yaw) * 2, a.z + Math.cos(a.yaw) * 2, Math.max(0.6, Math.min(want, a.speed)), dt); return; } if (a.held || anyHeld(grp)) want = 0; if (a.pause > 0) { a.pause -= dt; want = 0; }
    if (lead) {
      const q = formation(grp!, g.width[lead.edge])[clamp(grp!.members.indexOf(a), 0, 4)], quick = grp!.file > 0 ? 2.8 : 1.4, fx = Math.sin(lead.yaw), fz = Math.cos(lead.yaw); a.right = damp(a.right, q[0], quick, dt); a.behind = damp(a.behind, q[1], quick, dt); const sx = lead.x - fz * a.right - fx * a.behind, sz = lead.z + fx * a.right - fz * a.behind, along = (sx - a.x) * fx + (sz - a.z) * fz;
      if (want > 0) want = clamp(lead.speed + along * 1.3, 0, want * 1.5); tx = sx + fx * 1.5 - fz * a.dodge; tz = sz + fz * 1.5 + fx * a.dodge; a.edge = lead.edge; a.dir = lead.dir; a.next = lead.next; a.s = lead.s;
    } else {
      for (let i = 0; i < 3; i++) {   // where along the path are we now
        const n = g.start(a.edge, a.dir), fx = g.ux[a.edge] * a.dir, fz = g.uz[a.edge] * a.dir, end = g.ends[g.end(a.edge, a.dir)]; a.s = (a.x - g.nx[n]) * fx + (a.z - g.nz[n]) * fz; if (a.s < g.len[a.edge] - 0.3) break;
        if (end && want > 0 && (a.unseen > 0.3 || a.dist > (end === 2 ? 15 : 55))) { this.fade(a); return; } const nx = a.next; a.edge = Math.abs(nx) - 1; a.dir = Math.sign(nx); a.next = this.onward(a.edge, a.dir);
      }
      this.point(a, Math.max(0, a.s) + 0.9 + a.speed * 0.6, a.lane); tx = this.outX; tz = this.outZ;
    }
    this.steer(a, tx, tz, want, dt);
  }
  /** Turn towards a point, reach the wanted speed, put the feet down there and choose the gait that belongs to the speed. */
  steer(a: Agent, tx: number, tz: number, want: number, dt: number): void {
    const turn = wrap(Math.atan2(tx - a.x, tz - a.z) - a.yaw), quick = a.part !== null && want > 2 ? 2.4 : 1; if (want > 0) { a.yaw = wrap(a.yaw + clamp(turn * 4.2 * quick, -2.8 * quick, 2.8 * quick) * dt); want *= 1 - 0.65 * Math.min(1, Math.abs(turn) / 1.6); } want *= a.slow;
    a.speed += clamp(want - a.speed, -(a.speed > 2.2 ? 6 : 3) * dt, (a.runner ? 2.4 : want > 2.2 ? 4.5 : 1.7) * dt); if (a.speed < 0.02 && want === 0) a.speed = 0;
    const st = a.speed * dt; a.x += Math.sin(a.yaw) * st; a.z += Math.cos(a.yaw) * st; this.ground(a, st); const c = this.clips[a.gender], gait = a.part || a.hurry ? this.gaitFor(a, c) : a.gait;
    if (a.speed > 0.22) { if (a.b !== gait) { const cyc = a.b.kind === 'move'; this.play(a, gait, cyc ? 0.3 : 0.35, cyc ? a.bt : this.rnd() < 0.5 ? 0.2 : 0.7); } } else if (want === 0 && (a.b.kind === 'move' && a.shuffle <= 0)) this.play(a, c.idle, 0.35);
  }
  /** Gait for somebody whose speed changes: each keeps going a little beyond its range so that it does not flicker at the border. */
  private gaitFor(a: Agent, c: Clips): Clip {
    const v = a.speed / a.scale, up = a.b === c.sprint ? 3 : a.b === c.run ? 2 : a.b === c.jog ? 1 : 0, i = v > (up >= 3 ? 4.5 : 5) ? 3 : v > (up >= 2 ? 2.7 : 3.05) ? 2 : v > (up >= 1 ? 1.75 : 2) ? 1 : 0; return i === 3 ? c.sprint : i === 2 ? c.run : i === 1 ? c.jog : a.pace > 1.48 && a.gait === c.brisk ? c.brisk : a.gait.kind === 'move' && a.gait !== c.jog ? a.gait : c.walk;
  }
  /** Height is looked up a step ahead and approached in a straight line, so stairs and ramps are smooth and queries are few. */
  ground(a: Agent, step: number): void {
    if (a.ahead > step) { a.y += ((a.floor - a.y) * step) / a.ahead; a.ahead -= step; return; } if (step <= 0) { a.y = damp(a.y, a.floor, 6, 0.016); return; }
    a.y = a.floor; const d = (a.dist < 40 ? 0.35 : 0.9); a.ahead = d; a.floor = this.world.floorHeight(a.x + Math.sin(a.yaw) * d, a.z + Math.cos(a.yaw) * d, a.y + 0.8);
  }

  /** One more body in the way: adds to the wish to step aside (`side`), to slow down (`slowTo`) and to keep apart (`sx`, `sz`). */
  private meet(a: Agent, dx: number, dz: number, ovx: number, ovz: number, reach: number, friend: boolean, body: number): void {
    const fx = Math.sin(a.yaw), fz = Math.cos(a.yaw), d2 = dx * dx + dz * dz, d = Math.sqrt(d2) || 0.01; if (d < body) { const p = (body - d) / d; this.sx -= dx * p; this.sz -= dz * p; } if (friend || a.speed < 0.05) return;
    const rx = ovx - fx * a.speed, rz = ovz - fz * a.speed, r2 = rx * rx + rz * rz, t = r2 > 0.01 ? -(dx * rx + dz * rz) / r2 : 0, al = dx * fx + dz * fz, la = -dx * fz + dz * fx; if (al < -0.1) return;
    if (t > 0 && t < 2.8) { const qx = dx + rx * t, qz = dz + rz * t, m = Math.hypot(qx, qz); if (m < reach) { const l = -qx * fz + qz * fx; this.side += (l > 0.1 ? -1 : 1) * (reach - m) * (1 - t / 2.8) * 1.9; } }
    if (al > 0 && al < 1.25 && Math.abs(la) < 0.42) { const v = ovx * fx + ovz * fz; this.slowTo = Math.min(this.slowTo, clamp((al - 0.55) / 0.7 + v / Math.max(0.6, a.pace), 0, 1)); }
  }
  private avoid(a: Agent, dt: number): void {
    const cx = Math.floor(a.x / 4), cz = Math.floor(a.z / 4), L = this.agents; this.side = this.sx = this.sz = 0; this.slowTo = 1;
    for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) for (let k = this.head[((cx + i) & 63) * 64 + ((cz + j) & 63)]; k >= 0; k = this.link[k]) { const b = L[k]; if (b === a || Math.abs(b.y - a.y) > 1.5) continue; const dx = b.x - a.x, dz = b.z - a.z; if (dx * dx + dz * dz < 12) this.meet(a, dx, dz, Math.sin(b.yaw) * b.speed, Math.cos(b.yaw) * b.speed, 0.98, (b.group !== null && b.group === a.group) || (b.tour !== null && b.tour === a.tour), a.mode === 'walk' && b.mode === 'walk' ? 0.74 : 0.55); }
    const dx = this.px - a.x, dz = this.pz - a.z, far = 5.5 + (this.hustle ? 2.2 * Math.hypot(this.pvx, this.pvz) : 0); if (dx * dx + dz * dz < far * far && Math.abs(this.py - a.y) < 1.6) this.meet(a, dx, dz, this.pvx, this.pvz, this.riding ? 1.5 : 1.05, a.part !== null, 0.56); if (a.aside > 0) { a.aside -= dt; this.side += a.asideTo * 1.5; }
    const { side, sx, sz } = this, slow = this.slowTo; if (a.group && a.mode === 'walk' && Math.abs(side) > 0.4) a.group.file = 1.7; a.dodge = damp(a.dodge, clamp(side, -1.3, 1.3), side ? 4 : 1.1, dt); a.slow = damp(a.slow, slow, slow < a.slow ? 10 : 3, dt);
    if (a.mode === 'walk' || a.mode === 'stand') { const l = Math.hypot(sx, sz); if (l > 0.001) { const m = Math.min(l, 1.3 * dt) / l; a.x += sx * m; a.z += sz * m; } }
    if (a.dist < 30 && a.mode === 'walk' && !a.gone && ((this.frame + a.row) & 7) === 0) { this.probe.set(a.x, a.y, a.z); if (this.world.resolveCapsule(this.probe, 0.26, 1.7)) { a.x += clamp(this.probe.x - a.x, -0.12, 0.12); a.z += clamp(this.probe.z - a.z, -0.12, 0.12); } }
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
      if (!a.alive || a.held || Math.abs(a.y - y) > 4) continue; const dx = a.x - x, dz = a.z - z, d = Math.hypot(dx, dz), turn = Math.abs(wrap(Math.atan2(-dx, -dz) - a.yaw));
      if (what === 'bell') { const al = v > 0.5 ? (dx * this.pvx + dz * this.pvz) / v : d; if (d > 18 || al < -1) continue; if (a.mode === 'walk' && v > 0.5) { const la = (-dx * this.pvz + dz * this.pvx) / v; if (Math.abs(la) < 2.2) { const k = la >= 0 ? 1 : -1, wx = (-this.pvz / v) * k, wz = (this.pvx / v) * k; a.aside = 1.6 + this.rnd() * 0.8; a.asideTo = -wx * Math.cos(a.yaw) + wz * Math.sin(a.yaw) >= 0 ? 1 : -1; } } if (d < 12) { a.react = 'look'; a.reactIn = 0.12 + this.rnd() * 0.3; } continue; }
      if (d > (what === 'cheer' ? 18 : 14) || turn > (what === 'cheer' || what === 'fall' ? 2.6 : 1.8) || this.prop(a) === 'phone_call') continue; near.push({ a, k: d + turn * 3 + this.rnd() * 3 });
    }
    near.sort((p, q) => p.k - q.k).slice(0, what === 'wave' ? 3 : what === 'cheer' ? 6 : 8).forEach(({ a }, i) => { a.react = what === 'wave' && i > 0 && this.rnd() < 0.35 ? 'look' : what; a.reactIn = 0.3 + this.rnd() * 0.6 + i * 0.25; });
  }
  private respond(a: Agent): void {
    const c = this.clips[a.gender], w = a.react; a.react = ''; a.reactIn = 0; if (!a.alive || a.held) return; a.glance = w === 'wave' ? 2.4 : w === 'look' ? 1.1 : 1.8; a.glanceWait = a.glance + 3; if (a.part || this.prop(a) === 'umbrella' || a.runner) return;
    if (w === 'wave') { a.once = true; this.overlay(a, c.wave, Mask.RightArm); } else if (w === 'cheer' && this.rnd() < 0.6) { a.once = true; this.overlay(a, c.laugh, Mask.Upper); }
  }

  /** Conversations: one speaks, the others listen, now and then somebody laughs. */
  private chat(g: Group, dt: number, env: EnvironmentState): void {
    if (g.file > 0) g.file -= dt; if (g.members.length < 2) return; const held = anyHeld(g), bad = env.rain > 0.25 || env.snowfall > 0.4; if (held) return; g.t -= dt;
    if (g.kind !== 'walk') { g.life -= dt; if (g.life < 0 || bad) { this.breakUp(g); return; } }
    if (g.t > 0) return; g.t = 3.5 + this.rnd() * 7; let s = Math.floor(this.rnd() * g.members.length); if (s === g.speaker) s = (s + 1) % g.members.length; g.speaker = s;
    for (let i = 0; i < g.members.length; i++) {
      const m = g.members[i], c = this.clips[m.gender], r = this.rnd(); if (m.part || m.rising) continue; if (i === s) m.talking = g.t * (0.7 + r * 0.4);
      if (m.mode === 'stand') this.play(m, i === s ? (r < 0.5 ? c.talk : c.talk2) : r < 0.12 ? c.laugh : r < 0.32 ? c.nod : r < 0.46 ? c.folded : r < 0.73 ? c.listen : c.listen2, 0.5, this.rnd() * 0.6); else if (m.over === c.umbrella || m.b === c.prone || m.b === c.rise || (m.over === c.text && m.overOn && r < 0.7)) continue;
      else if (m.mode !== 'walk' && i !== s && r < 0.2) { m.once = true; this.overlay(m, r < 0.1 ? c.laugh : c.nod, Mask.Upper); } else this.overlay(m, i === s && r < 0.75 ? (r < 0.4 ? c.talk : c.talk2) : null, Mask.Arms);
    }
  }
  /** Time to go: whoever sits gets up, and when all of them stand they set off together. */
  private breakUp(g: Group): void { let up = true; for (const m of g.members) if (m.mode !== 'stand') { up = false; if (!m.rising && m.goal > 3) m.goal = this.rnd() * 2.5; } if (!up) return; g.kind = 'walk'; g.life = 1e9; for (const m of g.members) this.setOff(m, g.members[0]); }
  /** Stop standing about and join the nearest path. */
  setOff(a: Agent, lead: Agent = a): void {
    const g = this.graph; a.waits = false; if (!g) return; if (lead !== a && lead.mode === 'walk') { this.startWalk(a, lead.edge, lead.dir, lead.s); return; } const e = g.nearest(a.x, a.z, 40); if (e < 0) { a.goal = -1; return; } const d = Math.cos(a.yaw - Math.atan2(g.ux[e], g.uz[e])) > 0 ? 1 : -1; this.startWalk(a, e, d, 0);
  }

  private gaze(a: Agent, dt: number, env: EnvironmentState): void {
    const to = (x: number, z: number): number => wrap(Math.atan2(x - a.x, z - a.z) - a.yaw); let look = 0, pitch = 0, fast = 4.5; const pd = Math.hypot(this.px - a.x, this.pz - a.z), pr = to(this.px, this.pz), eyes = 1.6 * a.scale;
    if (a.group && a.group.members.length > 1) { const s = a.group.members[a.group.speaker % a.group.members.length], o = s === a ? a.group.members[(a.group.speaker + 1 + (Math.floor(Math.max(0, a.group.t) * 0.45) % (a.group.members.length - 1))) % a.group.members.length] : s; const r = to(o.x, o.z), k = a.mode === 'walk' ? (Math.sin(a.act * 0.9 + a.mood * 9) > 0.1 ? 0.75 : 0) : 0.9; look = clamp(r, -1.15, 1.15) * k; if (a.b === this.clips[a.gender].prone) pitch = -0.1; }
    else if (a.mode === 'walk') { look = Math.sin(a.act * 0.37 + a.mood * 20) * 0.16; pitch = a.umbrella || env.rain < 0.2 ? 0.02 : 0.24; } else look = Math.sin(a.act * 0.23 + a.mood * 20) * 0.45;
    if (a.part || a.tour) { const w = a.part ? a.part.watching() : a.tour!.watching(a); if (w) { const d = Math.max(0.5, Math.hypot(w.x - a.x, w.z - a.z)); look = clamp(to(w.x, w.z), -1.25, 1.25); pitch = clamp(Math.atan2(a.y + (a.mode === 'sit' ? 1.16 : a.mode === 'lawn' ? 0.78 : 1.6) * a.scale - w.y, d), -0.55, 0.6); fast = 6; } }
    const p = this.prop(a); if (p === 'phone_text') { look = a.mode === 'walk' ? -0.12 : -0.05; pitch = a.b === this.clips[a.gender].text ? 0.06 : 0.46; }
    a.glanceWait -= dt; if (a.glance > 0) a.glance -= dt; else if (a.glanceWait <= 0 && pd < (this.hustle ? 9 : 5.5) && Math.abs(pr) < (this.hustle ? 1.9 : 1.35) && Math.abs(this.py - a.y) < 2) { if (this.rnd() < (p === 'phone_text' ? 0.25 : this.hustle ? 0.95 : 0.7)) a.glance = 0.7 + this.rnd() * 1.6; a.glanceWait = a.glance + 2.5 + this.rnd() * 7; }
    if (a.held || a.glance > 0) { look = clamp(pr, -1.2, 1.2); pitch = clamp(Math.atan2(a.y + eyes - (this.py + 1.62), Math.max(0.6, pd)), -0.5, 0.5); fast = a.held ? 10 : 7; if (a.mode === 'sit' || a.mode === 'lawn') pitch = clamp(Math.atan2(a.y + (a.mode === 'sit' ? 1.16 : 0.78) - (this.py + 1.62), Math.max(0.6, pd)), -0.6, 0.4); }
    const low = a.mode === 'sit' || a.mode === 'lawn', aim = a.held ? pr : a.part && a.talking > 0 ? look : 0, twist = low && a.b !== this.clips[a.gender].prone ? clamp(aim * 0.42, -0.6, 0.6) : 0; a.twist = damp(a.twist, twist, 3.2, dt); if (low) look = clamp((a.held ? pr : look) - a.twist, -1.2, 1.2);
    a.look = damp(a.look, look, fast, dt); a.lookP = damp(a.lookP, pitch, fast, dt); a.eyeT -= dt; if (a.eyeT < 0) { a.eyeT = 0.5 + this.rnd() * 2.6; a.wantLook = (this.rnd() - 0.5) * 0.26; a.wantLookP = (this.rnd() - 0.5) * 0.1; } const calm = a.held || a.glance > 0 ? 0.25 : 1; a.eye = damp(a.eye, a.wantLook * calm + clamp((look - a.look) * 0.6, -0.4, 0.4), 22, dt); a.eyeP = damp(a.eyeP, a.wantLookP * calm, 22, dt);
    a.blinkT -= dt; if (a.blinkT < 0) { a.blinkT = 1.6 + this.rnd() * 5; a.blink = 1; } if (a.blink > 0) a.blink = Math.max(0, a.blink - dt / 0.17); if (a.talking > 0) a.talking -= dt;
  }

  /** People in a standing or sitting mode, minding their own business. */
  private rest(a: Agent, dt: number, env: EnvironmentState): void {
    const c = this.clips[a.gender], bad = env.rain > 0.25 || env.snowfall > 0.4; a.act += dt; if (a.held) { this.face(a, dt); return; } if (a.speed !== 0) a.speed = 0; if (this.dusk > 0 && (a.mode === 'lawn' || (a.mode === 'sit' && a.seat !== null && !this.lit.has(a.seat)))) this.soon(a, this.dusk > 1 ? 12 : 90);   // nobody stays on the grass or on a bench without a lamp
    if (a.mode === 'sit') {
      if (a.rising) { if (a.b === c.standup && a.bt > 0.985) { const d = c.standup.travel[1] * a.scale; a.x += Math.sin(a.yaw) * d; a.z += Math.cos(a.yaw) * d; a.zb -= c.standup.travel[1]; a.rising = false; this.freeSeat(a); a.ahead = 0; a.floor = this.world.floorHeight(a.x, a.z, a.y + 0.8); this.onFeet(a, c); } return; }
      a.goal -= dt; if (a.goal < 0 || bad) { a.goal = 1e6; a.rising = true; this.overlay(a, null); this.play(a, c.standup, 0.45, 0); if (a.b !== c.standup) { a.rising = false; a.goal = 0.2; } } return;
    }
    if (a.mode === 'lawn') {
      if (a.rising) { if (a.b === c.rise && a.bt > 0.97) { a.rising = false; this.onFeet(a, c); } return; } a.goal -= dt; if (a.goal < 0 || bad) { a.goal = 1e6; a.rising = true; this.overlay(a, null); this.play(a, c.rise, 0.7, 0); if (a.b !== c.rise) { a.rising = false; a.goal = 0.2; } } return;
    }
    if (Math.abs(a.floor - a.y) > 0.002) a.y = damp(a.y, a.floor, 8, dt); if (a.group?.kind === 'stand' && this.turnTo(a, Math.atan2(a.group.x - a.x, a.group.z - a.z), dt, 0.7)) return;
    if (!a.group) { a.goal -= dt; if (a.goal < 0 || (bad && !(a.waits && a.umbrella))) { this.setOff(a); a.goal = 0; return; } if (a.bt >= 0.999 && a.b.kind === 'once' && a.b !== c.text && a.b !== c.call) this.play(a, c.idle, 0.6); if (a.act > 16) { a.act = this.rnd() * 5; const r = this.rnd(); this.play(a, r < 0.4 ? c.text : r < 0.5 ? c.look : r < 0.62 ? c.fidget : r < 0.75 ? c.wait : r < 0.85 ? c.folded : c.idle, 0.6); } }
  }
  /** Just got up: alone they walk on, with friends they wait for the others. */
  private onFeet(a: Agent, c: Clips): void { a.mode = 'stand'; a.goal = 0.5; if (a.group) this.play(a, c.idle, 0.5); else this.setOff(a); }
  /** Somebody the player talks to: turn round at once, step up or back to the distance people keep, then stand and gesture. */
  private face(a: Agent, dt: number): void {
    const c = this.clips[a.gender], dx = this.px - a.x, dz = this.pz - a.z, d = Math.hypot(dx, dz), yaw = Math.atan2(dx, dz); if (a.mode === 'sit' || a.mode === 'lawn') return;
    const still = Math.hypot(this.pvx, this.pvz) < 0.4, off = Math.abs(wrap(yaw - a.yaw)), move = still && off < 0.5 && (d < 0.85 || d > 2 || (a.step !== 0 && (d < 1.1 || d > 1.45))) ? (d < 1.25 ? -0.5 : Math.min(1.1, (d - 1.25) * 1.5 + 0.25)) : 0; a.step = move;
    if (move !== 0 || a.speed !== 0) {
      a.speed += clamp(move - a.speed, -3.5 * dt, 2.4 * dt); if (move === 0 && Math.abs(a.speed) < 0.05) a.speed = 0; a.yaw = wrap(a.yaw + clamp(wrap(yaw - a.yaw) * 5, -3.8, 3.8) * dt); a.x += Math.sin(a.yaw) * a.speed * dt; a.z += Math.cos(a.yaw) * a.speed * dt; a.ahead = 0; a.floor = this.world.floorHeight(a.x, a.z, a.y + 0.6); a.y = damp(a.y, a.floor, 10, dt);
      if (Math.abs(a.speed) > 0.15) { if (a.b.kind !== 'move') this.play(a, c.stroll, 0.25, this.rnd() < 0.5 ? 0.2 : 0.7); } else if (move === 0 && a.b.kind === 'move' && a.shuffle <= 0) this.play(a, c.idle, 0.3); return;
    }
    if (!this.turnTo(a, yaw, dt, 0.22, 1.5)) { if (a.talking > 0.6 && a.b !== c.talk && a.b !== c.talk2) this.play(a, this.rnd() < 0.5 ? c.talk : c.talk2, 0.45, this.rnd() * 0.5); else if (a.talking <= 0 && (a.b === c.talk || a.b === c.talk2 || a.b.kind === 'move')) this.play(a, a.b.kind === 'move' ? c.idle : c.listen, 0.6); }
  }
  /** Small steps on the spot until the body looks along `yaw`. True while turning. */
  turnTo(a: Agent, yaw: number, dt: number, slack = 0.6, quick = 1): boolean {
    const c = this.clips[a.gender], r = wrap(yaw - a.yaw);
    if (a.shuffle > 0 ? Math.abs(r) > 0.1 : Math.abs(r) > slack) { const d = clamp(r * 3.4 * quick, -2.6 * quick, 2.6 * quick) * dt; a.yaw = wrap(a.yaw + d); a.shuffle = 1; if (a.b !== c.stroll) this.play(a, c.stroll, 0.25, 0.2); if (a.b === c.stroll) a.bt = (a.bt + Math.abs(d) * 0.32) % 1; return true; }
    if (a.shuffle > 0) { a.shuffle = 0; this.play(a, c.idle, 0.3); } return false;
  }

  // ---- one frame ------------------------------------------------------------------------------------------------------------------------------
  /** People far away move only every few hundredths of a second, by as much as they are behind. */
  step(dt: number, player: PlayerState, env: EnvironmentState): void {
    this.frame++; this.px = player.position.x; this.py = player.position.y; this.pz = player.position.z; this.pvx = player.velocity.x; this.pvz = player.velocity.z; this.riding = player.mode === 'ride'; this.hustle = Math.hypot(this.pvx, this.pvz) > 4.3; this.time += dt; this.wet = env.rain > 0.12; this.storm = env.weather === 'storm' && env.rain > 0.3; this.dusk = env.night > 0.6 ? 2 : env.night > 0.12 ? 1 : 0; this.haste = 1 + 0.16 * Math.min(1, env.rain * 2) + (this.storm ? 0.1 : 0); const L = this.agents; this.head.fill(-1);
    for (let i = 0; i < L.length; i++) { const a = L[i]; if (!a.alive) continue; a.dist = Math.hypot(a.x - this.px, a.z - this.pz); if (a.carried) continue; const h = (Math.floor(a.x / 4) & 63) * 64 + (Math.floor(a.z / 4) & 63); this.link[i] = this.head[h]; this.head[h] = i; }
    for (let i = 0; i < L.length; i++) {
      const a = L[i]; if (!a.alive) continue; a.lag += dt; if (a.dist > 45 && !a.part && !a.held && a.lag < (a.dist > 110 ? 0.045 : 0.022)) continue; const h = a.lag; a.lag = 0; a.moved = true;
      if (a.gone) { a.shade -= h / 0.7; if (a.shade <= 0) { this.hooks.vanish(a); continue; } } else if (a.shade < 1) a.shade = Math.min(1, a.shade + h / 0.9);
      try { this.live(a, h, env); } catch (e) { this.trouble(a, e); }   // one of them in trouble must not stop everybody
    }
  }
  private told = 0;
  /** Something went wrong with one person: say who, once in a while, and let them start afresh. People with a part keep it. */
  private trouble(a: Agent, e: unknown): void {
    if (this.told++ < 5) console.error(`person ${a.row} (${a.mode}, ${a.part ? `part ${a.part.id}` : a.tour ? 'tour' : a.group ? `group of ${a.group.members.length}` : 'alone'}, ${a.b.name})`, e); if (!a.alive || a.part) return; if (a.held) { a.held = false; } this.leave(a); a.seat && this.freeSeat(a); a.tour = null; this.hooks.vanish(a);
  }
  private live(a: Agent, dt: number, env: EnvironmentState): void {
    const c = this.clips[a.gender], g = a.group; if (g) { if (g.members.length < 2) a.group = null; else if (g.members[0] === a) this.chat(g, dt, env); }
    if (a.reactIn > 0 && (a.reactIn -= dt) <= 0) this.respond(a); if (a.part) { a.act += dt; a.part.think(dt, env); } else if (a.tour) { a.act += dt; a.tour.move(a, dt, env); }
    else if (a.mode === 'walk') {
      a.act += dt; if (a.held) this.face(a, dt); else if (this.graph) { if (a.speed < 0) a.speed = 0; this.walk(a, dt); }
      if ((a.over === c.text || a.over === c.call) && a.overOn && (a.act > 45 || a.held)) { a.overOn = false; a.act = 0; } else if (!a.overOn && !a.group && !a.runner && !a.held && !a.hurry && a.act > 30) { a.act = 0; if (this.rnd() < 0.26) this.usePhone(a, this.rnd() < 0.7); }
    } else this.rest(a, dt, env);
    if (a.mode === 'walk' || a.mode === 'stand') { if (this.wet && a.umbrella && !a.runner) { if (a.over !== c.umbrella) this.overlay(a, a.over && a.ow > 0 ? null : c.umbrella, Mask.LeftArm); else a.overOn = true; } else if (a.over === c.umbrella) a.overOn = false; }
    if (a.dist < 85) { if (!a.part || a.speed > 0.05) this.avoid(a, dt); if (a.dist < 60) this.gaze(a, dt, env); } else { a.slow = 1; a.dodge = 0; }
    this.advance(a, dt);
  }
  private advance(a: Agent, dt: number): void {
    const go = (c: Clip, t: number, who: boolean): number => {
      if (c.kind === 'move') { t += (a.speed * dt) / (c.speed * c.duration * a.scale); return t - Math.floor(t); } if (c.kind === 'loop') { t += dt / c.duration; return t - Math.floor(t); } if (!who) return t;
      const hold = c.name !== 'standup' && c.name !== 'nod' && c.name !== 'laugh' && c.name !== 'wave'; t += ((a.back ? -1 : 1) * dt) / c.duration; if (t > 0.9999) { t = 0.9999; if (hold) a.back = true; } else if (t < 0) { t = 0; a.back = false; } return t;
    };
    a.bt = go(a.b, a.bt, true); const l = a.group?.members[0]; if (l && l !== a && a.b.kind === 'move' && l.b.kind === 'move' && a.speed > 0.6 && a.mix === 1) { const d = l.bt - a.bt, e = d - Math.round(d * 2) / 2; a.bt += clamp(e * 0.8, -0.05, 0.05) * dt; a.bt -= Math.floor(a.bt); }   // friends fall into step
    if (a.mix < 1) { a.at = go(a.a, a.at, false); a.mix = Math.min(1, a.mix + a.fade * dt); if (a.mix === 1 && a.queue) { const q = a.queue; a.queue = null; this.play(a, q, 0.4); } }
    a.ow = clamp(a.ow + (a.overOn ? dt * 2.6 : -dt * 2.6), 0, 1); if (a.over && a.ow > 0) { a.ot += ((a.overBack ? -1 : 1) * dt) / a.over.duration; if (a.ot > (a.once ? 0.9 : 0.98)) { if (a.once) a.overOn = false; else a.overBack = true; } else if (a.ot < 0.02) a.overBack = false; a.ot = clamp(a.ot, 0, 0.999); } else if (!a.overOn) { a.over = null; a.once = false; }
  }
  write(a: Agent, d: Float32Array): void {
    const o = a.row * STATE_FLOATS, f = (c: Clip, t: number) => c.start + Math.min(t, 0.9999) * (c.frames - 1), one = a.mix >= 1, cap = a.shuffle > 0 && a.b.kind === 'move' ? 0.5 : 1; d[o + S.X] = a.x; d[o + S.Y] = a.y; d[o + S.Z] = a.z; d[o + S.YAW] = a.yaw; d[o + S.SCALE] = a.scale;
    d[o + S.FA] = f(one && cap === 1 ? a.b : a.a, one && cap === 1 ? a.bt : a.at); d[o + S.FB] = f(a.b, a.bt); d[o + S.MIX] = one && cap === 1 ? 0 : soft(a.mix) * cap; d[o + S.ROOT_A] = one && cap === 1 ? a.zb : a.za; d[o + S.ROOT_B] = a.zb;
    d[o + S.OVER] = a.over ? f(a.over, a.ot) : 0; d[o + S.OVERW] = a.over ? soft(a.ow) * (a.mask === Mask.Arms ? 0.8 : 1) : 0; d[o + S.MASK] = a.mask; d[o + S.FEMALE] = a.gender === 'f' ? 1 : 0; d[o + S.LOOK_YAW] = a.look; d[o + S.LOOK_PITCH] = a.lookP; d[o + S.EYE_YAW] = a.eye; d[o + S.EYE_PITCH] = a.eyeP; d[o + S.BLINK] = a.blink > 0 ? Math.sin(Math.PI * a.blink) : 0; const t = a.talking > 0 ? this.time * 9.6 + a.mood * 50 : 0; d[o + S.JAW] = a.talking > 0 ? clamp(0.2 + 0.27 * Math.sin(t * 1.3) + 0.2 * Math.sin(t * 2.9 + 1), 0, 0.66) : 0; d[o + S.LEAN] = a.runner ? 0.05 : 0; d[o + S.TWIST] = a.twist; d[o + S.ROLL] = 0;
  }
}
