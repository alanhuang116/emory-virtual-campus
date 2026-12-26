import * as THREE from 'three';
import type { GameContext, GameSystem, PlayerState } from '../core/types.ts';
import type { Shot, Subject } from '../player/camera.ts';
import { BUS, Coach, frame, HALF, MID, readRoutes, type Halt } from '../player/coach.ts';
import { Driver, type Car, type Outlook } from '../player/driver.ts';
import type { Input } from '../player/input.ts';
import { clamp, damp, HEIGHT, RADIUS, smooth, TICK, wrap } from '../player/motor.ts';
import type { AvatarLike, Hull, Mount, PlayerSystem } from '../player/player.ts';
import { G } from '../render/globals.ts';
import type { Text } from '../ui/host.ts';
import type { Crossings, Over } from '../world/props/crossings.ts';
import type { Marker, Play, PropSpots, Shuttle, Usable } from './contracts.ts';
import type { InteractSystem } from './interact.ts';
import type { Pastime } from './play.ts';
import { Crew, crowded, places, seating, SHUTTLE, whom, type Casting, type Place } from './riders.ts';

const T = (en: string, zh: string): Text => ({ en, zh }), DEG = Math.PI / 180, UP = new THREE.Vector3(0, 1, 0);
type Activity = NonNullable<ReturnType<Play['activity']>>;
const WAIT = T('Wait for the shuttle', '等校车'), SKIP = T('Skip the wait', '跳过等待'), BOARD = T('Get on', '上车'), OFF = T('Get off', '下车'), ASK = T('Get off at the next stop', '下一站下车'), JUMP = T('Skip to the stop', '直接到站');
const COMING: Activity = { id: 'shuttle', hints: [{ key: 'G', text: T('Stop waiting', '不等了') }], value: T('The shuttle is on its way', '校车正在开来') };
const KEYS: Activity['hints'] = [{ key: 'W S', text: T('Seat further to the front or back', '换到前排或后排') }, { key: 'A D', text: T('Left or right side', '换到左侧或右侧') }, { key: 'V', text: T('View from inside or outside', '车内或车外视角') }, { key: 'E', text: OFF }];

/** In the vehicle's own frame, metres: +Z ahead of the rear axle, +X to the left, the doors on the right. Middles of the two doors, their step, the floor, and the deck over the rear axle with one step in the aisle. */
const FRONT = 6.75, BACK = 2.47, SILL = 0.376, FLOOR = 0.36, DECK = 0.75, WALL = 1.27, OUT = -2.05;
const floorAt = (z: number): number => (z > 1.1 ? FLOOR : z > 0.95 ? 0.555 : DECK);
/** Eyes over the floor and over the cushion, a brisk step in the aisle, the point the cabin turns about on its springs. */
const STAND = 1.62, CUSHION = 0.74, PACE = 1.35, HUB = new THREE.Vector3(0, 0.6, 2.8);
/** Seconds: doors opening, closing, and how long he waits for somebody who stands about. */
const OPEN = 1.6, CLOSE = 1.8, PATIENCE = 40;
/** From behind and above: the whole vehicle in its street. */
const SEATED: Shot = { dist: 0, up: STAND, eye: STAND, side: 0, lead: 0, fov: 0, follow: 0, down: 0, free: true };

interface Auto extends Car { y: number; wait: number; lane: number; go: boolean; k: { len: number; name?: string } }
/** As the ear knows a car. */
interface Passing { x: number; z: number; v: number; on: boolean; k: { name: string } }
interface TrafficLike { readonly list: readonly Car[]; /** How busy the streets are now, 0 … 1. */ readonly busy?: number; /** Where people cross. */ readonly crossings?: Crossings; readonly lanes?: readonly { kind: number; rule: number; group: number }[] }
type Vehicle = Shuttle & { cushions?: readonly Place[]; setBrake?(on: boolean): void; /** −1 left, 1 right, 0 off. */ setTurn?(side: number): void };
export interface ShuttleDeps {
  player: PlayerSystem; interact: InteractSystem;
  props?: Partial<Pick<PropSpots, 'shuttle'>> & { setObstacles?(l: { x: number; z: number; r: number }[]): void; traffic?: TrafficLike };
  /** `around`: people near a point, four numbers each: x, z, vx, vz. */ crowd?: Partial<Casting> & { around?(x: number, y: number, z: number, r: number, out: Float32Array): number };
}

/** The visitor inside: on foot along the aisle, or on a seat. Everything in the vehicle's own frame, so that it does not matter how it drives meanwhile. */
class Passenger {
  /** Eyes. */ readonly eye = new THREE.Vector3(); /** The seat he sits on or goes to; -1: none. */ seat = -1; /** On that seat. */ sits = false; /** Metres per second. */ v = 0; /** Which way he goes: own frame, 0 is ahead, positive right. */ dir = 0;
  private way: number[] = []; private u = 0; private len = 0; private then: (() => void) | null = null; private at = new THREE.Vector3();
  get walks(): boolean { return this.way.length > 0; }
  put(x: number, y: number, z: number): void { this.eye.set(x, y, z); this.way.length = 0; this.v = 0; this.then = null; }
  /** Through these points, three numbers each. */
  go(points: number[], then: () => void): void { const e = this.eye, w = this.way = [e.x, e.y, e.z, ...points]; this.u = this.v = this.len = 0; this.sits = false; this.then = then; for (let i = 3; i < w.length; i += 3) this.len += Math.hypot(w[i] - w[i - 3], w[i + 2] - w[i - 1]) + 0.02; }
  /** The place u metres along, left in `at`. */
  private point(u: number): THREE.Vector3 { const w = this.way; let i = 3; for (; i < w.length - 3; i += 3) { const l = Math.hypot(w[i] - w[i - 3], w[i + 2] - w[i - 1]) + 0.02; if (u <= l) break; u -= l; } const l = Math.hypot(w[i] - w[i - 3], w[i + 2] - w[i - 1]) + 0.02, t = clamp(u / l, 0, 1), s = smooth(0, 1, t); return this.at.set(w[i - 3] + (w[i] - w[i - 3]) * t, w[i - 2] + (w[i + 1] - w[i - 2]) * s, w[i - 1] + (w[i + 2] - w[i - 1]) * t); }
  /** The point ahead of him runs along the lines, he follows it round the corners. */
  step(dt: number): void {
    if (!this.way.length) return; const left = this.len - this.u; this.v = Math.min(this.v + 2.8 * dt, PACE, 0.4 + 1.7 * left); this.u = Math.min(this.len, this.u + this.v * dt); const p = this.point(this.u), e = this.eye, dx = p.x - e.x, dz = p.z - e.z; if (dx * dx + dz * dz > 1e-3) this.dir = Math.atan2(-dx, dz);
    e.lerp(p, 1 - Math.exp(-7 * dt)); if (this.u < this.len - 1e-6 || e.distanceToSquared(p) > 4e-4) return; e.copy(p); this.way.length = 0; this.v = 0; const f = this.then; this.then = null; f?.();
  }
  get done(): number { return this.len > 0 ? this.u / this.len : 1; }
}

