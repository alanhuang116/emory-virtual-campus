import * as THREE from 'three';
import type { GameContext, GameSystem } from '../core/types.ts';
import type { Shot, Subject } from '../player/camera.ts';
import { attitude, Cycle, type Ride } from '../player/cycle.ts';
import type { Action, Input } from '../player/input.ts';
import { clamp, damp, HEIGHT, RADIUS, smooth, TICK, wrap } from '../player/motor.ts';
import type { AvatarLike, Hull, Mount, PlayerSystem } from '../player/player.ts';
import type { Text } from '../ui/host.ts';
import type { Bicycle, Marker, Play, PropSpots, Stage, Usable } from './contracts.ts';
import type { InteractSystem } from './interact.ts';
import type { Pastime } from './play.ts';

const T = (en: string, zh: string): Text => ({ en, zh }), DEG = Math.PI / 180;
const RIDE = T('Ride', '骑车'), OFF = T('Get off', '下车'), LEFT = T('Your bicycle', '你停的自行车');
const HINTS: NonNullable<ReturnType<Play['activity']>> = { id: 'bike', hints: [{ key: 'Shift', text: T('Faster', '加速') }, { key: 'S', text: T('Brake', '刹车') }, { key: 'Space', text: T('Hop', '跳起') }, { key: 'B', text: T('Bell', '按铃') }, { key: 'E', text: T('Get off', '下车') }] };
/** Turns of the rear wheel for one of the cranks. */
const GEARS = [1.35, 1.9, 2.6, 3.3], /** The cranks of the parked model. */ REST = -62 * DEG;
/** Leaning on its stand; beyond so many metres a bicycle goes back to its rack when nobody looks; so many may be out at once. */
const PROP = -0.05, HOME = 120, MOST = 3;

type Slot = ReturnType<PropSpots['bikes']>[number];
interface Rack { slot: Slot; use: Usable; out: Machine | null }
export interface BikeDeps {
  player: PlayerSystem; interact: InteractSystem;
  props?: Partial<Pick<PropSpots, 'bikes' | 'bicycle'>> & { release?(o: THREE.Object3D): void; traffic?: { push?(p: THREE.Vector3, r: number): boolean } };
  /** `around`: people near a point, four numbers each: x, z, vx, vz. */ crowd?: Partial<Pick<Stage, 'noticed'>> & { around?(x: number, y: number, z: number, r: number, out: Float32Array): number };
}

/** One bicycle that is out of its rack: the model, and how its parts turn. */
class Machine {
  readonly at = attitude(); crank = REST; use: Usable | null = null; still = false; /** What the rider's body needs, in the bicycle's own frame. */ readonly fit; readonly now = { crank: REST, lean: 0, steer: 0, coasting: true };
  private goal = NaN; private rate = 0; private gear = 0; private hub = new THREE.Matrix4(); private rest: THREE.Vector3[]; private lit = false;
  constructor(readonly m: Bicycle & { setStand?(down: boolean): void; setLights?(on: boolean): void }, readonly rack: Rack) {
    const o = m.object; o.position.set(0, 0, 0); o.rotation.set(0, 0, 0, 'YXZ'); m.steering.rotation.y = 0; o.updateMatrixWorld(true); this.hub.copy(m.steering.matrixWorld); const inv = this.hub.clone().invert(); this.rest = m.bars.map((b) => b.clone().applyMatrix4(inv));
    this.fit = { seat: m.seat, bars: [m.bars[0].clone(), m.bars[1].clone()] as [THREE.Vector3, THREE.Vector3], crank: m.crank, crankLength: m.crankLength, stance: m.stance };
  }
  /** Feet and chain: a cadence that suits the speed; when he coasts the pedals come level and stay there. */
  spin(v: number, pedalling: boolean, dt: number): void {
    const wheel = v / this.m.wheelRadius; this.now.coasting = !pedalling;
    if (pedalling) { const c = wheel / GEARS[this.gear]; if (c > 8.6 && this.gear < 3) this.gear++; else if (c < 5 && this.gear) this.gear--; this.rate = damp(this.rate, Math.max(1.4, wheel / GEARS[this.gear]), 9, dt); this.crank += this.rate * dt; this.goal = NaN; }
    else if (v > -0.05) { if (Number.isNaN(this.goal)) this.goal = Math.ceil(this.crank / Math.PI - 0.12) * Math.PI; const d = this.goal - this.crank; this.crank += Math.sign(d) * Math.min(Math.abs(d) * (1 - Math.exp(-7 * dt)), Math.max(this.rate, 3.2) * dt); }
  }
  draw(): void {
    const { m, at, rest, fit, now } = this, o = m.object, turn = -at.steer, c = Math.cos(turn), s = Math.sin(turn); o.position.set(at.x, at.y, at.z); o.rotation.set(-at.pitch, Math.PI - at.yaw, at.lean, 'YXZ');
    m.wheels[0].rotation.x = m.wheels[1].rotation.x = (at.gone / m.wheelRadius) % (Math.PI * 2); m.steering.rotation.y = turn; m.cranks.rotation.x = this.crank; for (let i = 0; i < 2; i++) m.pedals[i].rotation.x = 0.25 + 0.17 * Math.cos(this.crank + (i ? 0 : Math.PI) - 2.5) - this.crank; // as the shoes stand
    for (let i = 0; i < 2; i++) { const g = rest[i]; fit.bars[i].set(g.x * c + g.z * s, g.y, g.z * c - g.x * s).applyMatrix4(this.hub); } now.crank = this.crank; now.lean = at.lean; now.steer = at.steer; o.updateMatrixWorld(true);
  }
  lights(on: boolean): void { if (on !== this.lit) { this.lit = on; this.m.setLights?.(on); } }
}

