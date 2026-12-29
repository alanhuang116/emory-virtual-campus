import * as THREE from 'three';
import type { GameContext, GameSystem, WorldQuery } from '../core/types.ts';
import { Arc } from '../player/arc.ts';
import { Disc, Flight, pace, throwing } from '../player/disc.ts';
import { clamp, damp, smooth, TICK, wrap } from '../player/motor.ts';
import type { PlayerSystem } from '../player/player.ts';
import type { Text } from '../ui/host.ts';
import type { Actor, Game, Marker, Play, PropSpots, Stage, Usable } from './contracts.ts';
import type { InteractSystem } from './interact.ts';
import type { Pastime } from './play.ts';

/** What the game needs from its neighbours. Without a disc or without people nobody plays. */
export interface FrisbeeDeps {
  player: PlayerSystem; interact: InteractSystem; props?: { disc?(): THREE.Object3D; release?(o: THREE.Object3D): void };
  crowd?: Partial<Pick<Stage, 'cast' | 'noticed'>> & { around?(x: number, y: number, z: number, r: number, out: Float32Array): number; /** Nobody settles there; r = 0 gives it back. */ keepFree?(x: number, z: number, r: number): void };
  /** Where a lawn is wanted; the open part of the Quad in front of the start. */ at?: { x: number; z: number };
  /** Sets him down there, and one line that goes by itself: for whoever has chosen it on the page of games. */ go?(x: number, z: number, heading: number): Promise<void>; tell?(line: Text): void;
}

const T = {
  join: { en: 'Join in', zh: '一起玩' }, grab: { en: 'Catch', zh: '接住' }, send: { en: 'Throw (hold to aim)', zh: '扔出（按住瞄准）' }, let: { en: 'Let go to throw', zh: '松开扔出' }, pick: { en: 'Pick up the disc', zh: '捡起飞盘' },
  name: { en: 'Frisbee', zh: '飞盘' }, bend: { en: 'Curve while aiming', zh: '瞄准时控制弧线' }, stop: { en: 'Stop playing', zh: '不玩了' },
} satisfies Record<string, Text>;
const HINTS = [{ key: 'A D', text: T.bend }, { key: 'G', text: T.stop }];
/** Metres: the ring of three, the ring with the visitor; where people come, and where the game ends because nobody is there to see it. */
const RING = 8, ROUND = 8.5, NEAR = 150, FAR = 190;
/** From the middle of the game to where the visitor has plainly walked away. */ const GONE = 27;
/** A student takes the disc this far in front of him, and reaches for it instead of walking when his place is no farther off. */ const ARM = 0.47, STAY = 0.5;
/** A disc is held flat in a hand whose thumb points up, and by its rim beside the leg in one that hangs: its middle in the hand's own frame. */
const FLAT = new THREE.Vector3(0.012, 0.03, 0.115), DOWN = new THREE.Vector3(0, 0.105, 0.02);
const UP = new THREE.Vector3(0, 1, 0), M = new THREE.Matrix4(), P = new THREE.Vector3(), N = new THREE.Vector3(), C = new THREE.Vector3(), Q = new THREE.Quaternion(), Q1 = new THREE.Quaternion(), AROUND = new Float32Array(48 * 4);
const between = (a: number, b: number, k: number): number => a + (b - a) * k;

/** A round piece of lawn without trees, walls or a bank: the wished place when it will do, otherwise the best one near it. */
export function findLawn(w: WorldQuery, x: number, z: number): { x: number; z: number; free: number } | null {
  const q = new THREE.Vector3(), open = (px: number, pz: number): boolean => { const s = w.surfaceAt(px, pz); if (s !== 'grass' && s !== 'turf') return false; q.set(px, w.groundHeight(px, pz), pz); return !w.resolveCapsule(q, 0.75, 2.4); }; let best: { x: number; z: number; free: number } | null = null;
  for (let r = 0; r <= 24; r += 6) for (let i = 0; i < Math.max(1, r); i++) {
    const a = (i / Math.max(1, r)) * Math.PI * 2, cx = x + Math.sin(a) * r, cz = z + Math.cos(a) * r; let free = 0, lo = 1e9, hi = -1e9; for (let k = 0; k < 8; k++) { const h = w.groundHeight(cx + Math.sin(k * 0.785) * 9, cz + Math.cos(k * 0.785) * 9); lo = Math.min(lo, h); hi = Math.max(hi, h); } if (hi - lo > 1.7) continue;
    for (; free < 20; free += 1.25) { const m = Math.max(1, Math.ceil(free * 5)); let ok = true; for (let k = 0; k < m && ok; k++) ok = open(cx + Math.sin((k / m) * 6.2832) * free, cz + Math.cos((k / m) * 6.2832) * free); if (!ok) break; }
    if (free > (best?.free ?? 11)) best = { x: cx, z: cz, free }; if (free >= 17) return best;
  } return best;
}

/** One of the students who play. */
class Mate {
  /** What he looks at: one object for as long as he plays, moved along every frame. */ readonly eye = new THREE.Vector3(); /** His place on the ring. */ hx = 0; hz = 0; private gx = 1e9; private gz = 0; private sent = 0;
  constructor(readonly actor: Actor, at: { x: number; z: number }) { this.hx = actor.position.x; this.hz = actor.position.z; this.eye.set(at.x, actor.position.y + 1.3, at.z); actor.face(this.eye); }
  get x(): number { return this.actor.position.x; } get z(): number { return this.actor.position.z; }
  from(x: number, z: number): number { return Math.hypot(this.x - x, this.z - z); }
  /** Off he goes; asking again for the same place costs nothing. */
  go(x: number, z: number, speed: number, heading: number | undefined, now: number): void { if (Math.hypot(x - this.gx, z - this.gz) < 0.3 && now - this.sent < 2.5) return; this.gx = x; this.gz = z; this.sent = now; void this.actor.goTo(x, z, heading === undefined ? { speed } : { speed, heading }); }
  /** He is wanted here now, whatever he was going to do. */ free(): void { this.gx = 1e9; }
}
type Who = Mate | 'me';
const headingTo = (x0: number, z0: number, x1: number, z1: number): number => (Math.atan2(x1 - x0, z0 - z1) * 180) / Math.PI;