/**
 * The campus shuttle on its real streets. At a stop E calls it (or skips the wait), it comes with doors, lights and a driver, and the visitor sits down at a window of his choice,
 * looks out while it drives, and gets off at the next stop or a later one. The vehicle is `Coach`, the one at the wheel is `Driver`; this file joins them to the model, to the
 * visitor's body and eyes, and to the rest of the street. There is one shuttle, and only as long as somebody waits for it, sits in it, or sees it drive away.
 */
export class ShuttleSystem implements GameSystem, Mount, Pastime {
  readonly name = 'shuttle'; readonly roof = true; private ctx!: GameContext; private bus: Vehicle | null = null; private cabin: THREE.Object3D | null = null; private halts: Halt[] = []; /** @internal for the tests */ coach: Coach | null = null; /** @internal */ driver: Driver | null = null;
  /** away: nowhere; coming: to the stop where he waits; here: stands with its doors; going: drives, with him or without. */ phase: 'away' | 'coming' | 'here' | 'going' = 'away';
  /** The stop where it halts next, the one he waits at, and whether he sits in it. */ private stop: Halt | null = null; private want: Halt | null = null; aboard = false; private leaving = false; private walking = false; private asked = false; private shut = false; private stood = 0; private rest = 0; private lone = 0; private open = false;
  readonly f = frame(); private acc = 0; private ran = false; private slow = 0; private list: { x: number; z: number; r: number }[] = []; private me = new Passenger(); private outside = false; private cut = false; private reach = 1; private kx = 0; private ky = 0; private own = false; private subject: Subject | null = null; private brake = false; private side = 0; private mix = 0;
  /** From the cabin's own frame to the world, back, and how the cabin stands against the horizon. */ private cab = new THREE.Matrix4(); private inv = new THREE.Matrix4(); private tilt = new THREE.Quaternion(); private q = new THREE.Quaternion(); private p = new THREE.Quaternion(); private e = new THREE.Euler(0, 0, 0, 'YXZ'); private v = new THREE.Vector3(); private w = new THREE.Vector3(); private at = { x: 0, z: 0, tx: 0, tz: 0 }; private m = new THREE.Matrix4(); private planes = new THREE.Frustum(); private ball = new THREE.Sphere(new THREE.Vector3(), 6);
  /** The driver and the other passengers, those who are still missing, and where the cabin was when they were last told. */ private crew: Crew | null = null; private todo: [number, number][] = []; private rows = new Float64Array(12); private taken = new Set<number>(); private windows: number[] = []; /** The crossings on its line. */ private overs: Over[] = []; private oversOf: unknown = null; private oversAt: unknown = null;
  private marks: readonly Marker[] = []; private act: Activity | null = null; private texts = new Map<string, Activity>(); private readonly eyes: Outlook = { clock: () => G.uEmTime.value }; private foot = { x: 0, z: 0, vx: 0, vz: 0 }; private within = false; private readonly sound: Passing = { x: 0, z: 0, v: 0, on: false, k: { name: 'bus' } }; private sounds: Passing[] = [];
  private readonly exit: Usable = { x: 0, y: 0, z: 0, reach: 8, label: () => (!this.aboard || this.leaving ? null : this.phase === 'here' ? OFF : this.asked ? JUMP : ASK), use: () => this.press() };
  private readonly entry: Usable = { x: 0, y: 0, z: 0, reach: 2.7, weight: 0.12, label: () => (this.ready && !this.walking ? BOARD : null), use: () => this.walkUp() };
  /** Whoever waits looks up the street and not at the sign: this one stands where the visitor stands, so it is offered whichever way he turns; a bench or a person in front of him comes first. */
  private readonly here: Usable = { x: 0, y: 0, z: 0, reach: 1, weight: -0.35, label: () => { const h = this.want; if (!h || this.aboard) return null; if (this.phase === 'here' && this.stop === h) return this.ready && !this.walking && this.atDoor(h) ? BOARD : null; const p = this.ctx.player.position; return Math.hypot(h.x - p.x, h.z - p.z) < 9 ? SKIP : null; }, use: () => { if (this.phase === 'here') this.walkUp(); else if (this.want) this.arriveNow(this.want); } };
  private readonly far: Shot = { dist: 12.8, up: 2.9, eye: 2.9, side: 0, lead: 0, fov: 0, follow: 1.1, down: -0.15 };

