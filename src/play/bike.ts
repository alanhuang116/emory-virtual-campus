import * as THREE from 'three';
import type { GameContext, GameSystem } from '../core/types.ts';
import { Astride, type Shoe } from '../player/astride.ts';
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
const HINTS: NonNullable<ReturnType<Play['activity']>> = { id: 'bike', hints: [{ key: 'S', text: T('Brake, back', '刹车、后退') }, { key: 'Space', text: T('Hop', '跳起') }, { key: 'B', text: T('Bell', '按铃') }, { key: 'E', text: T('Get off', '下车') }] };
/** Turns of the rear wheel for one of the cranks. */
const GEARS = [1.35, 1.9, 2.6, 3.3], /** The cranks of the parked model. */ REST = -62 * DEG;
/** Leaning on its stand on level ground, and the least and the most it may lean; beyond so many metres a bicycle goes back to its rack when nobody looks; so many may be out at once. */
const PROP = -0.07, UPRIGHT = 0.035, ASLANT = 0.22, /** How far he lifts the front of it, metres and radians, to set it round. */ RISE = 0.024, NOSE = 0.045, HOME = 120, MOST = 3;

type Slot = ReturnType<PropSpots['bikes']>[number];
interface Rack { slot: Slot; use: Usable; out: Machine | null }
export interface BikeDeps {
  player: PlayerSystem; interact: InteractSystem;
  props?: Partial<Pick<PropSpots, 'bikes' | 'bicycle'>> & { release?(o: THREE.Object3D): void; traffic?: { push?(p: THREE.Vector3, r: number): boolean } };
  /** `around`: people near a point, four numbers each: x, z, vx, vz. */ crowd?: Partial<Pick<Stage, 'noticed'>> & { around?(x: number, y: number, z: number, r: number, out: Float32Array): number };
}

/** One bicycle that is out of its rack: the model, and how its parts turn. */
class Machine {
  readonly at = attitude(); crank = REST; use: Usable | null = null; still = false; /** What the rider's body needs, in the bicycle's own frame. */ readonly fit; readonly now: { crank: number; lean: number; steer: number; coasting: boolean; feet?: readonly [Shoe, Shoe] } = { crank: REST, lean: 0, steer: 0, coasting: true };
  /** Its stand, 0 folded … 1 down: now, and where it is going. */ leg = 0; down = 0; /** Where it stands, or will in a moment, and how far it leans there. */ readonly park = { x: 0, y: 0, z: 0, pitch: 0, lean: PROP };
  private goal = NaN; private rate = 0; private gear = 0; private hub = new THREE.Matrix4(); private rest: THREE.Vector3[]; private lit = false;
  constructor(readonly m: Bicycle & { setStand?(down: number): void; foot?(down: number, out: THREE.Vector3): THREE.Vector3; setLights?(on: boolean): void }, readonly rack: Rack) {
    const o = m.object; o.position.set(0, 0, 0); o.rotation.set(0, 0, 0, 'YXZ'); m.steering.rotation.y = 0; o.updateMatrixWorld(true); this.hub.copy(m.steering.matrixWorld); const inv = this.hub.clone().invert(); this.rest = m.bars.map((b) => b.clone().applyMatrix4(inv));
    this.fit = { seat: m.seat, bars: [m.bars[0].clone(), m.bars[1].clone()] as [THREE.Vector3, THREE.Vector3], rest: m.bars, crank: m.crank, crankLength: m.crankLength, stance: m.stance };
  }
  /** Feet and chain: a cadence that suits the speed; when he coasts the pedals come level and stay there. */
  spin(v: number, pedalling: boolean, dt: number): void {
    const wheel = v / this.m.wheelRadius; this.now.coasting = !pedalling;
    if (pedalling) { const c = wheel / GEARS[this.gear]; if (c > 8.6 && this.gear < 3) this.gear++; else if (c < 5 && this.gear) this.gear--; this.rate = damp(this.rate, Math.max(1.4, wheel / GEARS[this.gear]), 9, dt); this.crank += this.rate * dt; this.goal = NaN; }
    else if (v > -0.05) { if (Number.isNaN(this.goal)) this.goal = Math.ceil(this.crank / Math.PI - 0.12) * Math.PI; const d = this.goal - this.crank; this.crank += Math.sign(d) * Math.min(Math.abs(d) * (1 - Math.exp(-7 * dt)), Math.max(this.rate, 3.2) * dt); }
  }
  draw(): void {
    const { m, at, rest, fit, now } = this, o = m.object, turn = -at.steer, c = Math.cos(turn), s = Math.sin(turn); o.position.set(at.x, at.y, at.z); o.rotation.set(-at.pitch, Math.PI - at.yaw, at.lean, 'YXZ');
    m.wheels[0].rotation.x = (at.front / m.wheelRadius) % (Math.PI * 2); m.wheels[1].rotation.x = (at.gone / m.wheelRadius) % (Math.PI * 2); m.steering.rotation.y = turn; m.cranks.rotation.x = this.crank; for (let i = 0; i < 2; i++) m.pedals[i].rotation.x = 0.25 + 0.17 * Math.cos(this.crank + (i ? 0 : Math.PI) - 2.5) - this.crank; // as the shoes stand
    for (let i = 0; i < 2; i++) { const g = rest[i]; fit.bars[i].set(g.x * c + g.z * s, g.y, g.z * c - g.x * s).applyMatrix4(this.hub); } now.crank = this.crank; now.lean = at.lean; now.steer = at.steer; o.updateMatrixWorld(true);
  }
  /** The pedals are as high as each other: neither stands where the leg of the stand is. */
  get level(): boolean { return Math.abs(this.goal - this.crank) < 0.01; }
  /** The stand swings to where it is going. */
  swing(dt: number): void { const d = this.down - this.leg; if (d) this.m.setStand?.((this.leg = Math.abs(d) < dt * 3.6 ? this.down : this.leg + Math.sign(d) * dt * 3.6)); }
  lights(on: boolean): void { if (on !== this.lit) { this.lit = on; this.m.setLights?.(on); } }
}