/**
 * Three students throw a disc on the lawn. Whoever comes near can join them: the disc comes to him too, E takes it out of the air, E held aims, E let go throws. Nothing is asked of
 * anybody: the game goes on without the visitor, a disc he misses is fetched by the others, and he leaves by walking away.
 */
export class FrisbeeSystem implements GameSystem, Pastime {
  readonly name = 'frisbee'; private ctx!: GameContext; lawn: { x: number; z: number; free: number } | null = null; /** Whether the visitor plays along. */ joined = false; /** Passes since the disc last touched the ground. */ row = 0;
  readonly mates: Mate[] = []; disc!: Disc; private object: THREE.Object3D | null = null; private arc!: Arc; private ghost = new Flight(); private readonly t = throwing(); private readonly spot = new THREE.Vector3(); private readonly grip = new THREE.Object3D();
  phase: 'hold' | 'wind' | 'air' | 'loose' = 'hold'; private has: Who | null = null; private to: Who | null = null; private by: Who | null = null; /** Seconds in this phase, and how long he waits before he throws. */ private s = 0; private wait = 1.5; private now = 0; private acc = 0;
  /** Who of the students takes it out of the air, when and where. */ private meet: { who: Mate; tick: number; at: THREE.Vector3; sent: boolean; drop: boolean } | null = null; private mine: { tick: number; at: THREE.Vector3 } | null = null; private lifting: { who: Who; t: number } | null = null; private runner: Mate | null = null;
  /** How long the others leave a disc to the visitor, and how gladly they throw to him: less when he does not answer. */ private keen = 1; private pressed = 0; /** The prompt was used; whether E stays down is known a frame later. */ private poked = false; private was = false; private pushed = -1; private aims = -1; private bend = 0; /** How far beside the line of sight a free throw starts, so that it comes down on it. */ private beside = 0; private target: Mate | null = null; private first = false; private leaving = false; private slow = 0; private near = 0; private greeted = false; private base = 0; private look = 0; private think = 0; private place = 0; private fresh = true;
  private act: ReturnType<Play['activity']> = null; private marks: Marker[] = []; private use: Usable; private off: (() => void) | null = null;

  constructor(private d: FrisbeeDeps) {
    const me = this; this.use = { get x() { return me.closest()?.x ?? 0; }, get y() { return me.closest()?.actor.position.y ?? -99; }, get z() { return me.closest()?.z ?? 0; }, reach: 8, weight: 0.05, label: () => me.label(), use: () => { if (!me.joined) me.join(); else if (!me.d.player.keys.useHeld) me.poked = true; /* a finger sends this when it leaves the glass: its press has long been seen */ } };
  }
  async init(ctx: GameContext): Promise<void> {
    this.ctx = ctx; const { interact, crowd, props, at } = this.d; if (!crowd?.cast || !props?.disc) return; this.lawn = findLawn(ctx.world, at?.x ?? -34, at?.z ?? 18); if (!this.lawn) return; this.disc = new Disc(ctx.world); this.arc = new Arc(ctx.scene); this.off = interact.add(this.use, true);
    this.disc.onLand = (v) => { if (v > 0.8) ctx.events.emit('disc:land', { position: this.disc.pos }); }; this.disc.onHit = () => ctx.events.emit('disc:land', { position: this.disc.pos }); ctx.events.on('player:teleport', () => { this.fresh = true; if (this.joined) this.leave(true); });
  }
  dispose(): void { this.off?.(); if (this.mates.length) this.end(); }

  // ---- for the interface -------------------------------------------------------------------------------------------------------------------
  activity(): ReturnType<Play['activity']> { return this.act; }
  readonly games: readonly Game[] = [{ id: 'frisbee', icon: 'frisbee', name: T.name, line: { en: 'Three students throw a disc on the Quad. Stand with them, catch it, send it on.', zh: '中央方庭上有三个同学在扔飞盘。站过去，接住它，再传给别人。' } }];
  /** From the page of games: to the lawn, and into the ring. */
  start(id: string): boolean {
    if (id !== 'frisbee') return false; const { lawn: l, d } = this, p = this.ctx.player.position; if (!l || !this.fine(1)) { d.tell?.({ en: 'Nobody is on the lawn with a disc just now: it takes daylight and dry grass.', zh: '现在草坪上没有人玩飞盘：要等天亮着、草也干爽的时候。' }); return true; } if (this.joined) return true; this.wanted = 6;
    if (Math.hypot(p.x - l.x, p.z - l.z) < 14 || !d.go) return true; const a = this.mates.length ? this.base : Math.atan2(p.x - l.x, l.z - p.z), x = l.x + Math.sin(a) * (ROUND + 0.6), z = l.z - Math.cos(a) * (ROUND + 0.6); void d.go(x, z, headingTo(x, z, l.x, l.z)); return true;
  }
  /** Seconds for which it is remembered that he wants to join them. */ private wanted = 0;
  markers(): readonly Marker[] { return this.marks; }
  /** The G key: a disc he still has goes back to somebody first. */
  quit(): boolean { if (!this.joined) return false; if (this.has === 'me' && !this.leaving && !this.d.player.riding && !this.d.player.seated) { this.leaving = true; this.aims = -1; this.d.player.aim(false); this.toss(); } else if (!this.leaving) this.leave(); return true; }
  private tell(): void { this.act = this.joined ? { id: 'frisbee', hints: HINTS, ...(this.row > 1 ? { value: { en: `${this.row} passes in a row`, zh: `连续传接 ${this.row} 次` } } : {}) } : null; }
  private label(): Text | null {
    if (!this.mates.length || !this.has && this.phase === 'hold') return null; const p = this.d.player; if (!this.joined) return p.riding || p.seated ? null : T.join; if (this.leaving) return null;
    if (this.has === 'me') return this.phase !== 'hold' ? null : this.aims > 0.18 ? T.let : T.send; if (this.phase === 'air') return !this.mine && this.passes() ? T.grab : null; return this.phase === 'loose' && this.canLift() ? T.pick : null;
  }
  private closest(): Mate | null { const p = this.ctx.player.position; let b: Mate | null = null, d = 1e9; for (const m of this.mates) { const e = m.from(p.x, p.z); if (e < d) { d = e; b = m; } } return b; }