  constructor(private deps: ShuttleDeps) {}
  async init(ctx: GameContext): Promise<void> {
    this.ctx = ctx; const { props, interact, player, crowd } = this.deps, { world, assets, events } = ctx; if (!props?.shuttle) return; const { halts } = readRoutes(await assets.bytes('play/shuttle.bin'), world); this.halts = halts;
    const bus = this.bus = props.shuttle() as Vehicle, o = bus.object; this.cabin = bus.doors[0]?.parent ?? null; o.visible = false; ctx.scene.add(o); bus.seats.forEach((s, i) => { if (s.heading === 0 && (Math.abs(s.eye.x) > 0.9 || s.eye.x === 0)) this.windows.push(i); });
    for (const h of halts) interact.add({ x: h.x, y: world.floorHeight(h.x, h.z, world.groundHeight(h.x, h.z) + 1), z: h.z, reach: 3.6, weight: 0.02, label: () => this.offer() ?? (performance.now() - this.called < 600 && this.want === h ? WAIT : null), use: () => this.call(h) }); // a hasty second press means the same thing, not the house behind the stop
    const pos = ctx.player.position; for (const k of ['x', 'y', 'z'] as const) Object.defineProperty(this.here, k, { get: () => pos[k] }); interact.add(this.here, true);
    this.marks = halts.map((h, i) => ({ id: `stop:${i}`, kind: 'shuttle', at: { x: h.x, y: world.groundHeight(h.x, h.z) + 3, z: h.z }, name: T(`Shuttle stop, ${h.name.en}`, `校车站·${h.name.zh}`) }));
    const { eyes, foot } = this, traffic = props.traffic; if (crowd?.around) eyes.around = (x, y, z, r, out) => crowd.around!(x, y, z, r, out); eyes.visitor = () => { if (this.aboard) return null; const p = ctx.player; foot.x = p.position.x; foot.z = p.position.z; foot.vx = p.velocity.x; foot.vz = p.velocity.z; return foot; };
    if (traffic) { eyes.cars = () => traffic.list; eyes.wave = (o) => { const a = o as Auto; if (this.seen(a.x, a.y, a.z, 3.4)) return false; a.on = false; a.y = -999; a.wait = 4; return true; }; if (traffic.lanes) eyes.yields = (o) => { const a = o as Auto, l = traffic.lanes![a.lane]; return !!l && !l.kind && !a.go && (l.rule === 1 || (l.rule === 2 && (G.uEmTime.value + l.group * 30) % 60 > 25)); };
      const X = traffic.crossings, cab = { x: 0, y: 0, z: 0 }; if (X) eyes.crossing = (c, room) => { // he lets people cross like everybody else on the street, and they see him come
        const r = c.route, f = this.f, sx = Math.sin(f.yaw), sz = -Math.cos(f.yaw), l = BUS.base + 0.4; if (this.oversOf !== X.list[0] || this.oversAt !== r) { this.oversOf = X.list[0]; this.oversAt = r; this.overs = X.along(r.round, 2, null, r.step); }
        cab.x = f.x + sx * l; cab.y = f.y + 1.9; cab.z = f.z + sz * l; return X.stand(this.overs, (s) => r.ahead(c.bumper, s), -7, c.v, BUS.half, 2 * HALF, room, cab, sx, sz);
      }; } props.setObstacles?.(this.list);
    const f = player.motor.people; player.people = (p, r) => { const a = f?.(p, r) ?? false, b = this.apart(p, r); return a || b; }; player.rig.block = (o, d, max) => this.hits(o, d, max); // nobody walks through it, and nobody looks through its wall
    events.on('player:teleport', (e) => { if (this.own || this.phase === 'away') return; const s = this.stop ?? this.want; if (this.aboard) return; if (!s || Math.hypot(s.x - e.x, s.z - e.z) > 40) this.hide(); });
  }
  /** For the ear: everything that passes on the streets, this one too unless one sits in it ('shuttle:drive' tells that). */
  get heard(): readonly Passing[] { const l = this.deps.props?.traffic?.list as readonly unknown[] | undefined, n = l?.length ?? 0, h = this.sounds; if (h.length !== n + 1 || h[0] !== (l?.[0] ?? this.sound)) { h.length = 0; for (let i = 0; i < n; i++) h.push(l![i] as Passing); h.push(this.sound); } const o = this.sound, f = this.f; o.on = this.phase !== 'away' && !this.within; o.x = f.x + Math.sin(f.yaw) * MID; o.z = f.z - Math.cos(f.yaw) * MID; o.v = this.coach?.v ?? 0; return h; }
  get visible(): boolean { return this.phase !== 'away'; }
  /** The eyes and ears go into the cabin, or out of it. */
  private hear(): void { const on = this.aboard && !this.outside; if (on !== this.within) { this.within = on; this.ctx.events.emit('shuttle:drive', { on }); } }