/**
 * Bicycles from the racks of the campus: take one with E, ride, leave it anywhere. The ride itself is `Cycle`; this file gives it the visitor's hands, minds the
 * people on the way, moves the model and the body on it, and puts bicycles back where they belong when nobody looks.
 */
export class BikeSystem implements GameSystem, Mount, Pastime {
  readonly name = 'bike'; readonly shot: Shot = { dist: 3.6, up: 1.34, eye: 1.64, side: 0.3, lead: 0.5, fov: 0, follow: 1.7, down: -0.13 }; private ctx!: GameContext; private racks: Rack[] = []; private out: Machine[] = [];
  private cur: Machine | null = null; /** @internal for the tests */ cycle: Cycle | null = null; private wish: Ride = { steer: 0, pedal: 0, brake: 0, limit: 99, round: 0, shove: 0, swing: 0 }; private acc = 0; private yaw = 0; private leaving = false; private folk = new Float32Array(4 * 24);
  /** Walking it out of the rack: which way, metres and seconds left. */ private roll = { dir: 0, left: 0, t: 0 }; /** Then he turns it to where the way is free: the direction looked at just now, where he will stand, the best one so far, and the one it shall have. */ private turn = { k: -1, x: 0, y: 0, z: 0, yaw: 0, best: 0, far: 0, to: NaN, t: 0 }; private jam = 0; /** Metres per second he really gets on, and radians per second he really turns. */ private made = 9; private spun = 9; private side = 0; private feet = new Astride(); /** So much he holds the front wheel up, 0 … 1. */ private lift = 0; private rang = -9; private squeal = false; private wait = 0; private near: Rack[] = []; private marks: readonly Marker[] = []; private o = new THREE.Vector3(); private d = new THREE.Vector3(); private e = { x: 0, z: 0 };
  /** While riding the prompt is about nothing else. */ private readonly off: Usable = { x: 0, y: 0, z: 0, reach: 9, label: () => (this.cur ? OFF : null), use: () => this.getOff() };