  // ---- they come and go --------------------------------------------------------------------------------------------------------------------
  /** Wet grass and the dark are no fun. Coming asks for better weather than staying. */
  private fine(k: number): boolean { const e = this.ctx.env; return e.rain < 0.2 * k && e.snowfall < 0.1 * k && e.snowCover < 0.2 * k && e.night < 0.5 * k; }
  private begin(): void {
    const { crowd, props } = this.d, l = this.lawn!, p = this.ctx.player.position; this.base = Math.atan2(p.x - l.x, l.z - p.z); // the triangle is open to where the visitor comes from
    for (let i = 0; i < 3; i++) { const a = this.base + ((i * 2 + 1) * Math.PI) / 3, x = l.x + Math.sin(a) * RING, z = l.z - Math.cos(a) * RING; this.mates.push(new Mate(crowd!.cast!({ id: `frisbee-${i + 1}`, x, z, heading: headingTo(x, z, l.x, l.z), role: 'student', bag: false, wear: 'sport' }), l)); }
    this.object ??= props!.disc!(); this.ctx.scene.add(this.object); this.has = null; this.give(this.mates[1]); this.near = 0; const y = this.ctx.world.groundHeight(l.x, l.z) + 2.2; this.marks = [{ id: 'frisbee', kind: 'frisbee', at: { x: l.x, y, z: l.z }, name: T.name }]; crowd!.keepFree?.(l.x, l.z, RING + 4); this.draw(0);
  }
  private end(): void { const l = this.lawn; if (l) this.d.crowd?.keepFree?.(l.x, l.z, 0); for (const m of this.mates) { m.actor.face(null); m.actor.release(); } this.mates.length = 0; this.has = this.to = this.by = this.meet = this.mine = this.lifting = this.runner = null; this.phase = 'hold'; const o = this.object; if (o) { o.removeFromParent(); if (this.d.props?.release) { this.d.props.release(o); this.object = null; } } this.arc.hide(); this.marks = []; }
  private join(): void { if (!this.mates.length) return; this.joined = this.first = this.d.player.busy = true; this.pushed = this.now; this.keen = 1; this.poked = false; this.leaving = false; this.row = 0; this.pressed = 0; this.d.interact.only = this.use; this.slow = 1; this.place = 0; this.tell(); const h = this.has instanceof Mate ? this.has : this.closest(); if (this.phase === 'hold' && h) { void h.actor.move('nod'); this.wait = Math.max(this.wait, this.s + 0.9); this.to = null; } }
  /** `cut`: at once, he is somewhere else already. */
  private leave(cut = false): void {
    const { player, interact } = this.d; if (this.has === 'me') { if (cut) this.give(this.mates[0]); else this.drop(); } this.joined = this.leaving = this.drawn = this.d.player.busy = false; this.aims = -1; this.mine = null; if (this.lifting?.who === 'me') this.lifting = null; if (this.to === 'me') this.to = null; if (interact.only === this.use) interact.only = null; player.aim(false); player.carry(null); this.arc.hide(); this.row = 0; this.place = 0; this.tell();
  }
  /** It slips out of his hand and falls into the grass. */
  private drop(): void { const t = this.t; this.hand('me', P, Q); t.x = P.x; t.y = Math.max(P.y, this.ctx.player.position.y + 0.4); t.z = P.z; t.yaw = this.d.player.facingYaw; t.climb = 0; t.speed = 1.6; t.nose = 0.1; t.bank = 0; t.spin = 8; this.launch('me', null); this.meet = null; }

  // ---- every frame -------------------------------------------------------------------------------------------------------------------------
  update(dt: number): void {
    const l = this.lawn; if (!l || dt <= 0) return; const p = this.ctx.player, far = Math.hypot(p.position.x - l.x, p.position.z - l.z); this.now += dt;
    if (!this.mates.length) { if ((this.look -= dt) > 0) return; this.look = 0.5; if (far < NEAR && this.fine(1) && (this.fresh || far > 70 || !this.seen())) this.begin(); this.fresh = false; return; } this.fresh = false;
    if (this.mates.some((m) => !m.actor.alive)) { if (this.joined) this.leave(true); this.end(); return; } if (!this.joined && this.phase === 'hold' && (far > FAR || (!this.fine(1.7) && this.s > 1))) { this.end(); return; } if (this.joined && !this.leaving && !this.fine(1.7)) this.quit();   // it pours: he throws it back to them, and that was it
    const seen = this.joined || this.seen(); this.rest += dt; if (!seen && this.rest < 0.12) return; dt = this.rest; this.rest = 0; // where nobody looks they play on in larger steps
    if (this.wanted > 0) { this.wanted -= dt; if (far < 16 && !this.joined) { this.wanted = 0; this.join(); } }
    this.s += dt; this.visitor(dt); if (!this.mates.length) return; this.play(dt); this.fly(dt); this.watch(dt); this.draw(dt, seen); this.arc.update(dt, this.ctx.camera.position, this.ctx.env);
  }
  /** Is the lawn in the picture? */
  private seen(): boolean { const c = this.ctx.camera, e = c.matrixWorld.elements, l = this.lawn!, dx = l.x - c.position.x, dz = l.z - c.position.z, d = Math.hypot(dx, dz) || 1; return d < 25 || -(e[8] * dx + e[10] * dz) / d > 0.35; } private rest = 0;