  // ---- at the stop ---------------------------------------------------------------------------------------------------------------
  private get ready(): boolean { return this.phase === 'here' && !this.aboard && !this.shut && this.lone < 99 && this.coach!.door > 0.25; }
  /** On the side of the doors, near the front one or at the sign, which stands some way off at Woodruff Circle. */
  private atDoor(h: Halt): boolean { const p = this.ctx.player.position, q = this.v.copy(p).applyMatrix4(this.inv); return q.x < -0.8 && (Math.hypot(q.x + WALL, q.z - FRONT) < 7 || Math.hypot(h.x - p.x, h.z - p.z) < 4.5); }
  private offer(): Text | null { return !this.aboard && !this.want && (this.phase === 'away' || this.phase === 'going') ? WAIT : null; }
  private called = -1e9; private call(h: Halt): void { if (!this.offer()) return; this.want = h; this.called = performance.now(); if (this.phase === 'away' || !this.inSight()) this.summon(h); this.tell(); this.deps.interact.refresh(); }
  /** It comes from where nobody sees it appear, but not from the end of the world. */
  private summon(h: Halt): void {
    const { route } = h, p = this.ctx.camera.position, a = this.at; let best = h.s - 330, b = -1; for (let d = 140; d <= 330; d += 13) {
      const s = h.s - d; route.body(s, a); const y = this.ctx.world.groundHeight(a.x, a.z), l = Math.hypot(a.x - p.x, a.z - p.z); let crowded = false; for (const o of this.eyes.cars?.() ?? []) if (o.on && Math.hypot(o.x - a.x, o.z - a.z) < 15) crowded = true; if (crowded) continue; const good = l > 40 && !this.seen(a.x, y, a.z) ? 2 : l > 200 ? 1 : 0; if (good > b) { b = good; best = s; } if (good === 2) break;
    } this.appear(h, best, Math.min(7, route.speed(best)));
  }
  /** Puts it on the street with everybody in it. */
  private appear(h: Halt, s: number, v: number): void {
    const { route } = h, c = this.coach = new Coach(route), d = this.driver = new Driver(c, this.eyes); c.put(s, v); c.door = 0; d.begin(); d.halt = s + route.mod(h.s - s); this.stop = h; this.phase = 'coming'; this.acc = this.stood = this.rest = this.lone = 0; this.shut = this.leaving = this.asked = this.open = false; const b = this.bus!; b.setDoors(0); b.setLights(true); b.object.visible = true; c.show(1, this.f); this.draw(); this.board(); this.deps.interact.add(this.entry, true);
  }
  /** The visitor does not want to wait: a cut, and there it is with open doors. Whoever waited in the road finds himself in front of them. */
  private arriveNow(h: Halt): void {
    if (this.phase === 'away' || this.coach?.route !== h.route) this.appear(h, h.s, 0); const c = this.coach!, d = this.driver!; c.put(h.s, 0); d.begin(); d.halt = h.s; this.stop = h; this.stand(); c.door = 1; this.open = true; this.stood = 2; this.acc = 0; c.show(1, this.f); this.draw();
    const p = this.ctx.player.position, q = this.v.copy(p).applyMatrix4(this.inv), to = q.x > -WALL - 0.3 && Math.abs(q.z - MID) < 7 ? this.kerb(FRONT) : p; this.own = true; try { this.deps.player.teleport(to.x, to.z); } finally { this.own = false; } this.tell();
  }
  private stand(): void { this.phase = 'here'; this.stood = this.rest = this.lone = 0; this.shut = false; this.tell(); this.deps.interact.refresh(); }
  private depart(): void { this.phase = 'going'; this.stop = null; this.want = null; this.asked = false; this.driver!.halt = null; this.tell(); }
  private hide(): void {
    if (this.phase === 'away') return; this.phase = 'away'; this.ran = false; this.stop = this.want = null; this.coach = null; this.driver = null; this.walking = this.leaving = this.asked = false; this.bus!.object.visible = false; for (const o of this.list) o.x = 1e9; this.crew?.leave(); this.crew = null; this.todo.length = 0; this.taken.clear(); this.deps.interact.remove(this.entry); this.tell();
  }
  /** A driver, and those who were in it already: as many as sit in any other shuttle at this hour, at least three. The seat with the best view stays free, and so do those before it. */
  private board(): void {
    const { crowd, props } = this.deps, l = this.bus!.cushions; if (!crowd?.passenger || !crowd.sim || !l || this.crew) return; const cast = crowd as Casting, { rnd } = cast.sim, { env, quality } = this.ctx, [x, , z] = l[this.windows[0]], free = new Set<number>(); l.forEach((s, i) => { if (Math.abs(s[0] - x) < 0.6 && s[2] < z + 0.1 && s[2] > z - 1.8) free.add(i); });
    this.crew = new Crew('shuttle', cast, l, SHUTTLE); this.todo = [[-1, -1], ...seating(l, Math.max(3, Math.round(places(quality.tier) * crowded(props?.traffic?.busy ?? 0.6, env.hour, rnd))), rnd, free)]; this.carry(0); this.fill();
  }
  /** Until everybody has got in, or nobody is left who could. */
  private fill(): void { const c = this.crew, t = this.todo; while (c && t.length) { const [k, mate] = t[0]; if (k < 0 ? !c.drive(true) : !c.sit(k, mate)) return; if (k >= 0) this.taken.add(k); t.shift(); } }
  /** They go where the vehicle goes. After the crowd has been updated, like all who sit on something that moves. */
  private carry(dt: number): void {
    const c = this.crew, e = this.cabin?.matrixWorld.elements, m = this.rows; if (!c || !e) return; for (let i = 0; i < 12; i++) m[i] = e[(i >> 2) + (i & 3) * 4]; c.place(m, 0, this.bus!.steered[0].rotation.y * 15, this.f.steer); c.live(dt);
  }