/**
 * Bicycles from the racks of the campus: take one with E, ride, leave it anywhere. The ride itself is `Cycle`; this file gives it the visitor's hands, minds the
 * people on the way, moves the model and the body on it, and puts bicycles back where they belong when nobody looks.
 */
export class BikeSystem implements GameSystem, Mount, Pastime {
  readonly name = 'bike'; readonly shot: Shot = { dist: 3.6, up: 1.34, eye: 1.64, side: 0.3, lead: 0.5, fov: 0, follow: 1.7, down: -0.13 }; private ctx!: GameContext; private racks: Rack[] = []; private out: Machine[] = [];
  private cur: Machine | null = null; /** @internal for the tests */ cycle: Cycle | null = null; private wish: Ride = { steer: 0, pedal: 0, hard: false, brake: 0, limit: 99, round: 0, shove: 0 }; private acc = 0; private yaw = 0; private leaving = false; private folk = new Float32Array(4 * 24);
  /** Walking it out of the rack: which way, metres and seconds left. */ private roll = { dir: 0, left: 0, t: 0 }; private side = 0; private rang = -9; private squeal = false; private wait = 0; private near: Rack[] = []; private marks: readonly Marker[] = []; private o = new THREE.Vector3(); private d = new THREE.Vector3(); private e = { x: 0, z: 0 };
  /** While riding the prompt is about nothing else. */ private readonly off: Usable = { x: 0, y: 0, z: 0, reach: 9, label: () => (this.cur ? OFF : null), use: () => this.getOff() };

  constructor(private deps: BikeDeps) {}
  async init(ctx: GameContext): Promise<void> {
    this.ctx = ctx; const { player, interact, props } = this.deps; if (!props?.bicycle) return;
    for (const slot of props.bikes?.() ?? []) { const r: Rack = { slot, out: null, use: { x: slot.x, y: slot.y, z: slot.z, reach: 1.9, weight: 0.05, label: () => (r.out || !this.reachable(slot) ? null : RIDE), use: () => this.take(r) } }; this.racks.push(r); interact.add(r.use); }
    const f = player.motor.people; player.people = (p, r) => { const a = f?.(p, r) ?? false, b = this.apart(p, r); return a || b; }; // nobody walks through a bicycle either
  }
  /** Nobody takes a bicycle through a wall. Looked at three times a second for the one in question. */
  private reachable(s: { x: number; y: number; z: number }): boolean {
    const { now } = this.ctx.time, c = this.seenBy; if (c.of === s && now - c.t < 0.3 && now >= c.t) return c.ok; const p = this.ctx.player.position, d = this.d.set(s.x - p.x, s.y + 1 - p.y - 1.2, s.z - p.z), l = d.length(); c.of = s; c.t = now; const h = l > 0.05 ? this.ctx.world.raycast(this.o.set(p.x, p.y + 1.2, p.z), d.divideScalar(l), l) : null; return (c.ok = !h || h.surface === 'wood');
  }
  private seenBy: { of: unknown; t: number; ok: boolean } = { of: null, t: 0, ok: true };
  get riding(): boolean { return !!this.cur; }
  /** Metres per second, for the sound of the freewheel and the wind. */ get speed(): number { return this.cycle?.v ?? 0; } get pedalling(): boolean { return this.cycle?.pedalling ?? false; }