  /** What the students do with the disc: whoever has it looks for somebody to throw to, and somebody fetches it when it lies in the grass. */
  private play(dt: number): void {
    if (this.lifting) { const l = this.lifting; if ((l.t -= dt) <= 0) { this.lifting = null; if (this.phase === 'loose') this.taken(l.who); } return; }
    if (this.phase === 'loose') { this.fetch(dt); return; } const m = this.has; if (!(m instanceof Mate)) return;
    if (this.phase === 'wind') { if (this.s > 2.2) this.release(m); return; } if (this.phase !== 'hold' || this.s < 0.35 || this.greet(m)) return; const l = this.lawn!; if (m.from(l.x, l.z) > 15) { m.go(m.hx, m.hz, 3, undefined, this.now); return; } // he comes back with it first
    if (!this.to) this.to = this.choose(m); const { x, z } = this.at(this.to); if (this.s < this.wait || Math.abs(wrap(Math.atan2(x - m.x, m.z - z) - (m.actor.heading * Math.PI) / 180)) > 0.75 || (this.to === 'me' && !this.awake(m)) || !this.clear(m.x, m.z, x, z)) { if (this.s > this.wait + 3.2) { this.first = false; this.to = null; this.s = this.wait - 0.5; } return; }
    this.phase = 'wind'; this.s = 0; this.chest(this.to, this.spot); void m.actor.move('throw', this.spot, { moment: () => { if (this.phase === 'wind' && this.has === m) this.release(m); } }); if (this.to === 'me') this.turn(m);
  }
  private at(w: Who): { x: number; z: number } { return w === 'me' ? this.ctx.player.position : w.actor.position; }
  private chest(w: Who, o: THREE.Vector3): THREE.Vector3 { const p = w === 'me' ? this.ctx.player.position : w.actor.position; return o.set(p.x, p.y + 1.25, p.z); }
  /** Everybody gets his turn; the visitor a little more often, and the one it came from less. Whoever has the visitor right beside him throws to another one, who then throws to the visitor. */
  private choose(m: Mate): Who { const p = this.ctx.player.position, room = m.from(p.x, p.z) > 3.6; if (this.joined && this.first && room) return 'me'; let sum = 0; const l: [Who, number][] = this.mates.filter((q) => q !== m).map((q) => [q, q === this.by ? 0.45 : 1]); if (this.joined && !this.leaving && room) l.push(['me', (this.by === 'me' ? 0.8 : 1.7) * this.keen]); for (const q of l) sum += q[1]; let r = this.rnd() * sum; for (const [q, w] of l) if ((r -= w) <= 0) return q; return l[0][0]; }
  /** The visitor looks this way and stands more or less still. */
  private awake(m: Mate): boolean { const p = this.ctx.player, dx = m.x - p.position.x, dz = m.z - p.position.z, d = Math.hypot(dx, dz); return d > 3.5 && d < 30 && Math.hypot(p.velocity.x, p.velocity.z) < 4 && Math.abs(wrap(Math.atan2(dx, -dz) - this.d.player.yaw)) < 1.15; }
  /** The view goes to whoever throws to him, but only when he could miss it otherwise. */
  private turn(m: Mate): void { const p = this.ctx.player.position, { player } = this.d; if (player.calm || Math.abs(wrap(Math.atan2(m.x - p.x, p.z - m.z) - player.yaw)) < 0.45) return; const at = new THREE.Vector3(m.x, m.actor.position.y + 1.5, m.z); player.attend(() => (this.to === 'me' && this.phase !== 'hold' && this.phase !== 'loose' ? at : null)); }
  /** Nobody is walking through the line between two places. */
  private clear(x0: number, z0: number, x1: number, z1: number): boolean {
    const dx = x1 - x0, dz = z1 - z0, l = Math.hypot(dx, dz) || 1, y = this.ctx.world.groundHeight((x0 + x1) / 2, (z0 + z1) / 2), n = this.d.crowd!.around?.((x0 + x1) / 2, y, (z0 + z1) / 2, l / 2 + 1, AROUND) ?? 0, p = this.ctx.player.position, hit = (x: number, z: number): boolean => { const s = ((x - x0) * dx + (z - z0) * dz) / l; return s > 1.3 && s < l - 1.3 && Math.abs((x - x0) * dz - (z - z0) * dx) / l < 1.1; };
    if (hit(p.x, p.z)) return false; for (let i = 0; i < n; i++) if (hit(AROUND[i * 4], AROUND[i * 4 + 1])) return false; return true;
  }
  /** Somebody stands there and watches: whoever has the disc waves at him, as people do, once in a whole visit and without a word, and plays on. */
  private greet(m: Mate): boolean {
    if (this.joined || this.greeted) return false; const p = this.ctx.player, d = m.from(p.position.x, p.position.z), still = d < 14 && Math.hypot(p.velocity.x, p.velocity.z) < 0.4 && !this.d.player.riding && Math.abs(wrap(Math.atan2(m.x - p.position.x, p.position.z - m.z) - this.d.player.yaw)) < 0.9;
    if (!still) return false; if (this.near < 2.5) return false; this.greeted = true; this.to = null; this.s = 0.35; this.wait = 2.3; this.waves = this.now + 1.7; void m.actor.move('wave'); return true;
  } private waves = 0;