  // ---- getting on, sitting, getting off ------------------------------------------------------------------------------------------
  /** From wherever he stands he goes to the front door first; a key of his own ends that. */
  private walkUp(): void { if (!this.ready) return; const d = this.inWorld(OUT + 0.15, 0, FRONT, this.w), p = this.ctx.player.position; if (Math.hypot(d.x - p.x, d.z - p.z) < 0.9) { this.enter(); return; } this.deps.player.autopilot = [d.clone()]; this.walking = true; }
  private enter(): void {
    const { player, interact } = this.deps, { rig } = player, me = this.me, p = this.ctx.player.position, i = this.windows.find((k) => !this.taken.has(k)) ?? 0; this.walking = false; this.aboard = true; this.outside = false; this.asked = this.leaving = false; this.mix = 0; this.reach = rig.reach; this.kx = this.ky = 1; me.seat = i; player.ride(this); rig.reach = 0; interact.only = this.exit; interact.refresh(); this.want = null;
    if (player.calm) { this.settle(i); this.cut = true; rig.yaw = wrap(this.f.yaw + this.window(i)); rig.pitch = -0.05; }
    else { const e = this.v.set(p.x, p.y + STAND, p.z).applyMatrix4(this.inv); me.put(e.x, e.y, e.z); me.go([-WALL - 0.1, SILL + STAND, FRONT, -0.4, FLOOR + STAND, FRONT - 0.05, 0, FLOOR + STAND, FRONT - 0.8, ...this.aisle(i), ...this.place(i)], () => this.settle(i)); this.lookFrom(i, 1.2); }
    this.hear(); this.tell();
  }
  private settle(i: number): void { const p = this.place(i), me = this.me; me.put(p[0], p[1], p[2]); me.seat = i; me.sits = true; }
  /** The eyes of somebody on this seat, a hand's breadth further from the glass than the model says. */
  private place(i: number): number[] { const e = this.bus!.seats[i].eye; return [e.x - Math.sign(e.x) * 0.05, e.y, e.z]; }
  private aisle(i: number): number[] { const z = this.bus!.seats[i].eye.z, o = z < 1.1 && this.me.eye.z > 1.1 ? [0, FLOOR + STAND, 1.3, 0, DECK + STAND, 0.8] : z > 1.1 && this.me.eye.z < 1.1 ? [0, DECK + STAND, 0.8, 0, FLOOR + STAND, 1.35] : []; return z < -1.5 ? [...o, 0, DECK + STAND, z + 0.5] : [...o, 0, floorAt(z) + STAND, z + 0.05]; }
  /** Radians from straight ahead: half ahead, half out of the window beside him. */
  private window(i: number): number { const x = this.bus!.seats[i].eye.x; return x > 0.5 ? -0.75 : x < -0.5 ? 0.75 : 0; }
  /** His eyes go ahead to the window he will sit at. */
  private lookFrom(i: number, seconds: number): void { const { player } = this.deps, me = this.me, a = this.window(i), z = this.bus!.seats[i].eye.z, t0 = this.ctx.time.now, at = new THREE.Vector3(); player.attend(() => { if (!this.aboard || this.leaving || me.seat !== i || this.outside || (!me.walks && this.ctx.time.now - t0 > seconds)) return null; return this.inWorld(-Math.sin(a) * 4, FLOOR + 1.15, z + 4 * Math.cos(a), at); }); }
  /** One seat further to the front or back, or to the other side of the aisle. */
  private move(x: number, y: number): void {
    const b = this.bus!.seats, c = b[this.me.seat]?.eye; if (!c) return; let best = -1, d = 9; for (const i of this.windows) { if (i === this.me.seat || this.taken.has(i)) continue; const e = b[i].eye, dx = e.x - c.x, dz = e.z - c.z; if (y ? dz * y < 0.3 || Math.abs(dx) > 1 : -dx * x < 0.5) continue; const l = Math.abs(dz) + 0.3 * Math.abs(dx); if (l < d) { d = l; best = i; } }
    if (best < 0) return; const me = this.me, i = best, away = Math.abs(c.x) > 0.4 && c.z > -1.5 ? [0, floorAt(c.z) + STAND, c.z + 0.05] : []; me.seat = i; if (this.deps.player.calm || this.outside) { this.settle(i); this.cut = !this.outside; if (!this.outside) this.deps.player.yaw = this.f.yaw + this.window(i); return; } me.go([...away, ...this.aisle(i), ...this.place(i)], () => this.settle(i)); this.lookFrom(i, 0.6);
  }
  private press(): void { if (!this.aboard || this.leaving) return; if (this.phase === 'here') { this.leaveSeat(); return; } if (this.asked) { this.skip(); return; } this.ask(); }
  private ask(): void { const c = this.coach!, n = this.next(); if (!n) return; this.asked = true; this.stop = n; this.driver!.halt = c.s + c.route.mod(n.s - c.s); this.tell(); this.deps.interact.refresh(); }
  /** The next stop it can still make without throwing anybody off his seat. */
  private next(): Halt | null { const c = this.coach!, r = c.route, m = c.stopping + 9; let best: Halt | null = null, d = 1e9; for (const h of this.halts) { if (h.route !== r) continue; const l = r.mod(h.s - c.s - m); if (l < d) { d = l; best = h; } } return best; }
  /** A cut to the pavement at that stop; the shuttle stands beside him and closes its doors. */
  private skip(): void { const h = this.stop!, c = this.coach!, { player } = this.deps; this.own = true; try { c.put(h.s, 0); this.driver!.begin(); this.driver!.halt = h.s; c.door = 1; this.open = true; this.acc = 0; c.show(1, this.f); this.draw(); const w = this.kerb(FRONT); player.teleport(w.x, w.z, this.f.yaw / DEG); } finally { this.own = false; } this.stand(); this.stood = 2; this.lone = 99; this.stop = h; }
  /** The free place on the pavement in front of a door. */
  private kerb(z: number): THREE.Vector3 { const w = this.ctx.world, q = this.w; for (const [dx, dz] of [[0, 0], [0, -0.5], [0, 0.5], [-0.35, 0], [-0.35, -0.7], [-0.35, 0.7]]) { this.inWorld(OUT + dx, 0, z + dz, q); q.y = w.floorHeight(q.x, q.z, this.f.y + 0.9); const x = q.x, k = q.z; w.resolveCapsule(q, RADIUS, HEIGHT); if (Math.hypot(q.x - x, q.z - k) < 0.12) break; } return q; }
  private leaveSeat(): void {
    if (this.leaving) return; const { player } = this.deps, me = this.me, c = this.bus!.seats[me.seat]?.eye ?? me.eye, z = Math.abs(me.eye.z - BACK) < Math.abs(me.eye.z - FRONT) ? BACK : FRONT, q = this.v.copy(this.kerb(z)).applyMatrix4(this.inv), ground = q.y + STAND; this.leaving = true; this.mix = 0; if (player.calm) { this.stepOut(z); return; }
    const from = me.eye.z, away = me.sits && Math.abs(c.x) > 0.4 && c.z > -1.5 ? [0, floorAt(c.z) + STAND, c.z + 0.05] : [], step = from < 1.1 ? [0, DECK + STAND, 0.8, 0, FLOOR + STAND, 1.35] : []; me.go([...away, ...step, 0, FLOOR + STAND, z, -0.6, FLOOR + STAND, z, -WALL - 0.05, SILL + STAND - 0.05, z, q.x, ground, q.z], () => this.stepOut(z));
    const at = new THREE.Vector3(); player.attend(() => (!this.aboard || this.outside ? null : me.eye.x < -0.75 ? this.inWorld(-2.6, STAND, z + 6, at) : this.inWorld(-4, 1.5, z + 0.8, at))); // to the door, and then along the pavement
  }
  /** On his own feet again. */
  private stepOut(z: number): void { const { player } = this.deps, w = this.kerb(z), x = w.x, y = w.y, k = w.z; this.part(); this.lone = 99; this.leaving = false; player.dismount(x, y, k, this.f.yaw); if (player.calm) { player.yaw = this.f.yaw; player.pitch = -0.06; } else if (!this.outside) player.attend(null); this.outside = false; }
  /** The visitor is no longer its business. */
  private part(): void { const { player, interact } = this.deps; this.aboard = false; this.me.put(0, 0, 0); this.me.seat = -1; this.me.sits = false; player.rig.reach = this.outside ? Math.max(0.45, this.reach) : this.reach; interact.only = null; interact.refresh(); if (this.subject) { this.subject.tilt = undefined; this.subject = null; } this.hear(); this.tell(); }
  /** Through the map he is somewhere else at once: nobody is left to see it. */
  leave(): void { if (!this.aboard) return; this.part(); this.outside = false; this.leaving = false; if (!this.own) this.hide(); }
  quit(): boolean { if (this.aboard) { if (this.phase === 'here') this.leaveSeat(); else if (!this.asked) this.ask(); return true; } if (!this.want) return false; this.want = null; this.walking = false; if (this.phase === 'coming') { this.phase = 'going'; this.stop = null; if (this.driver) this.driver.halt = null; } else if (this.phase === 'here') this.shut = true; this.tell(); return true; }

