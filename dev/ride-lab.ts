// A course for the player, the bicycle and the disc whose every slope and step is known: runs in the page (dev/ride.html) and, without any graphics, in node.
import * as THREE from 'three';
import { Events } from '../src/core/events.ts';
import { QUALITY } from '../src/core/quality.ts';
import type { EnvironmentState, GameContext, SurfaceType } from '../src/core/types.ts';
import { BikeSystem, type BikeDeps } from '../src/play/bike.ts';
import type { Actor, Bicycle, CastSpec, Move, MoveOptions, PropSpots, Spot3 } from '../src/play/contracts.ts';
import { FrisbeeSystem } from '../src/play/frisbee.ts';
import { InteractSystem } from '../src/play/interact.ts';
import { Input, type Action } from '../src/player/input.ts';
import { PlayerSystem, type AvatarLike } from '../src/player/player.ts';
import { World } from '../src/world/query.ts';
import type { TerrainData } from '../src/world/terrainData.ts';

const clamp = (x: number, a: number, b: number): number => Math.min(b, Math.max(a, x)), soft = (a: number, b: number, x: number): number => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
/** Lanes run north (−z) from z = 0, 14 m apart. `rise` per metre between z = −10 and −50. */
export const LANE = { flat: 0, s10: 14, s20: 28, s35: 42, bank: 56, stairs: 70, kerb: 84, trees: 98, hall: 112, ledges: 126, open: 200 };
const SLOPE: [number, number, number, number][] = [[LANE.s10, 0.1, -10, -50], [LANE.s20, 0.2, -10, -50], [LANE.s35, 0.35, -10, -50], [LANE.bank, 1.25, -10, -13]];
/** The ground: flat but for the ramps, which end sideways within a metre. */
export function labHeight(x: number, z: number): number {
  for (const [cx, g, z0, z1] of SLOPE) { const d = Math.abs(x - cx); if (d < 6) return g * (clamp(-z, -z0, -z1) + z0) * clamp((6 - d) / 1.2, 0, 1); }
  if (x > 180) return 1.2 * Math.sin(x / 23) * Math.cos(z / 31) + 0.35 * Math.sin(x / 7.3 + z / 9.1); return 0; // open, rolling grass
}
const terrain = { height: labHeight, normal: (x: number, z: number, o: THREE.Vector3) => { const e = 0.05; return o.set(labHeight(x - e, z) - labHeight(x + e, z), 2 * e, labHeight(x, z - e) - labHeight(x, z + e)).normalize(); } } as unknown as TerrainData;
export interface Box { x: number; y: number; z: number; w: number; h: number; d: number; walk: boolean }
/** `y` is the underside. Everything with corners. */
export const BOXES: Box[] = [];
const box = (x: number, y: number, z: number, w: number, h: number, d: number, walk = false): void => { BOXES.push({ x, y, z, w, h, d, walk }); };
box(LANE.flat, -1, -20, 10, 4, 0.4); box(LANE.flat + 5, -1, -15, 0.4, 4, 10.4);                                    // a wall ahead and one to the right: a corner
for (let i = 0; i < 10; i++) { box(LANE.stairs, i * 0.16 - 1, -8 - i * 0.32, 4, 1.16, 0.34, true); box(LANE.stairs, i * 0.16 - 1, -18.7 + i * 0.32, 4, 1.16, 0.34, true); } box(LANE.stairs, 0.6, -13.35, 4, 1, 4.5, true); // up ten steps, a landing, down again
box(LANE.kerb, -1, -13, 8, 1.13, 6, true); box(LANE.kerb, -1, -24, 1.8, 1.45, 0.5); box(LANE.kerb, 0.4, -24.27, 1.8, 0.45, 0.06); // a pavement 13 cm high, a bench facing south
box(LANE.trees, -1, -30, 8, 1.9, 0.16);                                                                             // a thin garden wall
box(LANE.hall - 1.7, 0, -20, 0.3, 3, 24); box(LANE.hall + 1.7, 0, -20, 0.3, 3, 24); box(LANE.hall, 3, -20, 3.7, 0.2, 24); // an arcade
[0.3, 0.5, 0.9, 1.25, 1.5].forEach((h, i) => box(LANE.ledges + i * 5, -1, -12, 4, 1 + h, 4)); // ledges of growing height
export const LEDGES = [0.3, 0.5, 0.9, 1.25, 1.5];
/** x, z, radius, bottom, top. */
export const POSTS: number[] = []; for (let i = 0; i < 9; i++) POSTS.push(LANE.trees + (i % 2 ? 1.1 : -1.1), -5 - i * 2.6, 0.25, -1, 9);
const SURFACES: SurfaceType[] = ['grass', 'asphalt', 'brick', 'gravel', 'mulch', 'concrete', 'water'];