  // ---- throws ------------------------------------------------------------------------------------------------------------------------------
  /** The disc leaves a student's hand. */
  private release(m: Mate): void {
    const { t } = this, w = this.ctx.world, wind = this.ctx.env.wind, to = this.to ?? this.choose(m), q = this.at(to); this.to = to; this.hand(m, P, Q); t.x = P.x; t.y = Math.max(P.y, m.actor.position.y + 0.7); t.z = P.z; let x = q.x, z = q.z; const d = Math.hypot(x - t.x, z - t.z), l = this.lawn!;
    if (to === 'me') { const v = this.ctx.player.velocity, k = Math.min(1.1, 0.25 + d * 0.075); x += clamp(v.x * k, -4, 4) + this.gauss() * 0.2; z += clamp(v.z * k, -4, 4) + this.gauss() * 0.2; } // where he will be
    else if (this.rnd() < 0.4) { const a = this.rnd() * 6.283, r = between(1.2, 3.4, this.rnd()); if (Math.hypot(x + Math.sin(a) * r - l.x, z + Math.cos(a) * r - l.z) < l.free - 3) { x += Math.sin(a) * r; z += Math.cos(a) * r; } } // so that he has to run for it
    t.speed = pace(Math.hypot(x - t.x, z - t.z)) * between(0.95, 1.05, this.rnd()); t.bank = between(0.03, 0.17, this.rnd()) * (this.rnd() < 0.15 ? -1.8 : 1); t.nose = between(0.07, 0.12, this.rnd()); t.spin = between(46, 58, this.rnd()); this.ghost.aim(t, x, w.groundHeight(x, z) + between(1.1, 1.4, this.rnd()), z, wind); t.yaw += this.gauss() * 0.012; t.speed *= 1 + this.gauss() * 0.012; this.launch(m, to);
  }
  private launch(by: Who, to: Who | null): void {
    this.disc.launch(this.t, this.ctx.env.wind); this.phase = 'air'; this.s = 0; this.acc = 0; this.has = null; this.by = by; this.to = to; this.mine = null; this.pressed = 0; this.over = 0.1; this.ctx.events.emit('disc:throw', { position: this.disc.pos, power: clamp(this.t.speed / 21, 0, 1) }); if (to !== 'me') this.plan(); else { this.meet = null; this.first = false; } if (by === 'me') this.d.crowd!.noticed?.('frisbee', this.disc.pos);
  }
  /** Who can take it out of the air, and where: in front of him, at the height of the chest and without a step when that will do, otherwise early and without a sprint. */
  private plan(): void {
    const f = this.disc.flight, w = this.ctx.world; let best: Mate | null = null, tick = 0, bs = 1.25; for (const m of this.mates) { if (m === this.by) continue; for (let i = 36; i < f.count - 1; i += 3) {
      const o = i * 3, x = f.p[o], z = f.p[o + 2], h = f.p[o + 1] - w.groundHeight(x, z); if (h < 0.45 || h > 2.1) continue; const vx = f.p[o + 3] - x, vz = f.p[o + 5] - z, v = ARM / (Math.hypot(vx, vz) || 1), d = m.from(x + vx * v, z + vz * v), u = Math.max(0.01, i * TICK - 0.3), run = 0.8 * (u < 1 ? 2.2 * u * u : 2.2 + 4.6 * (u - 1)), need = Math.max(0, d - STAY) / run; if (need > 1) continue; const s = need * 0.8 + Math.min(d, 1.5) * 0.4 + Math.abs(h - 1.25) * 0.4 + i * TICK * 0.06 - (m === this.to ? 0.35 : 0); if (s < bs) { bs = s; best = m; tick = i; }
    } } this.meet = null; if (!best) return;
    const o = tick * 3, at = new THREE.Vector3(f.p[o], f.p[o + 1], f.p[o + 2]), vx = f.p[o + 3] - f.p[o], vz = f.p[o + 5] - f.p[o + 2], v = ARM / (Math.hypot(vx, vz) || 1); let x = at.x + vx * v, z = at.z + vz * v, d = best.from(x, z); this.meet = { who: best, tick, at, sent: false, drop: this.rnd() < 0.06 && this.row > 3 }; // now and then one slips through the fingers, but not his first
    if (d < STAY) { x = best.x; z = best.z; d = 0; } best.free(); best.go(x, z, clamp((d / Math.max(0.3, tick * TICK - 0.45)) * 1.3, 1.5, 4.8), headingTo(0, 0, -vx, -vz), this.now);
  }

  // ---- in the air and on the ground ------------------------------------------------------------------------------------------------------
  private fly(dt: number): void {
    const { disc } = this; if (this.phase !== 'air' && this.phase !== 'loose') return; this.acc += dt; for (; this.acc >= TICK; this.acc -= TICK) if (disc.state === 'air' || disc.state === 'ground') { disc.step(); if (this.phase === 'air' && (disc.state as string) !== 'air') { this.fallen(); break; } }
    if (this.phase !== 'air') return; const c = this.meet; if (!c) return; const left = (c.tick - disc.tick) * TICK;
    if (!c.sent && left < 0.56) { if (c.who.from(c.at.x, c.at.z) > 1.35) { this.meet = null; return; } c.sent = true; void c.who.actor.move('catch', c.at, { in: Math.max(0.08, left), moment: () => { if (this.meet === c) this.caught(c.who); } }); } else if (c.sent && left <= 0) this.caught(c.who);
  }
  private fallen(): void { if (this.to === 'me' && this.pressed <= 0) this.keen = Math.max(0.2, this.keen * 0.6); this.phase = 'loose'; this.s = 0; this.think = 0; this.meet = this.mine = this.runner = null; if (this.row) { this.row = 0; this.tell(); } }
  private caught(w: Who): void {
    if (this.phase !== 'air') return; const drop = w !== 'me' && this.meet?.drop; if (drop) { this.disc.block(0.1); this.fallen(); return; } this.row++; this.ctx.events.emit('disc:catch', { position: this.disc.pos, by: w === 'me' ? 'player' : 'npc', row: this.joined ? this.row : 0 }); if (this.joined) this.tell(); this.give(w, 0.12);
  }
  private give(w: Who, ease = 0.12): void { this.disc.hold(); const had = this.has; this.has = w; this.phase = 'hold'; this.s = 0; this.wait = between(1, 2.3, this.rnd()); this.to = null; this.meet = this.mine = this.lifting = this.runner = null; this.over = ease; const { player } = this.d; if (w === 'me') player.carry(this.grip); else if (had === 'me' || player.carried === this.grip) player.carry(null); }
  /** Up from the grass. */
  private taken(w: Who): void { if (w === 'me' && !this.joined) return; this.ctx.events.emit('disc:catch', { position: this.disc.pos, by: w === 'me' ? 'player' : 'npc', row: 0 }); this.give(w, 0.28); }
  /** The nearest one goes and gets it. When the visitor is on his way to it, they let him. */
  private fetch(dt: number): void {
    if ((this.think -= dt) > 0) return; this.think = 0.2; const p = this.ctx.player, o = this.disc.pos, dx = o.x - p.position.x, dz = o.z - p.position.z, mine = Math.hypot(dx, dz); if (this.joined && this.s < 1 + 5 * this.keen && (mine < 2.2 || (mine < 9 && dx * p.velocity.x + dz * p.velocity.z > 0.9 * mine))) { this.runner = null; return; } if (this.s < 0.5) return;
    let m = this.runner, best = m ? m.from(o.x, o.z) - 3 : 1e9; for (const q of this.mates) { const d = q.from(o.x, o.z); if (d < best) { best = d; m = q; } } if (!m) return; if (m !== this.runner) m.free(); this.runner = m; const ex = o.x - m.x, ez = o.z - m.z, d = Math.hypot(ex, ez) || 1; if (this.s > 40) { this.give(m, 0); return; } // somewhere nobody gets to
    if (d > 0.95) { m.go(o.x - (ex / d) * 0.55, o.z - (ez / d) * 0.55, d > 4 ? 3.8 : 2.3, headingTo(m.x, m.z, o.x, o.z), this.now); return; } if (this.disc.speed > 0.8 || m.from(o.x, o.z) > 1.1) return; this.lift(m);
  }
  private lift(w: Who): void { this.lifting = { who: w, t: 0.6 }; const at = this.disc.pos.clone(); at.y += 0.02; if (w === 'me') void this.d.player.gesture('catch', at, { in: 0.6 }); else void w.actor.move('catch', at, { in: 0.6 }); }