  // ---- carrying him (Mount) ------------------------------------------------------------------------------------------------------
  get shot(): Shot { return this.outside ? this.far : SEATED; }
  /** From inside a little more than the cabin, so that no drop ends in front of a seat. */ private hulls: [Hull, Hull] = [{ at: this.cab, mid: [0, 1.7, MID], half: [1.36, 1.55, 5.5], dry: false }, { at: this.cab, mid: [0, 1.65, MID], half: [1.5, 1.8, 5.65], dry: true }]; get hull(): Hull { return this.hulls[this.outside ? 0 : 1]; }
  mode(): PlayerState['mode'] { return this.me.sits ? 'sit' : 'walk'; }
  pace(): number { return this.me.v; }
  view(): boolean { if (this.leaving) return true; this.outside = !this.outside; this.cut = true; this.hear(); return true; }
  drive(dt: number, input: Input, s: Subject): void {
    const { rig } = this.deps.player, me = this.me, f = this.f, yaw = f.yaw, p = this.ctx.player; this.subject = s; this.run(dt); this.ran = true; if (!this.outside) rig.yaw = wrap(rig.yaw + wrap(f.yaw - yaw)); // the view turns with the cabin
    const x = Math.abs(input.moveX) > 0.5 ? Math.sign(input.moveX) : 0, y = Math.abs(input.moveY) > 0.5 ? Math.sign(input.moveY) : 0; if ((x !== this.kx || y !== this.ky) && (x || y) && me.sits && !this.leaving) this.move(y ? 0 : x, y); this.kx = x; this.ky = y;
    me.step(dt); if (!this.aboard) return; const sx = Math.sin(f.yaw), sz = -Math.cos(f.yaw), v = this.coach!.v, e = me.eye; this.inWorld(e.x, e.x < -WALL ? e.y - STAND : floorAt(e.z), e.z, p.position); p.velocity.set(sx * v, 0, sz * v); p.grounded = true; const body = wrap(f.yaw + (me.sits ? this.bus!.seats[me.seat].heading * DEG : me.dir)); p.heading = ((body / DEG) % 360 + 360) % 360;
    s.vx = p.velocity.x; s.vz = p.velocity.z; s.vy = 0; s.grounded = true; s.roll = 0; this.mix = damp(this.mix, 1, 3, dt);
    if (this.outside) { const k = this.leaving ? smooth(0.25, 1, me.done) : 0; s.x = f.x + sx * MID; s.z = f.z + sz * MID; s.y = f.y + Math.sin(f.pitch) * MID; s.x += (p.position.x - s.x) * k; s.y += (p.position.y - s.y) * k; s.z += (p.position.z - s.z) * k; s.speed = v; s.course = f.yaw; s.rise = Math.sin(f.pitch) * v; s.tilt = undefined; const h = this.far; h.dist = 12.8 - 9 * k; h.up = 2.9 - 1.4 * k; }
    else { const w = this.inWorld(e.x, e.y, e.z, this.w); s.x = w.x; s.z = w.z; s.y = w.y - STAND; s.speed = me.v; s.course = rig.yaw; s.rise = 0; s.tilt = this.p.identity().slerp(this.tilt, this.mix); }
    if (this.cut) { this.cut = false; rig.reach = this.outside ? 1 : 0; if (this.outside) rig.pitch = Math.min(rig.pitch, -0.12); const at = rig.attending; rig.snap(s, this.shot); if (at && !this.outside) rig.attend(at); this.mix = 1; }
  }
  seat(a: AvatarLike): boolean {
    const me = this.me, f = this.f, o = a.object3D, s = me.sits ? this.bus!.seats[me.seat] : null; let yaw = f.yaw + me.dir; if (s) { const h = s.heading * DEG; this.inWorld(s.eye.x + 0.1 * Math.sin(h), s.eye.y - CUSHION, s.eye.z - 0.1 * Math.cos(h), o.position); yaw = f.yaw + h; } else o.position.copy(this.ctx.player.position);
    o.quaternion.copy(this.tilt).multiply(this.q.setFromAxisAngle(UP, Math.PI - yaw)); o.updateMatrixWorld(); return true;
  }