  // ---- getting on and off --------------------------------------------------------------------------------------------------------
  private take(r: Rack): void {
    if (this.cur || r.out) return; const { props } = this.deps, s = r.slot; if (this.out.length >= MOST) this.home(this.out.reduce((a, b) => (this.far(a) > this.far(b) ? a : b)));
    const m = new Machine(props!.bicycle!(s.colour), r), a = m.at; a.x = s.x; a.y = s.y; a.z = s.z; a.yaw = wrap(s.heading * DEG); s.take(); r.out = m; this.out.push(m); this.ctx.scene.add(m.m.object); this.mount(m, true);
  }
  private mount(m: Machine, racked: boolean): void {
    const { player, interact, props } = this.deps, a = m.at, { world, env, events } = this.ctx, c = this.cycle = new Cycle(world, env, m.m.wheelbase, m.m.wheelRadius); if (m.use) { interact.remove(m.use); m.use = null; } this.cur = m; this.leaving = false; this.acc = 0; this.side = 0; this.squeal = false; m.still = false; m.m.setStand?.(false);
    c.bounds = player.bounds; c.folk = this.folk; c.push = props?.traffic?.push ? (p, r) => props.traffic!.push!(p, r) : null; c.onEdge = () => player.edge(); c.onBump = (strength) => { events.emit('ride:bump', { strength, position: this.ctx.player.position }); player.rig.land(1 + 3.5 * strength); this.input?.rumble(strength * 0.7, strength, 70); };
    c.place(a.x, a.z, a.yaw, a.y, racked ? 2.2 : 0, a.lean); this.yaw = a.yaw; this.roll.dir = 0; if (racked) this.plan(a.yaw); interact.only = this.off; player.ride(this); this.tell('ride:on'); this.mark();
    const t0 = this.ctx.time.now, at = { x: 0, y: 0, z: 0 }; if (Math.abs(wrap(a.yaw - player.yaw)) > 0.6 && !player.firstPerson) player.attend(() => { if (this.cur !== m || this.ctx.time.now - t0 > 1.8) return null; at.x = a.x + Math.sin(a.yaw) * 30; at.y = a.y - 1; at.z = a.z - Math.cos(a.yaw) * 30; return at; }); else if (player.firstPerson) player.yaw = a.yaw; // look where the bicycle looks, as on a bench
  }
  /** Out of the rack he walks it to where there is room: the way he looks if he can, otherwise backwards. */
  private plan(yaw: number): void {
    const look = Math.abs(wrap(yaw - this.deps.player.yaw)), ahead = this.room(1), back = this.room(-1), dir = ahead > 1.3 && (look < 1.7 || back < 1.3) ? 1 : back > 1.3 || back > ahead ? -1 : 1, left = Math.min(1.6, dir > 0 ? ahead : back); if (left > 0.25) { this.roll.dir = dir; this.roll.left = left; this.roll.t = 2.6; }
  }
  private room(dir: number): number {
    const m = this.cur!.at, s = Math.sin(m.yaw) * dir, c = -Math.cos(m.yaw) * dir, w = this.ctx.world, h = w.raycast(this.o.set(m.x + s * 0.85, m.y + 0.55, m.z + c * 0.85), this.d.set(s, 0, c), 2.1), l = (h ? h.distance : 2.1) - 0.35; return Math.abs(w.floorHeight(m.x + s * 2.1, m.z + c * 2.1, m.y + 0.5) - m.y) > 0.5 ? Math.min(l, 0.3) : Math.max(0, l);
  }
  /** E or G: he brakes, and gets off when it stands. */
  getOff(): void { if (this.cur) this.leaving = true; }
  quit(): boolean { if (!this.cur) return false; this.getOff(); return true; }
  private stepOff(): void {
    const m = this.cur!, a = m.at, w = this.ctx.world, q = this.o, s = Math.sin(a.yaw), c = -Math.cos(a.yaw); let x = a.x, y = a.y, z = a.z;
    for (const [side, along] of [[-0.62, -0.1], [0.62, -0.1], [-0.62, -0.8], [0.62, -0.8], [0, -1.3], [0, 1.4]]) { // to the left, as one does; elsewhere when a wall is there
      x = a.x - c * side + s * along; z = a.z + s * side + c * along; y = w.floorHeight(x, z, a.y + 0.6); q.set(x, y, z); w.resolveCapsule(q, RADIUS, HEIGHT); if (Math.abs(y - a.y) < 0.45 && Math.hypot(q.x - x, q.z - z) < 0.12) break;
    }
    this.leave(); this.deps.player.dismount(x, y, z, a.yaw);
  }
  /** It stays where it is, on its stand. */
  leave(): void {
    const m = this.cur, { interact } = this.deps; if (!m) return; const a = m.at; this.cur = null; this.cycle = null; this.leaving = false; interact.only = null; interact.refresh(); m.lights(false); m.m.setStand?.(true); m.use = { x: a.x, y: a.y, z: a.z, reach: 1.9, weight: 0.08, label: () => RIDE, use: () => this.mount(m, false) }; interact.add(m.use); this.tell('ride:off'); this.mark();
  }
  private home(m: Machine): void { const { props, interact } = this.deps, o = m.m.object; if (m === this.cur) return; if (m.use) interact.remove(m.use); this.out.splice(this.out.indexOf(m), 1); m.rack.out = null; m.rack.slot.put(); if (props?.release) props.release(o); else o.removeFromParent(); this.mark(); }
  private far(m: Machine): number { const p = this.ctx.player.position; return Math.hypot(m.at.x - p.x, m.at.z - p.z); }
  private tell(e: 'ride:on' | 'ride:off' | 'ride:bell'): void { const p = this.cur?.at ?? this.ctx.player.position; this.ctx.events.emit(e, { x: p.x, z: p.z }); }
  private mark(): void { this.marks = this.out.filter((m) => m !== this.cur).map((m) => ({ id: `left:${m.rack.slot.x.toFixed(1)},${m.rack.slot.z.toFixed(1)}`, kind: 'bike', at: { x: m.at.x, y: m.at.y + 1.6, z: m.at.z }, name: LEFT })); }