export function labWorld(): World {
  const w = new World(terrain); for (const b of BOXES) { const g = new THREE.BoxGeometry(b.w, b.h, b.d).translate(b.x, b.y + b.h / 2, b.z), p = new Float32Array(g.getAttribute('position').array), i = Uint32Array.from(g.getIndex()!.array); if (b.walk) w.addWalkable(p, i); else w.addSolid(p, i); }
  w.addPosts(POSTS); w.build(); const res = 0.5, x0 = -10, y1 = 100, cols = 800, rows = 400, data = new Uint8Array(cols * rows);
  for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) { const x = x0 + (c + 0.5) * res; data[r * cols + c] = x > 180 ? 0 : 1; } w.setSurface({ data, cols, rows, x0, y1, res, names: SURFACES }); return w;
}

export function labContext(world: World): GameContext {
  const env = { hour: 14, dayOfYear: 280, season: 'autumn', weather: 'clear', lightDir: new THREE.Vector3(0.4, 0.8, 0.3), sunElevation: 0.9, night: 0, cloudCover: 0, rain: 0, snowfall: 0, wetness: 0, snowCover: 0, fog: 0, wind: new THREE.Vector3(), exposure: 1 } as EnvironmentState;
  return { renderer: null as never, scene: new THREE.Scene(), camera: new THREE.PerspectiveCamera(62, 16 / 9, 0.12, 3500), quality: { ...QUALITY.medium }, env, world, player: { position: new THREE.Vector3(), velocity: new THREE.Vector3(), heading: 0, mode: 'walk', grounded: true, avatar: '' }, assets: null as never, events: new Events(), gaze: null, time: { now: 0, dt: 0, frame: 0 } };
}
/** A plain figure: the controller must be right without any help from the avatar. */
export const plain = (): AvatarLike => ({ object3D: new THREE.Group(), update() {} });

/** A bicycle without a picture, in the measures of the real one. */
export function wireBicycle(): Bicycle {
  const V = (x: number, y: number, z: number): THREE.Vector3 => new THREE.Vector3(x, y, z), object = new THREE.Group(), part = (p: THREE.Object3D, at: THREE.Vector3): THREE.Object3D => { const o = new THREE.Object3D(); o.position.copy(at); p.add(o); return o; };
  const rear = part(object, V(0, 0.345, -0.53)), cranks = part(object, V(0, 0.285, -0.084)), head = part(object, V(0, 0.72, 0.35)); head.rotation.x = -0.34; const steering = part(head, V(0, 0, 0)), front = part(steering, V(0, -0.4, 0.05)), pedals: [THREE.Object3D, THREE.Object3D] = [part(cranks, V(0.135, 0, -0.17)), part(cranks, V(-0.135, 0, 0.17))];
  return { object, wheels: [front, rear], steering, cranks, pedals, wheelRadius: 0.345, wheelbase: 1.06, seat: V(0, 0.962, -0.3), bars: [V(0.309, 1.033, 0.172), V(-0.309, 1.033, 0.172)], crank: V(0, 0.285, -0.084), crankLength: 0.17, stance: 0.135 };
}
/** Where bicycles stand in the lab: a rack of four on the flat lane, facing east, the last one the other way round; one alone on the open grass. */
export const RACK: [number, number, number][] = [[LANE.flat - 7, 20, 90], [LANE.flat - 7, 20.6, 90], [LANE.flat - 7, 21.2, 90], [LANE.flat - 7, 21.8, 270], [LANE.open + 10, 30, 0]];
export function wireProps(rack = RACK, height = labHeight): Pick<PropSpots, 'bikes' | 'bicycle'> & { taken: Set<number> } { const taken = new Set<number>(), l = rack.map(([x, z, heading], i) => ({ x, y: height(x, z), z, heading, colour: 0x2f5d73, take: () => void taken.add(i), put: () => void taken.delete(i) })); return { bikes: () => l, bicycle: wireBicycle, taken }; }
/** People who walk straight on: x, z, vx, vz. */
export class Folk {
  l: number[][] = []; rang = 0; around(x: number, _y: number, z: number, r: number, out: Float32Array): number { let n = 0; for (const p of this.l) if ((p[0] - x) ** 2 + (p[1] - z) ** 2 < r * r && n * 4 < out.length) out.set(p, n++ * 4); return n; }
  noticed(what: string): void { if (what === 'bell') this.rang++; } update(dt: number): void { for (const p of this.l) { p[0] += p[2] * dt; p[1] += p[3] * dt; } }
}