  // ---- on the road ----------------------------------------------------------------------------------------------------------------
  update(dt: number): void {
    if (this.phase === 'away') return; if (!this.ran) this.run(dt); this.ran = false; this.carry(dt);
    const n = this.driver!.claim(this.list); for (let i = n; i < this.list.length; i++) this.list[i].x = 1e9; if (this.walking) { const { player } = this.deps, p = this.ctx.player.position, d = this.inWorld(OUT + 0.15, 0, FRONT, this.w); if (Math.hypot(d.x - p.x, d.z - p.z) < 0.55) { player.autopilot = null; if (this.ready) this.enter(); this.walking = false; } else if (!player.autopilot || !this.ready) this.walking = false; }
    if ((this.slow -= dt) > 0) return; this.slow = 0.25; this.look();
  }
  /** Four times a second. */
  private look(): void {
    const p = this.ctx.player.position, f = this.f, d = Math.hypot(f.x - p.x, f.z - p.z), w = this.want, { crew, todo, driver } = this; if (todo.length) { if (todo[0][0] < 0 || (d > 60 && !this.aboard)) this.fill(); else todo.length = 0; } // nobody gets in while somebody looks
    if (crew) { const why = driver!.why, q = this.inWorld(0, 0, FRONT + 4, this.w), near = this.phase === 'here' && !this.me.sits && (this.aboard || Math.hypot(q.x - p.x, q.z - p.z) < 7); crew.heed(why === 'person' || why === 'crossing' ? whom(this.deps.crowd as Casting, q.x, q.z, this.ctx.player) : near ? p : null); } // whom he waits for, or who gets on and off for (const o of this.eyes.cars?.() ?? []) { const a = o as Auto; if (a.on && a.k.name === 'bus' && !this.seen(a.x, a.y, a.z, 6)) { a.on = false; a.y = -999; a.wait = 9; } } // no second shuttle that cannot be boarded
    const e = this.entry, q = this.inWorld(OUT + 0.4, 0, FRONT, this.w); e.x = q.x; e.y = p.y; e.z = q.z; if (this.aboard) { this.tell(); return; }
    if (w && Math.hypot(w.x - p.x, w.z - p.z) > 45) { this.quit(); return; } if (this.phase === 'going' && (d > 330 || (d > 25 && !this.inSight()))) { if (w) this.summon(w); else this.hide(); this.tell(); }
  }
  private inSight(): boolean { const { f } = this; return this.seen(f.x + Math.sin(f.yaw) * MID, f.y, f.z - Math.cos(f.yaw) * MID); }
  private run(dt: number): void { this.acc += dt; while (this.acc >= TICK - 1e-9) { this.acc -= TICK; this.tick(); } this.acc = Math.max(0, this.acc); this.coach!.show(clamp(this.acc / TICK, 0, 1), this.f); this.draw(); }
  private tick(): void {
    const c = this.coach!, d = this.driver!; d.step(this.phase !== 'here'); if (this.phase !== 'here') { const left = d.halt === null || c.v > 0 ? 99 : d.halt - c.s; if (Math.abs(left) < 1.2) this.stand(); else if (left < 9 && d.why === 'person') { if ((this.rest += TICK) > 1.5) this.stand(); } else this.rest = 0; return; } // whoever waits right in front of it gets on there
    this.stood += TICK; const open = this.stood > 0.4 && !this.shut, was = c.door; c.door = clamp(was + (open ? TICK / OPEN : -TICK / CLOSE), 0, 1); if (open !== this.open) { this.open = open; this.ctx.events.emit('shuttle:doors', { open, position: this.inWorld(-WALL, 1, FRONT, new THREE.Vector3()) }); }
    const me = this.me; if (this.aboard) { if (this.asked && c.door > 0.75 && !this.leaving) this.leaveSeat(); this.shut = !this.leaving && !this.asked && (me.sits || (me.eye.x > -0.3 && me.eye.z < FRONT - 0.6)); }
    else if (!this.shut && !this.walking) { const p = this.ctx.player.position, f = this.f, far = Math.hypot(p.x - f.x - Math.sin(f.yaw) * FRONT, p.z - f.z + Math.cos(f.yaw) * FRONT); if (this.lone >= 99) { if ((this.lone += TICK) > 100.4 && !this.near(p)) this.shut = true; } else { this.lone = far > 14 ? this.lone + TICK : 0; if (this.lone > 5 || this.stood > PATIENCE) this.shut = true; } }
    if (this.shut && c.door === 0) { if ((this.rest += TICK) > 0.5 && (!this.aboard || me.sits)) this.depart(); } else this.rest = 0;
  }
  /** Still in the doorway. */
  private near(p: THREE.Vector3): boolean { const q = this.v.copy(p).applyMatrix4(this.inv); return q.x > -1.7 && q.x < 0 && q.z > 1.5 && q.z < 7.6; }