  // ---- riding --------------------------------------------------------------------------------------------------------------------
  private input: Input | null = null;
  action(a: Action): void {
    const c = this.cycle; if (!c) return; if (a === 'jump') { if (!this.leaving && !this.roll.dir) c.hop(); }
    else if (a === 'bell') { const { now } = this.ctx.time; if (now - this.rang < 0.3) return; this.rang = now; this.tell('ride:bell'); const p = this.cur!.at; this.deps.crowd?.noticed?.('bell', { x: p.x, y: p.y + 1, z: p.z }); }
  }
  pace(): number { const v = this.cycle?.v ?? 0; return this.roll.dir || v < 0 ? 0 : v; }
  /** With its rider. */ private box: Hull = { at: new THREE.Matrix4(), mid: [0, 1.03, 0], half: [0.55, 0.99, 1.05], dry: false }; get hull(): Hull | null { if (!this.cur) return null; this.box.at = this.cur.m.object.matrixWorld; return this.box; }

  drive(dt: number, input: Input, s: Subject): void {
    const c = this.cycle!, m = this.cur!, w = this.wish, a = m.at, p = this.ctx.player, rig = this.deps.player.rig, roll = this.roll; this.input = input; c.calm = this.deps.player.calm; c.folks = this.deps.crowd?.around?.(a.x, a.y, a.z, 16, this.folk) ?? 0;
    const go = Math.max(0, input.moveY); w.steer = Math.abs(input.moveX) < 0.05 ? 0 : clamp(input.moveX * (Math.abs(input.moveY) > 0.05 ? 1.42 : 1), -1, 1); // forward and aside together are a full turn of the bars, on keys as on a stick
    w.pedal = go > 0.05 ? Math.min(1, go * 1.42) : 0; w.hard = input.sprint; w.brake = input.brake; if (w.pedal > 0 && input.brake > 0.1) w.pedal = 0; if (!input.enabled || this.leaving) { w.pedal = 0; w.steer = input.enabled ? w.steer : 0; w.brake = c.v > 0.12 ? (this.leaving ? 1 : 0.6) : 0; } // the map is open: he stops
    this.mind(w, c.v);
    this.acc += dt; while (this.acc >= TICK - 1e-9) {
      this.acc -= TICK; if (roll.dir) { w.shove = roll.dir * clamp(roll.left * 2.6, 0.35, 1.3); w.steer = 0; roll.left -= Math.abs(c.v) * TICK; roll.t -= TICK; if (roll.left <= 0 || roll.t <= 0 || this.leaving) roll.dir = 0; } else w.shove = 0; c.step(w);
    }
    this.acc = Math.max(0, this.acc); c.attitude(clamp(this.acc / TICK, 0, 1), a); m.spin(c.v, c.pedalling, dt); m.lights(this.ctx.env.night > 0.35); m.draw();
    const hard = c.braking > 0.55 && c.v > 2.6; if (hard && !this.squeal) this.ctx.events.emit('ride:brake', { strength: clamp(c.v / 8, 0.3, 1) * c.braking }); this.squeal = hard || (this.squeal && c.braking > 0.2);
    // What the others see of it.
    const sx = Math.sin(a.yaw), sz = -Math.cos(a.yaw), v = c.v, turned = wrap(a.yaw - this.yaw); this.yaw = a.yaw; p.position.set(a.x, a.y, a.z); p.velocity.set(sx * v, 0, sz * v); p.heading = ((a.yaw / DEG) % 360 + 360) % 360; p.grounded = !c.air;
    s.x = a.x; s.y = a.y; s.z = a.z; s.vx = p.velocity.x; s.vz = p.velocity.z; s.vy = 0; s.rise = Math.sin(a.pitch) * v; s.course = a.yaw; s.speed = Math.abs(v); s.grounded = true; const fast = smooth(3.5, 8.5, v), h = this.shot; if (rig.first) rig.yaw = wrap(rig.yaw + turned); s.roll = a.lean * (rig.first ? 0.45 : 0.22) * smooth(1, 3, v);
    h.dist = 3.55 + 1.35 * smooth(0, 8.5, v); h.fov = 7.5 * fast; h.side = 0.32 - 0.2 * fast; h.follow = 1.5 + 0.9 * fast; h.down = -0.14 + 0.03 * fast; if (this.leaving && v < 0.35 && !c.air) this.stepOff();
  }
  seat(a: AvatarLike): boolean {
    const m = this.cur; if (!m) return true; const o = a.object3D, b = m.m.object; o.position.copy(b.position); o.quaternion.copy(b.quaternion); o.updateMatrixWorld(); a.ride?.(m.fit, m.now); return true;
  }