  // ---- the visitor -------------------------------------------------------------------------------------------------------------------------
  private visitor(dt: number): void {
    const { player } = this.d, keys = player.keys, p = this.ctx.player.position, held = keys.useHeld, pushed = held && !this.was, l = this.lawn!; this.was = held; const v = Math.hypot(this.ctx.player.velocity.x, this.ctx.player.velocity.z), d = Math.hypot(p.x - l.x, p.z - l.z); this.slow = v < 1.2 ? this.slow + dt : 0; this.near = !this.joined && v < 0.4 && d < 22 ? this.near + dt : 0;
    if (this.phase === 'air' && !this.mine && this.disc.age > 0.3) this.body(p); if (!this.joined) return; if (d > GONE || player.riding || player.seated) { this.leave(player.riding); return; }
    if (pushed || this.poked) { this.poked = false; this.press(held); } this.pressed -= dt; if (this.has === 'me') { if (held && this.aims < 0 && this.phase === 'hold' && !this.leaving && this.s > 0.55) this.ready(0.18); this.aiming(dt, held, keys.enabled); return; } // E still down from the catch: he goes on to aim
    if (this.phase === 'air') { if (this.mine) { if (this.disc.tick >= this.mine.tick) this.caught('me'); } else if (this.pressed > 0) this.reach(); }
  }
  /** Key E, a tap on the prompt or the finger on it: whatever fits now. */
  private press(held: boolean): void {
    this.keen = 1; if (this.now - this.pushed < 0.2) return; this.pushed = this.now;
    if (this.has === 'me') { if (this.phase === 'hold' && this.aims < 0 && !this.leaving && this.s > 0.25) { if (held) this.ready(0); else this.toss(); } }
    else if (this.phase === 'air') this.pressed = 0.6; else if (this.phase === 'loose' && this.canLift() && !this.lifting) this.lift('me');
  }
  private ready(t: number): void { this.aims = t; this.bend = 0.08; this.beside = 0.05; this.target = null; }
  private canLift(): boolean { const o = this.disc.pos, p = this.ctx.player.position; return !this.lifting && this.disc.speed < 3 && Math.hypot(o.x - p.x, o.z - p.z) < 1.7 && Math.abs(o.y - p.y) < 1.2; }
  /** Does it come by where he could take it? */
  private passes(): boolean { if (this.to === 'me') return true; const f = this.disc.flight, p = this.ctx.player.position; for (let i = this.disc.tick; i < f.count; i += 6) if (Math.hypot(f.p[i * 3] - p.x, f.p[i * 3 + 2] - p.z) < 2.2 && f.p[i * 3 + 1] - p.y < 2.4) return true; return false; }
  /** Takes it out of the air when it comes within a step and an arm's length in the next second. Being early by half a second or late by a blink is no matter. */
  private reach(): void {
    const { disc } = this, f = disc.flight, q = this.ctx.player, p = q.position, v = q.velocity; let tick = -1, bs = 1.62; for (let i = disc.tick + 5; i < Math.min(f.count - 1, disc.tick + 82); i += 2) {
      const o = i * 3, k = Math.min(0.5, (i - disc.tick) * TICK), x = f.p[o] - p.x - v.x * k, z = f.p[o + 2] - p.z - v.z * k, h = f.p[o + 1] - p.y; if (h < 0.12 || h > 2.35) continue; const d = Math.hypot(x, z), s = Math.max(d, 0.55) + Math.abs(h - 1.2) * 0.18; if (s < bs - 1e-3) { bs = s; tick = i; } if (d < 0.55) break; // in front of the chest, not behind it
    }
    if (tick < 0) return; this.pressed = 0; const o = tick * 3, at = new THREE.Vector3(f.p[o], f.p[o + 1], f.p[o + 2]), s = (tick - disc.tick) * TICK, dx = at.x - p.x, dz = at.z - p.z, d = Math.hypot(dx, dz) || 1; this.mine = { tick, at }; const m = this.mine; void this.d.player.gesture('catch', at, { in: s, moment: () => { if (this.mine === m) this.caught('me'); } }); if (d > 0.62) this.d.player.dash(at.x - (dx / d) * 0.5, at.z - (dz / d) * 0.5, s);
  }
  /** It does not fly through him. */
  private body(p: THREE.Vector3): void { const o = this.disc.pos, h = o.y - p.y; if (h > 0.05 && h < 1.75 && Math.hypot(o.x - p.x, o.z - p.z) < 0.3) { this.disc.block(); this.fallen(); } }