  constructor(private deps: BikeDeps) {}
  async init(ctx: GameContext): Promise<void> {
    this.ctx = ctx; const { player, interact, props } = this.deps; if (!props?.bicycle) return;
    for (const slot of props.bikes?.() ?? []) { const r: Rack = { slot, out: null, use: { x: slot.x, y: slot.y, z: slot.z, reach: 1.9, weight: 0.05, label: () => (r.out || !this.reachable(slot) ? null : RIDE), use: () => this.take(r) } }; this.racks.push(r); interact.add(r.use); }
    const f = player.motor.people; player.people = (p, r) => { const a = f?.(p, r) ?? false, b = this.apart(p, r); return a || b; }; // nobody walks through a bicycle either
  }
  /** Nobody takes a bicycle through a wall. The look passes over the row it may stand in, a solid 1.07 m high. Looked at three times a second for the one in question. */
  private reachable(s: { x: number; y: number; z: number }): boolean {
    const { now } = this.ctx.time, c = this.seenBy; if (c.of === s && now - c.t < 0.3 && now >= c.t) return c.ok; const p = this.ctx.player.position, d = this.d.set(s.x - p.x, s.y + 1.2 - p.y - 1.2, s.z - p.z), l = d.length(); c.of = s; c.t = now; const h = l > 0.05 ? this.ctx.world.raycast(this.o.set(p.x, p.y + 1.2, p.z), d.divideScalar(l), l) : null; return (c.ok = !h || h.surface === 'wood');
  }
  private seenBy: { of: unknown; t: number; ok: boolean } = { of: null, t: 0, ok: true };
  get riding(): boolean { return !!this.cur; }
  /** Metres per second, for the sound of the freewheel and the wind. */ get speed(): number { return Math.abs(this.cycle?.v ?? 0); } get pedalling(): boolean { return this.cycle?.pedalling ?? false; }