  /** People on the way: which side he goes round them, and how fast at most as long as there is no room. */
  private mind(w: Ride, v: number): void {
    const c = this.cycle!, f = this.folk, n = c.folks, s = Math.sin(c.yaw), k = -Math.cos(c.yaw), GAP = 1.05; w.limit = 99; w.round = 0; if (!n || v < 0.4) { this.side = 0; return; }
    const fx = c.rx + s * c.base, fz = c.rz + k * c.base, far = 3 + v * 1.9; let lo = 0, hi = 0, at = 99, tight = 99;
    for (let pass = 0; pass < 2; pass++) for (let i = 0; i < n; i++) {
      const dx = f[i * 4] - fx, dz = f[i * 4 + 1] - fz, a = dx * s + dz * k; if (a < -0.2 || a > far) continue; const t = Math.min(3, a / Math.max(1.2, v)), px = dx + f[i * 4 + 2] * t, pz = dz + f[i * 4 + 3] * t, a2 = Math.max(0.1, px * s + pz * k), l = pz * s - px * k - 0.5 * c.bend * a2 * a2; // beside the line he rides, when he gets there
      if (pass ? a2 > at + 3 || l - GAP > hi || l + GAP < lo : Math.abs(l) > GAP) continue; if (l - GAP < lo) lo = l - GAP; if (l + GAP > hi) hi = l + GAP; if (!pass) { if (a2 < at) at = a2; if (Math.abs(l) < 0.72 && a2 < tight) tight = a2; }
    }
    if (at > 90) { this.side = 0; return; } if (!this.side) this.side = hi < -lo ? 1 : -1; // people side by side are passed together
    if (Math.abs(w.steer) < 0.2) w.round = clamp(((this.side > 0 ? hi : lo) * 2.4) / Math.max(5, at * at), -0.5, 0.5); if (tight < 90) w.limit = Math.max(0, (tight - 1) * 1.15);
  }