/** Somebody with a part, without a body: walks as fast as he is told, turns to what he looks at, and has a hand where a hand would be. */
export class Puppet implements Actor {
  readonly alive = true; readonly role = 'student' as const; readonly position = new THREE.Vector3(); yaw = 0; speed = 0; fastest = 0; private look: Spot3 | null = null; private way: { x: number; z: number; v: number; yaw: number | null; ok: (b: boolean) => void } | null = null; act: { m: Move; t: number; at: number; end: number; spot?: Spot3; f?: () => void; ok: () => void } | null = null; private v = new THREE.Vector3(); private o = new THREE.Vector3(); private y = new THREE.Vector3(); private w = new THREE.Vector3();
  constructor(readonly id: string, s: CastSpec) { this.position.set(s.x, labHeight(s.x, s.z), s.z); this.yaw = ((s.heading ?? 0) * Math.PI) / 180; }
  get heading(): number { return ((this.yaw * 180) / Math.PI + 360) % 360; }
  head(o: THREE.Vector3): THREE.Vector3 { return o.copy(this.position).setY(this.position.y + 1.6); } speak(): void {} sit(): void {} release(): void {} face(to: 'player' | Spot3 | null): void { this.look = to === 'player' ? null : to; }
  move(m: Move, spot?: Spot3, o: MoveOptions = {}): Promise<void> { this.act?.ok(); const at = m === 'throw' ? 0.75 : o.in ?? 0.6; return new Promise((ok) => { this.act = { m, t: 0, at, end: at + 0.75, spot, f: o.moment, ok }; }); }
  goTo(x: number, z: number, o: { speed?: number; heading?: number } = {}): Promise<boolean> { this.way?.ok(false); this.way = null; const yaw = o.heading === undefined ? null : (o.heading * Math.PI) / 180; if (Math.hypot(x - this.position.x, z - this.position.z) < 0.3) { if (yaw !== null) this.yaw = yaw; return Promise.resolve(true); } return new Promise((ok) => { this.way = { x, z, v: o.speed ?? 1.4, yaw, ok }; }); }
  hand(side: 'left' | 'right', out: THREE.Matrix4): THREE.Matrix4 {
    const p = this.position, f = this.v.set(Math.sin(this.yaw), 0, -Math.cos(this.yaw)), r = this.o.set(Math.cos(this.yaw), 0, Math.sin(this.yaw)), s = side === 'right' ? 1 : -1, a = this.act, k = a && (a.m === 'throw' || a.m === 'catch') ? soft(a.at - 0.45, a.at, a.t) * (1 - soft(a.at + 0.1, a.end, a.t)) : 0, w = k * Math.PI * 0.5;
    const Y = this.y.set(f.x * Math.sin(w), -Math.cos(w), f.z * Math.sin(w)), Z = this.w.copy(r).multiplyScalar(-s), at = new THREE.Vector3(p.x + r.x * 0.27 * s, p.y + 0.82, p.z + r.z * 0.27 * s); if (k) at.lerp(a!.m === 'catch' && a!.spot ? new THREE.Vector3(a!.spot.x + r.x * 0.12, a!.spot.y, a!.spot.z + r.z * 0.12) : new THREE.Vector3(p.x + f.x * 0.65 + r.x * 0.16 * s, p.y + 1.4, p.z + f.z * 0.65 + r.z * 0.16 * s), k); return out.makeBasis(new THREE.Vector3().crossVectors(Y, Z), Y, Z).setPosition(at.x, at.y, at.z);
  }
  update(dt: number): void {
    const p = this.position, w = this.way, turn = (to: number, k: number): void => { const d = Math.atan2(Math.sin(to - this.yaw), Math.cos(to - this.yaw)); this.yaw += clamp(d * 5, -k, k) * dt; }; let want = 0, left = 0; if (w) { const dx = w.x - p.x, dz = w.z - p.z; left = Math.hypot(dx, dz); want = Math.min(w.v, Math.sqrt(6 * left)); turn(Math.atan2(dx, -dz), 6.5); if (left < 0.2) { this.way = null; this.speed = 0; if (w.yaw !== null) this.yaw = w.yaw; w.ok(true); } } else if (this.look) turn(Math.atan2(this.look.x - p.x, p.z - this.look.z), 2.6);
    this.speed += clamp(want - this.speed, -6 * dt, 4.5 * dt); if (this.speed > this.fastest) this.fastest = this.speed; if (this.way) { const dx = w!.x - p.x, dz = w!.z - p.z, s = Math.min(1, (this.speed * dt) / (left || 1)); p.x += dx * s; p.z += dz * s; } p.y = labHeight(p.x, p.z); const a = this.act; if (a) { a.t += dt; if (a.f && a.t >= a.at) { const f = a.f; a.f = undefined; f(); } if (a.t >= a.end) { if (this.act === a) this.act = null; a.ok(); } }
  }
}