  private draw(): void {
    const b = this.bus!, f = this.f, o = b.object, c = this.coach!, r = b.wheelRadius, e = this.e, q = this.q; o.position.set(f.x, f.y, f.z); o.quaternion.setFromEuler(e.set(-f.pitch, Math.PI - f.yaw, f.roll)); q.setFromEuler(e.set(-f.nod, 0, f.sway)); this.tilt.copy(o.quaternion).multiply(q); // still with the direction in it: it comes out below
    const v = this.v; if (this.cabin) { v.set(0, 0, MID).sub(HUB).applyQuaternion(q).add(HUB); this.cabin.position.set(v.x, v.y + f.heave, v.z); this.cabin.quaternion.copy(q).multiply(this.p.setFromAxisAngle(UP, Math.PI)); }
    this.cab.makeRotationFromQuaternion(q); v.copy(HUB).negate().applyMatrix4(this.cab).add(HUB); this.cab.setPosition(v.x, v.y + f.heave, v.z); this.cab.premultiply(this.m.compose(o.position, o.quaternion, ONE)); this.inv.copy(this.cab).invert(); this.tilt.multiply(this.p.setFromAxisAngle(UP, f.yaw - Math.PI));
    const turn = (f.gone / r) % (Math.PI * 2); for (let i = 0; i < b.wheels.length; i++) { b.wheels[i].rotation.x = turn; const at = b.wheels[i].parent; if (at) at.position.y = r + (i === 0 || i === 3 ? f.twist : -f.twist); }
    const a = -f.steer, t = Math.tan(a) / BUS.base; b.steered[0].rotation.y = Math.atan((BUS.base * t) / (1 - BUS.track * t)); b.steered[1].rotation.y = Math.atan((BUS.base * t) / (1 + BUS.track * t)); // the inner wheel turns more
    b.setDoors(c.door); if (c.braking !== this.brake) { this.brake = c.braking; b.setBrake?.(this.brake); } if (b.setTurn) { const side = this.blink(); if (side !== this.side) { this.side = side; b.setTurn(side); } } o.updateMatrixWorld(true);
  }
  /** The lamp at the corner it will turn to, and at the kerb before and at a stop. */
  private blink(): number { const c = this.coach!, r = c.route, a = this.at, d = this.driver!; if (this.phase === 'here') return this.shut ? -1 : 1; if (d.halt !== null && d.halt - c.s < 30 && d.halt > c.s - 1) return 1; r.at(c.s, a); const x = a.tx, z = a.tz; r.at(c.s + 6 + 2.6 * c.v, a); const t = Math.atan2(x * a.tz - z * a.tx, x * a.tx + z * a.tz); return Math.abs(t) > (this.side ? 0.18 : 0.5) ? Math.sign(t) : 0; }
  /** A point of the cabin in the world. */
  private inWorld(x: number, y: number, z: number, out: THREE.Vector3): THREE.Vector3 { return out.set(x, y, z).applyMatrix4(this.cab); }

  // ---- in the way of others ---------------------------------------------------------------------------------------------------------
  /** Something of this size, at this place on the street, may be in the picture. */
  private seen(x: number, y: number, z: number, r = 6): boolean {
    const cam = this.ctx.camera, o = cam.position, d = this.v.set(x - o.x, y + 2.4 - o.y, z - o.z), l = d.length(); if (l > 340) return false; this.planes.setFromProjectionMatrix(this.m.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse)); this.ball.center.set(x, y + 1.5, z); this.ball.radius = r; if (!this.planes.intersectsSphere(this.ball)) return false; if (l < 20) return true;
    const h = this.ctx.world.raycast(o, d.divideScalar(l), l - 6, true); return !h || h.surface === 'wood';
  }
  /** Moves a point out of the body of the vehicle. */
  private apart(p: THREE.Vector3, r: number): boolean {
    if (this.phase === 'away' || this.aboard) return false; const f = this.f, dx = p.x - f.x, dz = p.z - f.z; if (Math.abs(dx) + Math.abs(dz) > 14 || Math.abs(p.y - f.y) > 2.6) return false; const s = Math.sin(f.yaw), k = -Math.cos(f.yaw), a = dx * s + dz * k - MID, l = dz * s - dx * k, h = BUS.base / 2 + (BUS.front + BUS.rear) / 2 + r, w = BUS.half + r; if (Math.abs(a) >= h || Math.abs(l) >= w) return false;
    if (w - Math.abs(l) < h - Math.abs(a)) { const m = (l < 0 ? -w : w) - l; p.x += -k * m; p.z += s * m; } else { const m = (a < 0 ? -h : h) - a; p.x += s * m; p.z += k * m; } return true;
  }
  /** Metres along a ray to its walls; 99 when it is not in the way. */
  private hits(o: THREE.Vector3, d: THREE.Vector3, max: number): number {
    if (this.phase === 'away' || this.aboard) return 99; const f = this.f, dx = o.x - f.x, dz = o.z - f.z; if (Math.abs(dx) + Math.abs(dz) > 14 + max) return 99; const s = Math.sin(f.yaw), k = -Math.cos(f.yaw), h = BUS.base / 2 + (BUS.front + BUS.rear) / 2; let t0 = 0, t1 = max;
    for (let i = 0; i < 3; i++) { const c = i === 0 ? dx * s + dz * k - MID : i === 1 ? dz * s - dx * k : o.y - f.y - 1.8, v = i === 0 ? d.x * s + d.z * k : i === 1 ? d.z * s - d.x * k : d.y, r = i === 0 ? h : i === 1 ? BUS.half : 1.6; if (Math.abs(v) < 1e-6) { if (Math.abs(c) > r) return 99; continue; } const a = (-r - c) / v, b = (r - c) / v; t0 = Math.max(t0, Math.min(a, b)); t1 = Math.min(t1, Math.max(a, b)); if (t0 > t1) return 99; }
    return t0 > 0 ? t0 : 99;
  }

  // ---- for the interface ----------------------------------------------------------------------------------------------------------
  private tell(): void { const a = this.aboard; if (!a) { this.act = this.want && this.phase !== 'here' ? COMING : null; return; } if (this.leaving) { this.act = null; return; } const h = this.asked ? this.stop : this.next(); this.act = h ? this.text(h) : null; }
  private text(h: Halt): Activity { const a = this.asked, id = `${a}${h.name.en}`; let t = this.texts.get(id); if (!t) { t = { id: 'shuttle', hints: KEYS, value: T(`${a ? 'Stopping at' : 'Next stop:'} ${h.name.en}`, `${a ? '即将停靠：' : '下一站：'}${h.name.zh}`) }; this.texts.set(id, t); } return t; }
  activity(): ReturnType<Play['activity']> { return this.act; }
  markers(): readonly Marker[] { return this.marks; }
}
const ONE = new THREE.Vector3(1, 1, 1);