  /** E is down: the throw is reckoned for every frame and shown; let go, and it goes. */
  private aiming(dt: number, held: boolean, enabled: boolean): void {
    const { player } = this.d; if (this.phase === 'wind') { if (this.s > 1.6) this.sent(); return; } if (this.phase !== 'hold') return; if (this.aims < 0) { this.arc.hide(); return; }
    if (!enabled) { this.aims = -1; this.drawn = false; player.aim(false); return; } if (!held) { const tap = this.aims < 0.18; this.aims = -1; if (tap) { player.aim(false); this.toss(); } else this.swing(); return; } this.aims += dt; if (this.aims < 0.18) return; player.aim(true);
    const { t, ghost } = this, p = this.ctx.player.position, yaw = player.yaw, wind = this.ctx.env.wind, w = this.ctx.world, was = this.target; this.bend = damp(this.bend, clamp(0.08 - player.keys.moveX * 0.55, -0.48, 0.62), 7, dt); let best: Mate | null = null, ba = 0.3; for (const m of this.mates) { const a = Math.abs(wrap(Math.atan2(m.x - p.x, p.z - m.z) - yaw)) - (m === was ? 0.09 : 0); if (a < ba && m.from(p.x, p.z) < 38) { ba = a; best = m; } }
    this.target = best; t.x = p.x + Math.sin(yaw) * 0.62 + Math.cos(yaw) * 0.05; t.y = p.y + 1.38; t.z = p.z - Math.cos(yaw) * 0.62 + Math.sin(yaw) * 0.05; t.bank = this.bend; t.spin = 54;
    if (best) { const d = best.from(p.x, p.z); t.nose = 0.1; t.speed = pace(d) * 1.03; const miss = ghost.aim(t, best.x, best.actor.position.y + 1.25, best.z, wind, best === was); if (best === was && miss > 0.8) ghost.aim(t, best.x, best.actor.position.y + 1.25, best.z, wind); } else { t.nose = 0.04; t.speed = between(9, 21, smooth(0.15, 1.35, this.aims)); t.bank += 0.2 * smooth(13, 21, t.speed); t.yaw = yaw + this.beside; t.climb = clamp(player.pitch * 0.9 + 0.05, -0.12, 0.5); } // level eyes throw it level; a hard throw needs its left side lower to fly straight
    ghost.fly(t, wind, (x, z) => w.groundHeight(x, z)); let to = ghost.count - 1; if (best) { let d = 1e9; for (let i = 6; i < ghost.count; i += 3) { const e = best.from(ghost.p[i * 3], ghost.p[i * 3 + 2]); if (e < d) { d = e; to = i; } } }
    else { const c = this.ctx.camera.position, o = to * 3; this.beside = clamp(this.beside - 0.6 * wrap(Math.atan2(ghost.p[o] - c.x, c.z - ghost.p[o + 2]) - yaw), -0.9, 0.9); } // the next frame puts right what this one misses
    this.arc.set(ghost, to, !best, w); this.point(); if (!this.drawn) { this.drawn = true; this.wind(); }
  }
  /** Where the throw is meant to go: the eyes and the shoulder follow it. */
  private point(): void { const { t, spot } = this, m = this.target; if (m) this.chest(m, spot); else { const p = this.ctx.player.position; spot.set(p.x + Math.sin(t.yaw) * 9, p.y + 1.3 + t.climb * 9, p.z - Math.cos(t.yaw) * 9); } }
  /** The arm goes back, and stays there as long as he aims; the disc leaves the hand at the moment the hand says so. */
  private wind(): void { void this.d.player.gesture('throw', this.spot, { hold: () => this.drawn, moment: () => { if (this.phase === 'wind' && this.has === 'me') this.sent(); } }); } private drawn = false;
  /** Without aiming: to the student who is nearest to where he looks. */
  private toss(): void { const p = this.ctx.player.position, yaw = this.d.player.yaw; let best = this.mates[0], ba = 9; for (const m of this.mates) { const a = Math.abs(wrap(Math.atan2(m.x - p.x, p.z - m.z) - yaw)) + m.from(p.x, p.z) * 0.01; if (a < ba) { ba = a; best = m; } } this.target = best; this.bend = 0.1; this.t.bank = 0.1; this.swing(true); }
  /** The arm goes round. */
  private swing(quick = false): void { this.phase = 'wind'; this.s = 0; this.point(); this.blind = quick; this.d.player.aim(false); if (this.drawn) this.drawn = false; else this.wind(); } private blind = false;
  private sent(): void {
    const { t } = this, m = this.target, w = this.ctx.world, wind = this.ctx.env.wind; this.hand('me', P, Q); t.x = P.x; t.y = Math.max(P.y, this.ctx.player.position.y + 0.6); t.z = P.z; if (m) { if (this.blind) { t.speed = pace(m.from(t.x, t.z)); t.nose = 0.1; t.spin = 52; } this.ghost.aim(t, m.x, w.groundHeight(m.x, m.z) + 1.25, m.z, wind, false); } this.d.player.carry(null); this.arc.hide(); this.launch('me', m); if (this.leaving) this.leave();
  }