/** One line of a script: from this second on, these keys are down. */
export interface Line { at: number; keys?: string; act?: Action; yaw?: number; run?: () => void }
export interface Frame { t: number; dt: number }
/** The pictures of a cheap phone: between 22 and 36 a second, no two alike, and now and then nothing at all for a tenth to a quarter of a second, which the engine counts as a twelfth. */
export function phone(seed = 1): () => number { let s = seed; const rnd = (): number => (s = (Math.imul(s, 1103515245) + 12345) & 0x7fffffff) / 0x7fffffff; return () => (rnd() < 0.04 ? Math.min(1 / 12, 0.1 + 0.15 * rnd()) : 1 / (22 + 14 * rnd())); }

/** The player in a world without pictures, stepped by hand. */
export class Lab {
  readonly ctx: GameContext; readonly input: Input; readonly player: PlayerSystem; readonly log: { t: number; what: string; v: number }[] = []; t = 0; private systems: { update(dt: number): void }[] = [];
  private constructor(readonly world: World) { this.ctx = labContext(world); this.input = new Input(document.createElement('div')); this.input.setEnabled(true); this.player = new PlayerSystem(this.input); }
  static async make(world = labWorld()): Promise<Lab> {
    const l = new Lab(world), { events } = l.ctx; await l.player.init(l.ctx); l.player.calm = false; l.player.setAvatar(plain()); l.systems.push(l.player);
    events.on('player:jump', () => l.note('jump')); events.on('player:land', (e) => l.note('land', e.impact)); events.on('player:climb', (e) => l.note('climb', e.height)); events.on('ride:bump', (e) => l.note('bump', e.strength)); events.on('ride:on', () => l.note('on')); events.on('ride:off', () => l.note('off')); return l;
  }
  /** Bicycles, people and the prompt, as in the game. */ readonly interact = new InteractSystem(); readonly folk = new Folk(); props = wireProps(); bike!: BikeSystem;
  async withBike(): Promise<this> {
    await this.interact.init(this.ctx); this.interact.seated = () => this.player.seated; this.interact.heading = () => this.player.yaw; this.bike = new BikeSystem({ player: this.player, interact: this.interact, props: this.props, crowd: this.folk } satisfies BikeDeps); await this.bike.init(this.ctx); this.add(this.folk); this.add(this.bike); this.add(this.interact);
    this.input.onAction((a) => { if (a === 'use') this.interact.interactable()?.use(); }); return this;
  }
  /** Three students with a disc on the open grass. */ disc!: FrisbeeSystem; readonly puppets: Puppet[] = [];
  async withDisc(at = { x: LANE.open + 40, z: 0 }): Promise<this> {
    await this.interact.init(this.ctx); this.interact.seated = () => this.player.seated; this.interact.heading = () => this.player.yaw; const crowd = { cast: (s: CastSpec) => { const p = new Puppet(s.id, s); this.puppets.push(p); return p; }, around: (x: number, y: number, z: number, r: number, o: Float32Array) => this.folk.around(x, y, z, r, o), noticed: () => undefined };
    this.disc = new FrisbeeSystem({ player: this.player, interact: this.interact, props: { disc: () => new THREE.Object3D() }, crowd, at }); await this.disc.init(this.ctx); this.add(this.folk); this.add({ update: (dt) => { for (const p of this.puppets) p.update(dt); } }); this.add(this.disc); this.add(this.interact); this.input.onAction((a) => { if (a === 'use') this.interact.interactable()?.use(); }); return this;
  }
  /** On the bicycle at once, wherever it is wanted. */
  mount(x: number, z: number, heading: number, from = labHeight(x, z)): void { const b = this.bike, own = b as unknown as { out: object[]; home(m: object): void; roll: { dir: number } }; if (b.riding) this.player.teleport(LANE.open + 40, 0, 0); for (const m of own.out.slice()) own.home(m); this.start(LANE.open + 10, 31.5, 0); this.play(0.3, 60, []); this.input.fire('use'); if (!b.riding) throw new Error('no bicycle in reach'); this.play(0.1, 60, []); b.cycle!.place(x, z, (heading * Math.PI) / 180, from); own.roll.dir = 0; this.log.length = 0; }
  note(what: string, v = 0): void { this.log.push({ t: +this.t.toFixed(3), what, v: +v.toFixed(3) }); }
  add(s: { update(dt: number): void }): void { this.systems.push(s); }
  /** Plays a script at a frame rate; `each` sees every frame. */
  play(seconds: number, fps: number | (() => number), script: Line[], each?: (f: Frame) => void): void {
    const even = typeof fps === 'number', n = even ? Math.round(seconds * fps) : Infinity; let i = 0, held: string[] = [], dt = even ? 1 / fps : 0; this.t = 0;
    for (let f = 0; f < n; f++) {
      const t = even ? f / fps : this.t; if (!even && t > seconds - 1e-9) break; while (i < script.length && script[i].at <= t + 1e-9) { const s = script[i++]; if (s.keys !== undefined) { for (const k of held) this.input.press(k, false); held = s.keys.split(' ').filter(Boolean); for (const k of held) this.input.press(k, true); } if (s.yaw !== undefined) this.player.yaw = s.yaw; s.run?.(); if (s.act) this.input.fire(s.act); }
      // A key is pressed at its time, not up to a picture later: otherwise two rides could not be compared.
      if (!even) dt = Math.min(fps(), (script[i]?.at ?? seconds) - t, seconds - t); this.t = t + dt; const c = this.ctx; c.time.now += dt; c.time.dt = dt; c.time.frame++; for (const s of this.systems) s.update(dt); each?.({ t: this.t, dt });
    }
    for (const k of held) this.input.press(k, false);
  }
  start(x: number, z: number, heading = 0): void { this.log.length = 0; this.player.teleport(x, z, heading); this.player.rig.reach = 1; }
}