  // ---- getting on and off --------------------------------------------------------------------------------------------------------
  private take(r: Rack): void {
    if (this.cur || r.out) return; const { props } = this.deps, s = r.slot; if (this.out.length >= MOST) this.home(this.out.reduce((a, b) => (this.far(a) > this.far(b) ? a : b)));
    const m = new Machine(props!.bicycle!(s.colour), r), a = m.at; a.x = s.x; a.y = s.y; a.z = s.z; a.yaw = wrap(s.heading * DEG); s.take(); r.out = m; this.out.push(m); this.ctx.scene.add(m.m.object); this.mount(m, true);
  }
  private mount(m: Machine, racked: boolean): void {
    const { player, interact, props } = this.deps, a = m.at, { world, env, events } = this.ctx, c = this.cycle = new Cycle(world, env, m.m.wheelbase, m.m.wheelRadius); if (m.use) { interact.remove(m.use); m.use = null; } this.cur = m; this.leaving = false; this.acc = 0; this.side = 0; this.squeal = false; m.still = false; m.down = 0;
    c.bounds = player.bounds; c.folk = this.folk; c.push = props?.traffic?.push ? (p, r) => props.traffic!.push!(p, r) : null; c.onEdge = () => player.edge(); c.onBump = (strength) => { events.emit('ride:bump', { strength, position: this.ctx.player.position }); player.rig.land(1 + 3.5 * strength); this.input?.rumble(strength * 0.7, strength, 70); };
    c.place(a.x, a.z, a.yaw, a.y, racked ? 2.2 : 0, a.lean); this.yaw = a.yaw; this.roll.dir = this.jam = 0; this.made = this.spun = 9; this.lift = 0; this.feet.begin(); m.now.feet = this.feet.shoes; if (racked) this.plan(a.yaw); this.seek(); interact.only = this.off; player.ride(this); this.tell('ride:on'); this.mark(); if (Math.abs(wrap(a.yaw - player.yaw)) > 0.6 && !player.firstPerson) this.face(m); else if (player.firstPerson) player.yaw = a.yaw;
  }
  /** The view goes to where the bicycle looks, as on a bench, until it stands as it should. */
  private face(m: Machine): void {
    const t0 = this.ctx.time.now, at = { x: 0, y: 0, z: 0 }, a = m.at; this.deps.player.attend(() => { if (this.cur !== m || (this.ctx.time.now - t0 > 1.8 && !this.roll.dir && !this.turning)) return null; const y = this.turning && !Number.isNaN(this.turn.to) ? this.turn.to : a.yaw; at.x = a.x + Math.sin(y) * 30; at.y = a.y - 1; at.z = a.z - Math.cos(y) * 30; return at; });
  }
  /** Out of the rack he walks it to where there is room: the way he looks if he can, otherwise backwards. */
  private plan(yaw: number, again = false): void {
    const look = Math.abs(wrap(yaw - this.deps.player.yaw)), ahead = again ? 0 : this.room(1), back = this.room(-1), dir = ahead > 1.3 && (look < 1.7 || back < 1.3) ? 1 : back > 1.3 || back > ahead ? -1 : 1, left = Math.min(1.6, dir > 0 ? ahead : back); if (left > 0.25) { this.roll.dir = dir; this.roll.left = left; this.roll.t = 2.6; }
  }
  /** Most racks stand along a wall. Whoever takes a bicycle out turns it to where he can ride away before he gets going; so does this rider, one direction looked at in every tick, those next to its own first. */
  private seek(): void { const t = this.turn, r = this.roll, c = this.cycle!, l = c.base / 2 + (r.dir ? r.dir * r.left : 0); t.k = r.dir < 0 ? 8 : 0; t.yaw = c.yaw; t.x = c.rx + Math.sin(c.yaw) * l; t.z = c.rz - Math.cos(c.yaw) * l; t.y = this.ctx.world.floorHeight(t.x, t.z, (c.yF + c.yR) / 2 + 0.5); t.far = 0; t.to = NaN; t.t = 2.4; }
  private get turning(): boolean { return this.turn.k >= 0 || !Number.isNaN(this.turn.to); }
  private scan(): void {
    const t = this.turn, k = t.k++, y = wrap(t.yaw + ((k & 1 ? 1 : -1) * ((k + 1) >> 1) * Math.PI) / 12), l = this.way(t.x, t.y, t.z, y); if (l > t.far + (k ? 0.6 : 0)) { t.far = l; t.best = y; } if (l > 5 || k >= 24) { t.k = -1; if (Math.abs(wrap(t.best - t.yaw)) > 0.1) { t.to = t.best; if (Math.abs(wrap(t.best - this.deps.player.yaw)) > 0.6 && !this.deps.player.firstPerson && this.cur) this.face(this.cur); } }
  }
  /** Metres of free way from a place, at most 6: nothing he would touch, no stair, no water; a bank counts for less. */
  private way(x: number, y: number, z: number, yaw: number): number {
    const w = this.ctx.world, s = Math.sin(yaw), c = -Math.cos(yaw), o = this.o; let far = 0, last = y; for (let d = 0.5; d < 6.1; d += 0.5) {
      const a = x + s * d, b = z + c * d, q = w.floorHeight(a, b, last + 0.5); if (Math.abs(q - last) > 0.2 || (w.surfaceAt(a, b) === 'water' && q - w.groundHeight(a, b) < 0.3)) break; w.resolveCapsule(o.set(a, q - 0.04, b), 0.3, 1.7); if (Math.hypot(o.x - a, o.z - b) > 0.03) break; far = d; last = q;
    } return far - Math.min(far, 26 * Math.max(0, Math.abs(last - y) / Math.max(1, far) - 0.06));
  }
  private room(dir: number): number {
    const b = this.cycle!, k = b.base / 2, s = Math.sin(b.yaw) * dir, c = -Math.cos(b.yaw) * dir, x = b.rx + s * dir * k, y = (b.yF + b.yR) / 2, z = b.rz + c * dir * k, w = this.ctx.world, h = w.raycast(this.o.set(x + s * 0.85, y + 0.55, z + c * 0.85), this.d.set(s, 0, c), 2.1), l = (h ? h.distance : 2.1) - 0.35; return Math.abs(w.floorHeight(x + s * 2.1, z + c * 2.1, y + 0.5) - y) > 0.5 ? Math.min(l, 0.3) : Math.max(0, l);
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
    const m = this.cur, { interact } = this.deps; if (!m) return; const { park } = m; this.settle(m); this.cur = null; this.cycle = null; this.leaving = false; m.now.feet = undefined; interact.only = null; interact.refresh(); m.lights(false); m.use = { x: park.x, y: park.y, z: park.z, reach: 1.9, weight: 0.08, /* he has just got off and stands beside it */ beside: 1, label: () => RIDE, use: () => this.mount(m, false) }; interact.add(m.use); this.tell('ride:off'); this.mark();
  }
  /** No ground is quite level: it leans as far as the ground under the foot of the stand lets it. Beside a kerb he sets it over by a hand's breadth or two; where nothing helps, the leg goes down less far. */
  private settle(m: Machine): void {
    const a = m.at, { park } = m, w = this.ctx.world, f = this.d, q = this.o, r = attitude(); r.y = a.y; r.pitch = a.pitch; this.cycle?.rest(r); const s = Math.sin(a.yaw), c = -Math.cos(a.yaw), half = m.m.wheelbase / 2, ground = r.y, up = Math.sin(r.pitch); park.x = a.x; park.y = ground; park.z = a.z; park.pitch = r.pitch; park.lean = PROP; m.down = 1; if (!m.m.foot) return;
    /** The ground beside the bicycle, seen from the line through its wheels, when it is moved to the left by `o`. */ const at = (o: number, side: number, along: number) => w.floorHeight(a.x + c * (o + side) + s * along, a.z - s * (o + side) + c * along, ground + 0.3) - ground - along * up, SINK = 0.002;
    const lean = (o: number, y: number) => Math.atan2(f.y, f.x) - Math.asin(clamp((at(o, f.x, f.z) - y - SINK) / Math.hypot(f.x, f.y), -1, 1)); m.m.foot(1, f); let best = lean(0, 0), o = 0, y = 0;
    for (let k = 1; k < 9 && (best < UPRIGHT - 0.01 || best > ASLANT); k++) { // a little to the right, a little to the left, and so on
      const t = (k & 1 ? -1 : 1) * ((k + 1) >> 1) * 0.05, F = at(t, 0, half), R = at(t, 0, -half), h = (F + R) / 2; if (Math.abs(F - R) > 0.015 || Math.abs(h) > 0.05) continue; q.set(a.x + c * t, ground + h, a.z - s * t); const { x, z } = q; w.resolveCapsule(q, 0.12, 1.1); if (Math.hypot(q.x - x, q.z - z) > 0.01) continue;
      const l = lean(t, h); if (l > UPRIGHT - 0.01 && l < ASLANT) { best = l; o = t; y = h; }
    }
    const l = clamp(best, UPRIGHT, ASLANT); park.x += c * o; park.y += y; park.z -= s * o; park.lean = -l; if (best < UPRIGHT) { let lo = 0.4, hi = 1; for (let k = 0; k < 9; k++) { const t = (lo + hi) / 2; m.m.foot(t, f); if (f.y * Math.cos(l) - f.x * Math.sin(l) < at(o, f.x, f.z) - y - SINK) hi = t; else lo = t; } m.down = lo; }
  }
  private home(m: Machine): void { const { props, interact } = this.deps, o = m.m.object; if (m === this.cur) return; if (m.use) interact.remove(m.use); this.out.splice(this.out.indexOf(m), 1); m.rack.out = null; m.rack.slot.put(); if (props?.release) props.release(o); else o.removeFromParent(); this.mark(); }
  private far(m: Machine): number { const p = this.ctx.player.position; return Math.hypot(m.at.x - p.x, m.at.z - p.z); }
  private tell(e: 'ride:on' | 'ride:off' | 'ride:bell'): void { const p = this.cur?.at ?? this.ctx.player.position; this.ctx.events.emit(e, { x: p.x, z: p.z }); }
  private mark(): void { this.marks = this.out.filter((m) => m !== this.cur).map((m) => ({ id: `left:${m.rack.slot.x.toFixed(1)},${m.rack.slot.z.toFixed(1)}`, kind: 'bike', at: { x: m.at.x, y: m.at.y + 1.6, z: m.at.z }, name: LEFT })); }