  // ---- those that stand about -----------------------------------------------------------------------------------------------------
  update(dt: number): void {
    for (let i = 0; i < this.out.length; i++) { const m = this.out[i]; if (m === this.cur || m.still) continue; const a = m.at; a.lean = damp(a.lean, PROP, 6, dt); a.steer = damp(a.steer, 0.22, 5, dt); if (Math.abs(a.lean - PROP) < 0.002) m.still = true; m.draw(); }
    if ((this.wait -= dt) > 0) return; this.wait = 0.4; const p = this.ctx.player.position, l = this.near; l.length = 0; if (!this.cur) for (const r of this.racks) if (!r.out && Math.abs(r.slot.x - p.x) < 9 && Math.abs(r.slot.z - p.z) < 9 && Math.abs(r.slot.y - p.y) < 2) l.push(r);
    for (const m of this.out) if (m !== this.cur && this.far(m) > HOME && !this.seen(m)) { this.home(m); break; }
  }
  private seen(m: Machine): boolean { const c = this.ctx.camera, d = this.d.set(m.at.x, m.at.y + 0.6, m.at.z).sub(c.position), l = d.length(); if (l > 260) return false; return d.dot(this.o.set(0, 0, -1).applyQuaternion(c.quaternion)) > l * 0.6; }
  /** Moves a point out of the bicycles that stand about. */
  private apart(p: THREE.Vector3, r: number): boolean { let hit = false; if (this.cur) return false; for (let i = 0; i < this.near.length; i++) { const s = this.near[i].slot; if (!this.near[i].out && this.shoulder(p, r, s.x, s.y, s.z, s.heading * DEG)) hit = true; } for (let i = 0; i < this.out.length; i++) { const a = this.out[i].at; if (this.shoulder(p, r, a.x, a.y, a.z, a.yaw)) hit = true; } return hit; }
  /** A bicycle is a line of 1.1 m with some width. */
  private shoulder(p: THREE.Vector3, r: number, x: number, y: number, z: number, yaw: number): boolean {
    const dx = p.x - x, dz = p.z - z; if (Math.abs(dx) + Math.abs(dz) > 2.2 || Math.abs(p.y - y) > 1.2) return false; const s = Math.sin(yaw), c = -Math.cos(yaw), t = clamp(dx * s + dz * c, -0.6, 0.6), ex = dx - s * t, ez = dz - c * t, d = Math.hypot(ex, ez), R = r + 0.13; if (d >= R || d < 1e-4) return false; p.x += (ex / d) * (R - d); p.z += (ez / d) * (R - d); return true;
  }

  // ---- for the interface ----------------------------------------------------------------------------------------------------------
  activity(): ReturnType<Play['activity']> { return this.cur ? HINTS : null; }
  markers(): readonly Marker[] { return this.marks; }
}