  // ---- where they stand and look -----------------------------------------------------------------------------------------------------------
  private watch(dt: number): void {
    const { disc, has } = this, me = this.ctx.player.position; for (const m of this.mates) { const e = m.eye; if (m === has) { if (this.to) this.chest(this.to, C); else if (this.joined || this.now < this.waves) this.chest('me', C); else this.chest(this.mates[(this.mates.indexOf(m) + 1) % this.mates.length], C); } else if (has) this.chest(has, C); else C.copy(disc.pos); if (!Number.isFinite(e.x + e.y + e.z)) e.copy(C); e.lerp(C, 1 - Math.exp(-9 * dt)); }
    if ((this.place -= dt) > 0) return; this.place = 0.8; if (this.joined ? this.slow > 0.8 : true) this.arrange(me); const busy = this.meet?.who; for (const m of this.mates) { if (m === has || m === busy || m === this.runner || this.lifting?.who === m) continue; const d = m.from(m.hx, m.hz); if (d > 2.4 && this.phase !== 'loose') m.go(m.hx, m.hz, d > 6 ? 2.8 : 1.6, headingTo(m.hx, m.hz, this.lawn!.x, this.lawn!.z), this.now); }
  }
  /** With the visitor they make a ring of four that lies so that he stands on it; without him the triangle. Everybody takes the place that is nearest. */
  private arrange(p: THREE.Vector3): void {
    const l = this.lawn!; let cx = l.x, cz = l.z, r = RING, a0 = this.base + Math.PI / 3, da = (Math.PI * 2) / 3; if (this.joined) { const dx = p.x - cx, dz = p.z - cz, d = Math.hypot(dx, dz) || 1, s = clamp(d - ROUND, -ROUND, Math.max(0, l.free - ROUND - 1.5)); cx += (dx / d) * s; cz += (dz / d) * s; r = ROUND; a0 = Math.atan2(dx, -dz) + Math.PI / 2; da = Math.PI / 2; }
    let best = 1e9, bo = 0; for (let o = 0; o < 6; o++) { let s = 0; for (let i = 0; i < 3; i++) { const a = a0 + da * ORDER[o][i], m = this.mates[i]; s += (m.x - cx - Math.sin(a) * r) ** 2 + (m.z - cz + Math.cos(a) * r) ** 2; } if (s < best - 0.5) { best = s; bo = o; } } this.mates.forEach((m, i) => { const a = a0 + da * ORDER[bo][i]; m.hx = cx + Math.sin(a) * r; m.hz = cz - Math.cos(a) * r; });
  }

  // ---- the picture -------------------------------------------------------------------------------------------------------------------------
  private over = 0; private ease = 0; private span = 0.12; private slip = new THREE.Vector3(); private twist = new THREE.Quaternion(); private last = new THREE.Vector3(); private lastQ = new THREE.Quaternion();
  /** Middle and attitude of a disc in somebody's right hand. */
  private hand(w: Who, p: THREE.Vector3, q: THREE.Quaternion): void {
    if (w === 'me') M.copy(this.grip.matrixWorld); else w.actor.hand('right', M); const e = M.elements, k = smooth(0.25, 0.75, e[1]); C.lerpVectors(DOWN, FLAT, k); p.copy(C).applyMatrix4(M); N.set(e[0] * k + e[8] * (1 - k), e[1] * k + e[9] * (1 - k), e[2] * k + e[10] * (1 - k)).normalize(); q.setFromUnitVectors(UP, N);
  }
  /** Where the disc is at the body of whoever holds it, measured from his feet and from where he faces. */ private kept = { who: null as Mate | null, t: 0, p: new THREE.Vector3(), q: new THREE.Quaternion() };
  /** The hand of a student costs a whole pose. It is asked for in every frame near by and while he throws; for somebody far away, or whom nobody sees, the disc keeps its place at his body for some frames. */
  private held(m: Mate, dt: number, seen: boolean): void {
    const k = this.kept, a = m.actor, o = a.position, c = this.ctx.camera.position, d = Math.hypot(o.x - c.x, o.z - c.z), h = (-a.heading * Math.PI) / 180, small = this.ctx.quality.tier === 'mini' || this.ctx.quality.tier === 'low'; k.t -= dt;
    if (k.who !== m || k.t <= 0 || this.over > 0 || (seen && (d < (small ? 9 : 25) || (this.phase === 'wind' && d < (small ? 25 : 60))))) { this.hand(m, P, Q); k.who = m; k.t = !seen ? 0.6 : d < 25 ? 0.08 : 0.2; Q1.setFromAxisAngle(UP, -h); k.p.copy(P).sub(o).applyQuaternion(Q1); k.q.copy(Q1).multiply(Q); return; }
    Q1.setFromAxisAngle(UP, h); P.copy(k.p).applyQuaternion(Q1).add(o); Q.copy(Q1).multiply(k.q);
  }
  /** In a hand or where it flies. Whoever takes it over takes it from where it was seen last, so it never jumps. */
  private draw(dt: number, seen = true): void {
    const o = this.object!, { has } = this; if (has) { if (has === 'me') this.hand(has, P, Q); else this.held(has, dt, seen); Q.multiply(Q1.setFromAxisAngle(UP, this.disc.turned)); } else { this.disc.place(clamp(this.acc / TICK, 0, 1), o); P.copy(o.position); Q.copy(o.quaternion); }
    if (this.over > 0) { this.span = this.over; this.ease = 1; this.over = 0; this.slip.copy(this.last).sub(P); if (this.slip.length() > 2.5) this.ease = 0; this.twist.copy(Q).invert().multiply(this.lastQ); } if (this.ease > 0) { this.ease = Math.max(0, this.ease - dt / this.span); const k = this.ease * this.ease * (3 - 2 * this.ease); P.addScaledVector(this.slip, k); Q.multiply(Q1.identity().slerp(this.twist, k)); }
    o.position.copy(P); o.quaternion.copy(Q); this.last.copy(P); this.lastQ.copy(Q);
  }

  private seed = 7919; private rnd(): number { let t = (this.seed = (this.seed + 0x6d2b79f5) | 0); t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }
  private gauss(): number { return this.rnd() + this.rnd() + this.rnd() + this.rnd() - 2; }
}
/** Every way three people can take three places. */
const ORDER = [[1, 2, 3], [1, 3, 2], [2, 1, 3], [2, 3, 1], [3, 1, 2], [3, 2, 1]].map((o) => o.map((i) => i - 1));