  // ---- riding --------------------------------------------------------------------------------------------------------------------
  private input: Input | null = null;
  action(a: Action): void {
    const c = this.cycle; if (!c) return; if (a === 'jump') { if (!this.leaving && !this.roll.dir && !this.turning) c.hop(); }
    else if (a === 'bell') { const { now } = this.ctx.time; if (now - this.rang < 0.3) return; this.rang = now; this.tell('ride:bell'); const p = this.cur!.at; this.deps.crowd?.noticed?.('bell', { x: p.x, y: p.y + 1, z: p.z }); }
  }
  pace(): number { const c = this.cycle; return !c || c.afoot || c.v < 0 ? 0 : c.v; }
  /** With its rider. */ private box: Hull = { at: new THREE.Matrix4(), mid: [0, 1.03, 0], half: [0.55, 0.99, 1.05], dry: false }; get hull(): Hull | null { if (!this.cur) return null; this.box.at = this.cur.m.object.matrixWorld; return this.box; }

  drive(dt: number, input: Input, s: Subject): void {
    const c = this.cycle!, m = this.cur!, w = this.wish, a = m.at, p = this.ctx.player, rig = this.deps.player.rig; this.input = input; c.calm = this.deps.player.calm; c.folks = this.deps.crowd?.around?.(a.x, a.y, a.z, 16, this.folk) ?? 0;
    const go = Math.max(0, input.moveY); w.steer = Math.abs(input.moveX) < 0.05 ? 0 : clamp(input.moveX * (Math.abs(input.moveY) > 0.05 ? 1.42 : 1), -1, 1); // forward and aside together are a full turn of the bars, on keys as on a stick
    w.pedal = go > 0.05 ? Math.min(1, go * 1.42) : 0; w.brake = input.brake; if (w.pedal > 0 && input.brake > 0.1) w.pedal = 0; if (!input.enabled || this.leaving) { w.pedal = 0; w.steer = input.enabled ? w.steer : 0; w.brake = c.v > 0.12 ? (this.leaving ? 1 : 0.6) : 0; } // the map is open: he stops
    this.mind(w, c.v); const { pedal, steer } = w, alone = input.going && input.enabled && !this.leaving; this.acc += dt; while (this.acc >= TICK - 1e-9) { this.acc -= TICK; this.tick(c, w, pedal, steer, alone); }
    this.acc = Math.max(0, this.acc); c.attitude(clamp(this.acc / TICK, 0, 1), a); const { shoes } = this.feet; this.lift = damp(this.lift, w.swing ? 1 : 0.6 * c.carry, 9, dt); a.y += RISE * this.lift; a.pitch += NOSE * this.lift; if (c.afoot) a.lean += 0.018 * (shoes[0].air - shoes[1].air) + 0.07 * a.steer; m.spin(c.v, c.pedalling, dt); m.lights(this.ctx.env.night > 0.35); m.swing(dt); m.draw();
    this.feet.update(dt, a, m.m.object.matrixWorld, c.afoot ? 2 : w.pedal > 0.05 && c.v > 0.12 ? 0 : Math.abs(c.v) < (shoes[0].on ? 1.1 : 0.4) ? 1 : 0, this.under); for (let i = 0; i < 2; i++) { const f = shoes[i]; if (f.news > 0 && this.ctx.time.now > 0) this.ctx.events.emit('player:step', { surface: this.ctx.world.surfaceAt(f.wx, f.wz), speed: 0.9, left: !i, position: this.ctx.player.position }); }
    const hard = c.braking > 0.55 && c.v > 2.6; if (hard && !this.squeal) this.ctx.events.emit('ride:brake', { strength: clamp(c.v / 8, 0.3, 1) * c.braking }); this.squeal = hard || (this.squeal && c.braking > 0.2);
    // What the others see of it.
    const sx = Math.sin(a.yaw), sz = -Math.cos(a.yaw), v = c.v, turned = wrap(a.yaw - this.yaw); this.yaw = a.yaw; p.position.set(a.x, a.y, a.z); p.velocity.set(sx * v, 0, sz * v); p.heading = ((a.yaw / DEG) % 360 + 360) % 360; p.grounded = !c.air;
    s.x = a.x; s.y = a.y; s.z = a.z; s.vx = p.velocity.x; s.vz = p.velocity.z; s.vy = 0; s.rise = Math.sin(a.pitch) * v; s.course = a.yaw; s.speed = Math.abs(v); s.grounded = true; const fast = smooth(3.5, 8.5, v), h = this.shot; if (rig.first) rig.yaw = wrap(rig.yaw + turned); s.roll = a.lean * (rig.first ? 0.45 : 0.22) * smooth(1, 3, v);
    h.dist = 3.55 + 1.35 * smooth(0, 8.5, v); h.fov = 7.5 * fast; h.side = 0.32 - 0.2 * fast; h.follow = 1.5 + 0.9 * fast; h.down = -0.14 + 0.03 * fast; if (this.leaving && v < 0.35 && !c.air) this.stepOff();
  }
  private under = (x: number, z: number, y: number): number => this.ctx.world.floorHeight(x, z, y + 0.45);
  /** What hands and feet do in one tick, the same at any number of pictures a second. `alone`: one thumb steers by the view. */
  private tick(c: Cycle, w: Ride, pedal: number, steer: number, alone: boolean): void {
    const t = this.turn, r = this.roll, off = wrap(this.deps.player.rig.yaw - c.yaw), held = this.spun < 0.25 * Math.abs(w.swing ?? 0), haste = pedal > 0.05 ? 1.2 : 1; w.pedal = pedal; w.steer = alone ? clamp(off * 1.5, -1, 1) : steer; w.swing = w.shove = 0; const round = pedal <= 0.05 && w.brake < 0.05 && Math.abs(steer) > 0.25 && Math.abs(c.v) < 0.7 && !this.leaving && !this.turning && !r.dir; // whoever already pushes on wants to get away
    if (this.turning && (Math.abs(w.steer) > 0.25 || this.leaving)) { t.k = -1; t.to = NaN; } if (t.k >= 0) this.scan();
    // He pushes on, but something stands in the way: he lifts it round to where he steers or looks.
    this.jam = (pedal > 0.05 || round) && this.made < 0.2 && !this.turning && !r.dir ? this.jam + TICK : Math.min(this.jam, 0); if (round) { // The bars alone do not turn a bicycle that stands: he walks it round in a small circle, the bars first; where something is in the way he lifts it round.
      if (c.block < 0.3 && this.jam >= 0) this.jam = Math.max(this.jam, 0.9); if (this.jam > 0.9) w.swing = 1.3 * Math.sign(steer); else w.shove = Math.max(0.02, 0.62 * Math.min(1, Math.abs(steer)) * smooth(0.2, 0.9, c.bend * Math.sign(steer))); if (held && this.jam > 1.4) { this.jam = -0.8; this.plan(c.yaw, true); }
    } else if (this.jam > 0.2) w.swing = Math.abs(w.steer) > 0.25 ? 1.7 * Math.sign(w.steer) : Math.abs(off) > 0.45 ? clamp(off * 2.2, -1.7, 1.7) : 0;
    if (round) { /* no need to look for a way out */ } else if (this.jam > 0.55 && !w.swing) { this.jam = -0.8; this.seek(); } // he neither steers nor looks elsewhere, and still wants to get on: round to the nearest free way, as out of a rack
    else if (held && (this.jam > 0.8 || (t.k < 0 && !r.dir && this.turning && t.t < 1.9))) { this.jam = -0.8; this.plan(c.yaw, true); this.seek(); } // it will not turn here, between two racks for instance: a step back first
    if (this.turning && (r.dir ? r.left < 0.2 && t.k < 0 : true)) { const e = Number.isNaN(t.to) ? 0 : wrap(t.to - c.yaw); w.pedal = 0; w.swing = Math.sign(e) * clamp(Math.abs(e) * 3.4, 0.25, 1.75) * haste; /* no faster than feet can step round */ if (t.k < 0 && (Math.abs(e) < 0.04 || (t.t -= TICK) < 0)) t.to = NaN; }
    if (r.dir) { w.shove = r.dir * clamp(r.left * 2.6, 0.35, 1.1 * haste); w.steer = 0; r.left -= Math.abs(c.v) * TICK; r.t -= TICK; if (r.left <= 0 || r.t <= 0 || this.leaving) r.dir = 0; }
    const x = c.rx, z = c.rz, y = c.yaw; c.step(w); this.made = damp(this.made, Math.max(0, (c.rx - x) * Math.sin(y) - (c.rz - z) * Math.cos(y)) / TICK, 9, TICK); this.spun = damp(this.spun, Math.abs(wrap(c.yaw - y)) / TICK, 9, TICK);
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
    for (let i = 0; i < this.out.length; i++) { const m = this.out[i]; if (m === this.cur || m.still) continue; const a = m.at, { park } = m; m.swing(dt); m.spin(0, false, dt); a.lean = damp(a.lean, park.lean, 1 + 6 * m.leg, dt); a.steer = damp(a.steer, 0.22, 5, dt); a.x = damp(a.x, park.x, 7, dt); a.y = damp(a.y, park.y, 7, dt); a.z = damp(a.z, park.z, 7, dt); a.pitch = damp(a.pitch, park.pitch, 7, dt); if (m.leg === m.down && m.level && Math.abs(a.pitch - park.pitch) + Math.abs(a.lean - park.lean) + Math.abs(a.x - park.x) + Math.abs(a.y - park.y) + Math.abs(a.z - park.z) < 0.001) m.still = true; m.draw(); }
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
