import * as THREE from 'three';
import type { GameContext } from '../../core/types.ts';
import { DARK, FACE, GOLD, ICE, WHITE } from '../../ui/glass.ts';
import { pick } from '../../ui/i18n.ts';
import type { Text } from '../../ui/host.ts';
import type { Actor, Board, Pane, Usable } from '../contracts.ts';
import { ROLE, type Voice } from '../talk.ts';
import { Toy } from './kit.ts';
import { Aim, gauss } from './darts/aim.ts';
import { BOARD, called, depth, lands, type Hit } from './darts/board.ts';
import { Flight, SPEED } from './darts/flight.ts';
import { Lane, Student, Visitor } from './darts/folk.ts';
import type { Lead } from './darts/flow.ts';
import { Chalk, Dart, Programs, Stand } from './darts/gear.ts';
import { BOARDED, chalked, CLICKED, FALLEN, HUNG, PADDED, PULLED, SWUNG, WIRED, type Noise } from './darts/noise.ts';
import { Scribe, WATCH } from './darts/scribe.ts';
import { BEHIND, STANCE, THROW, Thrower, type Thing } from './darts/thrower.ts';
import { NEAR, View } from './darts/view.ts';
import { ALSO, END, HINTS, LEAVING, NOT, ROUND, SAYS, THUMBS, W } from './darts/words.ts';

/** On the south terrace of the Student Center, a hedge behind the board. World metres; degrees: the way the darts fly. */
const PLACE = { x: 17.5, z: -257, heading: 345 };
/** The student throws so much faster than the visitor, who has to wait meanwhile. */ const HASTY = 1.3;
/** What somebody who plays is doing. */
type Does = 'waits' | 'comes' | 'takes' | 'ready' | 'aims' | 'throws' | 'looks' | 'goes' | 'lifts' | 'pulls' | 'backs' | 'stores';
/** What the lens shows: his aim before and after he has raised the arm, where the dart has struck, him at the board, the student's turn, all of it. */
type Shows = 'ready' | 'sharp' | 'near' | 'pull' | 'watch' | 'wide';
type Thumbs = (typeof THUMBS)[keyof typeof THUMBS];
const DEG = 180 / Math.PI, clamp = (x: number, a: number, b: number): number => (x < a ? a : x > b ? b : x), mix = (a: number, b: number, k: number): number => a + (b - a) * k, soft = (a: number, b: number, x: number): number => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
/** Which way the students go when it is over, in the lane: past the line on his left. */ const HOME = [1.4, -2, 1.75, -4.6];
const M = new THREE.Matrix4(), P = new THREE.Vector3(), SPOT: [number, number, number] = [0, 0, 0], INKY = `rgb(${DARK})`, PALE = `rgb(${WHITE})`, GILT = `rgb(${GOLD})`, ICY = `rgb(${ICE})`;

/** One of the two who play. */
class Side {
  does: Does = 'waits'; /** Seconds since. */ t = 0; total = 0; turns: number[] = []; /** Of this turn. */ hits: Hit[] = []; /** Trebles and bulls. */ marks = 0; /** Seconds until he raises the arm, and how long he aims; only the student needs them. */ pause = 0; hold = 0; /** He has let go of the button, and where the dart will strike. */ gone = false; /** His last dart has struck, and his arm comes down. */ sinks = false; readonly shot = { x: 0, y: 0 };
  /** Nobody would be hit who throws now. */ clear = true; /** He has had enough: his darts go back into the shelf. */ leaves = false; hangs = false;
  constructor(readonly who: 0 | 1, readonly doll: Visitor | Student, readonly body: Thrower, readonly darts: readonly Dart[]) {}
  is(d: Does): void { this.does = d; this.t = 0; }
  get size(): number { const e = this.doll.at.elements; return Math.hypot(e[0], e[1], e[2]) || 1; }
  /** The middle of his body when he stands behind the line. */ get line(): number { return -(BOARD.line + 0.02 + BEHIND * this.size); }
  get x(): number { return this.doll.at.elements[12]; } get z(): number { return this.doll.at.elements[14]; }
  sum(): number { let n = 0; for (const h of this.hits) n += h.points; return n; }
}
/** A dart on its way, in the board or on the ground. */
interface Fly { dart: Dart; side: Side; flight: Flight; hit: Hit; /** 0 somebody has it, 1 in the air, 2 in the board, 3 it falls or lies on the ground, 4 it hangs in the shelf. */ state: 0 | 1 | 2 | 3 | 4; still: number; hop: number }

/**
 * Three rounds of three darts, alone or against a student; another one keeps the score with chalk. The board stands on campus only while somebody plays: it is carried out when he asks for the game, and carried off when he has gone.
 * He looks past his own hand at the board; a ring as large as his scatter drifts on it with his breath. Holding the button brings the dart before the eye, letting go throws it: the same movement for the visitor and for the student (darts/thrower.ts),
 * and what counts is where the tip really sticks (darts/board.ts).
 */
export default class Darts extends Toy {
  readonly name = 'darts'; readonly lane = new Lane(); stand: Stand | null = null; me: Side | null = null; other: Side | null = null; scribe: Scribe | null = null; /** The student who still puts her darts away when the visitor has gone already. */ after: Side | null = null; private darts: Dart[] = []; readonly flies: Fly[] = []; readonly aim = new Aim(); view: View | null = null;
  round = 0; /** Whose turn it is as soon as the way is free. */ private due: Side | null = null; private n = 0; private arriving = false; private was = false; private push = 0; private over = 0; private card = false; private first = false; private hot = -1; private last: { hit: Hit; side: Side; t: number; /** What it is called and what it counts. */ says: Text } | null = null; private slow = 0; private said = 0; private faded = 0; private sits: Hit[] = []; private aspect = 1.6; private back = 0; private sky = 0;
  private people: { mine: (p: THREE.Vector3, r: number) => boolean; was: ((p: THREE.Vector3, r: number) => boolean) | null } | null = null; private listed = false; /** With his own eyes, or over his shoulder; null: as it suits the picture. */ private eyes: boolean | null = null; private owns = false; private whole = 0; private shown: Shows = 'ready'; /** Where his head is while he stands behind the line, in the lane; the lens goes by it. */ private head = new THREE.Vector3(); private headed = false; /** The same without delay, on the way to the board. */ private brow = 0;
  /** He has opened a page, or looked at something else altogether, while he was aiming: that is no throw. */ private missed = false; private clock = 0; /** What the large button on the glass says, and what it shall say as soon as no finger lies on it: one that is made anew under a finger never hears that it is let go. */ private sign: Thumbs = THUMBS.aim; private signs: Thumbs = THUMBS.aim; /** The button was down already when his turn came: that was not meant for the dart. */ private stale = false;
  private readonly nothing: Usable = { x: 0, y: 0, z: 0, reach: 0, label: () => null, use: () => undefined };

  override async init(ctx: GameContext): Promise<void> {
    await super.init(ctx); const v = ctx.events; this.ends.push(v.on('player:teleport', () => { if (this.arriving) this.set(); }), v.on('ui:mode', (e) => { if (e.mode === 'play') { if (this.me?.leaves) this.haste(true); } else { this.missed = true; this.pulls = false; this.haste(false); } })); for (const n of ['pointerup', 'pointercancel', 'blur']) { addEventListener(n, this.freed); this.ends.push(() => removeEventListener(n, this.freed)); } await this.programs.ready(ctx);
  } private readonly programs = new Programs(); private readonly ends: (() => void)[] = [];

  // ---- may one play, and where -------------------------------------------------------------------------------------------------------------
  /** Why not. */
  private why(): Text | null {
    const e = this.ctx.env, wind = Math.hypot(e.wind.x, e.wind.z); if (!this.d.props || this.d.props.field.lib.types.every((t) => t.n !== 'dart_board')) return NOT.none; if (e.weather === 'storm') return NOT.storm; if (e.rain > 0.75) return NOT.rain; if (wind > 9.5) return NOT.wind; if (e.snowCover > 0.25) return NOT.snow; if (e.snowfall > 0.35) return NOT.flakes; return null;
  }
  begin(): boolean {
    const { d } = this, no = this.why(); if (no) { d.tell(no); return false; } if (d.player.riding) { d.tell(NOT.riding); return false; } if (d.player.seated) d.player.stand();
    this.clear(); this.start({ id: 'darts', hints: HINTS, view: 'plain', still: true, thumbs: (this.sign = this.signs = THUMBS.aim), board: { title: W.name, rows: [] } }); d.interact.only = this.nothing; this.card = false; const n = ++this.n; this.come(n).catch((e: unknown) => { console.warn('darts', e); if (this.on && n === this.n) { this.fails(); d.tell(NOT.none); } }); return true;
  }
  /** He is set down there; what stands there is put up while it is dark. */
  private async come(n: number): Promise<void> {
    const h = PLACE.heading / DEG, w = this.floor(); this.lane.place(PLACE.x, w, PLACE.z, PLACE.heading); P.set(-1.05, 0, -3.05).applyMatrix4(this.lane.out); this.arriving = true; await this.goes(P.x, P.z, (h - 0.32) * DEG, w + 0.3); this.arriving = false; if (!this.on || n !== this.n) return; if (!this.me) this.set(); this.fresh(); if (this.other) this.say(SAYS.first[0], 0.5);
  }
  private floor(): number { const w = this.ctx.world; return Math.max(w.groundHeight(PLACE.x, PLACE.z), w.floorHeight(PLACE.x, PLACE.z, w.groundHeight(PLACE.x, PLACE.z) + 1.5)); }

  /** Board, stand, line, darts, people, and the lens over his shoulder. */
  private set(): void {
    const { ctx, d, lane } = this, { player, crowd } = d, f = d.props!.field, fine = ctx.quality.tier === 'high' || ctx.quality.tier === 'ultra'; this.arriving = false; this.clear();
    const s = (this.stand = new Stand(f, fine)); s.object.matrixAutoUpdate = false; s.object.matrix.copy(lane.out); ctx.scene.add(s.object); s.object.updateMatrixWorld(true); this.block(true); const best = d.core()?.save.best('darts'); if (best) s.slates[1].best(best);
    this.aspect = ctx.camera.aspect; this.first = player.firstPerson; this.eyes = this.first || null; this.owns = this.own; this.whole = 0; if (this.first) player.toggleView(); player.lent.keys = player.lent.view = true; player.keys.settle(); this.me = this.side(0, new Visitor(player, lane)); this.head.set(0, 1.62 * this.me.size, this.me.line + 0.08); this.brow = this.head.z; this.headed = false; this.shown = 'ready'; this.view = new View(this.lead('ready')); this.view.calm = d.calm(); d.cut(); if (!this.listed) { player.lenses.push(this.lens); this.listed = true; }
    crowd?.keepFree?.(PLACE.x, PLACE.z, 7); const a = this.cast('darts-1', 1.35, -2.95, -0.42), b = a && this.cast('darts-2', WATCH.x, WATCH.z, WATCH.turn); if (a) { const one = new Student(a, lane); one.a.umbrella = false; this.other = this.side(1, one); this.arm(this.other); } if (b) this.scribe = new Scribe(new Student(b, lane), s, lane, ctx.scene, new Chalk(), (p, s) => this.noise(chalked(s * 0.5), p.x, p.y, p.z, 0.5));
    this.empty = true; this.hand();
  }
  /** Somebody of the crowd, or nobody where there are no people: then he plays alone. */
  private cast(id: string, x: number, z: number, turn: number): Actor | null { P.set(x, 0, z).applyMatrix4(this.lane.out); try { return this.d.crowd?.cast?.({ id, x: P.x, z: P.z, heading: (this.lane.heading - turn) * DEG, role: 'student', bag: false }) ?? null; } catch (e) { console.warn('darts', e); return null; } }
  /** Three darts into the left hand, as if they had always been there. */
  private arm(q: Side): void { q.doll.read(); q.body.give(q.darts); q.body.left.snap((o) => { o.set(q.body.left.goal); }); q.body.carry(); q.doll.use(q.body.plan); for (const x of q.darts) x.shown(this.ctx.scene, true); }
  /** The visitor's come as soon as he has put away his umbrella, or whatever else he had in his hands. */
  private hand(): void { if (!this.empty || !this.me || !this.d.player.handsFree) return; this.empty = false; this.arm(this.me); } private empty = false;
  private side(who: 0 | 1, doll: Visitor | Student): Side {
    const f = this.d.props!.field, darts = [0, 1, 2].map((i) => new Dart(f, who, i)); doll.read(); const body = new Thrower(doll), s = new Side(who, doll, body, darts); body.laneOf = (m, out) => out.multiplyMatrices(this.lane.into, m); body.worldOf = (m, out) => out.multiplyMatrices(this.lane.out, m); body.onOff = (d, m) => this.launch(s, this.flies.find((q) => q.dart === d)!, m); body.onClick = () => this.noise(CLICKED, s.x, 1.25 * s.size, s.z, 1);
    for (const dart of darts) { this.darts.push(dart); this.flies.push({ dart, side: s, flight: new Flight(), hit: { x: 0, y: 0, ring: 'floor', number: 0, points: 0 }, state: 0, still: 0, hop: 0 }); } return s;
  }
  private world(x: number, y: number, z: number, out: THREE.Vector3): THREE.Vector3 { return out.set(x, y, z).applyMatrix4(this.lane.out); }
  /** Nobody walks through the stand, nor, when the game is over, through the beam on the ground; while it lasts his ways lead past it. */
  private block(on: boolean): void {
    const m = this.d.player.motor; if (!on) { if (this.people && m.people === this.people.mine) m.people = this.people.was; this.people = null; return; } if (this.people && m.people === this.people.mine) return; const was = m.people;
    const mine = (p: THREE.Vector3, r: number): boolean => { const a = was?.(p, r) ?? false; if (!this.stand) return a; P.copy(p).applyMatrix4(this.lane.into); if (!aside(0.76 + r, -0.12 - r, 0.86 + r)) { const into = this.on ? 0 : aside(0.3 + r, -BOARD.line - r, 0.09 - BOARD.line + r); if (!into) return a; if (into > 0.002) P.x += Math.sign(P.x || 1) * 0.012; /* it is not worth stopping for: he goes round it */ } const y = p.y; p.copy(P.applyMatrix4(this.lane.out)); p.y = y; return true; }; m.people = mine; this.people = { mine, was };
  }

  // ---- a game ---------------------------------------------------------------------------------------------------------------------------------
  /** From the beginning. Whoever is still on his way comes back first; after the first game, three times as fast. */
  private fresh(): void {
    const { me, other, stand } = this; if (!me || !stand) return; this.round = this.over = 0; this.card = false; this.skill = 0.03 + 0.013 * Math.random(); this.last = null; for (const s of [me, other]) if (s) { s.total = s.marks = 0; s.turns = []; s.hits = []; } stand.slates[0].wipe(); stand.slates[0].head(); this.due = me; if (other && other.does !== 'waits') this.haste(true); this.tell();
  }
  /** He goes to the line. */
  private turn(s: Side): void {
    this.due = null; s.hits = []; s.body.tempo = s.who ? HASTY : 1; s.is('comes'); s.doll.walk([s.who ? 0.02 : -0.02, s.line], STANCE.turn, 1.25); s.body.eyes(s.body.goal); s.body.goal.set(0, BOARD.height, 0); (s.who ? this.me : this.other)?.body.eyes(s.body.goal); /* the other one watches */ if (s.who === 0) { this.round = s.turns.length; this.aim.x = gauss() * 0.02; this.aim.y = gauss() * 0.02; this.headed = false; this.haste(false); this.look('ready', 1.5); this.signs = THUMBS.aim; this.stale = this.was; } this.tell();
  }
  private flying(s: Side): boolean { for (const f of this.flies) if (f.side === s && f.state === 1) return true; return false; }
  /** Of his, on the ground: the next one to be picked up. */
  private fallen(s: Side): Fly | null { let b: Fly | null = null; for (const f of this.flies) if (f.side === s && f.state === 3 && (!b || f.flight.pose(M).elements[14] < b.flight.pose(M).elements[14])) b = f; return b; }
  private stuck(s: Side): Fly[] { return this.flies.filter((f) => f.side === s && f.state === 2); }

  /** What each of them does next. */
  private play(s: Side, dt: number, main: boolean): void {
    const { body, doll } = s, mine = s.who === 0; s.t += dt; if (s.leaves && this.leave(s)) return; switch (s.does) {
      case 'waits': if (this.due === s && !this.card && !(mine && this.empty) && (!this.other || (mine ? this.other : this.me!).clear)) this.turn(s); break;
      case 'comes': if (doll.there && (!mine || this.d.player.handsFree)) { body.take(); this.fetch(s); } break;
      case 'ready': if (mine ? main && !this.stale : s.t > s.pause && (!this.scribe || this.scribe.aside)) { body.raise(); s.gone = false; s.is('aims'); if (mine) { this.missed = false; this.aim.held = 0; this.aim.move(gauss() * 0.011, gauss() * 0.011); this.back = 0; this.look('sharp', 0.5); } else this.target(s); } break;
      case 'aims':
        if (mine && !s.gone && this.missed && this.d.lent()) break; /* he stands still for the photograph */ if (mine && !s.gone) this.point(dt); if (!s.gone && (mine ? !main : s.t > s.hold)) { if (mine && (s.t < 0.17 || this.missed)) { body.lower(); this.aim.held = -1; s.is('ready'); this.look('ready', 0.5); break; } s.gone = true; if (mine) { const r = this.aim.release(this.d.player.keys.device === 'touch'); s.shot.x = r.x; s.shot.y = r.y; } }
        if (s.gone && s.t > (mine ? 0.36 : 0.3)) { body.loose(); s.is('throws'); this.noise(SWUNG, s.x, 1.6, s.z + 0.4, 0.5); } break;
      case 'throws': this.toward(s, dt); if (body.tau > THROW.off + 0.26 && !(mine && this.flying(s))) { s.sinks = false; s.is('looks'); } break;
      case 'looks': this.toward(s, dt); if (body.count) { if (s.t > (mine ? 0.32 : 0)) this.fetch(s); } else if (!this.flying(s)) { if (s.t > (mine ? 0.75 : 0.6)) this.toBoard(s); else if (s.t > 0.2 && !s.sinks) { s.sinks = true; body.sink(); } } break;
      case 'goes': if (doll.there) this.arrive(s); break;
      case 'backs': if (!s.clear && s.z < -1.45) s.clear = true; if (doll.there) { s.clear = true; s.is('waits'); } break;
      case 'stores': if (doll.there && !s.hangs) { s.hangs = true; body.store(this.stand!.rests.slice(s.who ? 0 : 3, s.who ? 3 : 6), (d) => { const f = this.flies.find((q) => q.dart === d)!; f.state = 4; P.setFromMatrixPosition(d.at).applyMatrix4(this.lane.into); this.noise(HUNG, P.x, P.y, P.z, 0.6); }, () => this.done(s)); } break;
    }
  }
  /** The next dart into the right hand. */
  private fetch(s: Side): void { s.is('takes'); s.body.next(() => { s.is('ready'); s.pause = Math.random() * 0.14; }); }
  /** The point the arm works to goes over to where the dart will really strike. */
  private toward(s: Side, dt: number): void { const k = 1 - Math.exp(-14 * dt), g = s.body.goal; g.x += (s.shot.x - g.x) * k; g.y += (BOARD.height + s.shot.y - g.y) * k; }
  /** The student has eyes and nerves too: he means the treble 20 or the middle, and his hand has its days. */
  private target(s: Side): void { const k = this.skill, a = Math.random() < 0.72 ? 0.103 : 0; s.shot.x = gauss() * k; s.shot.y = a + gauss() * k * 1.1; s.body.goal.set(s.shot.x * 0.5, BOARD.height + mix(a, s.shot.y, 0.5), 0); s.hold = 0.42 + Math.random() * 0.36; } /** How far beside it her darts go, metres: today, in this game. */ private skill = 0.036;
  /** The visitor's own hand: where his mouse, his finger or his thumb sends it, and what his breath makes of that. */
  private point(dt: number): void { const a = this.aim; a.update(dt); this.me!.body.goal.set(a.x + a.dx, BOARD.height + a.y + a.dy, 0); }
  private steer(): void { const k = this.d.player.keys, g = k.device === 'touch' ? 0.33 : k.device === 'pad' ? 0.15 : k.locked ? 0.52 : 0.26 /* a view that hangs on the pointer turns twice as fast */, s = this.me!; if ((s.does === 'aims' && !s.gone) || s.does === 'ready' || s.does === 'takes') { this.aim.move(-k.lookX * g, -k.lookY * g); if (s.does !== 'aims') s.body.goal.set(this.aim.x, BOARD.height + this.aim.y, 0); } k.lookX = k.lookY = k.zoom = 0; }

  /** It has just left the hand. */
  private launch(s: Side, f: Fly, m: THREE.Matrix4): void { const h = (f.hit = lands(s.shot.x, s.shot.y, this.sits, Math.random)); f.flight.begin(m, h.x, BOARD.height + h.y, depth(h), SPEED, Math.random); f.state = 1; f.still = 0; f.hop = 0; if (s.who === 0) this.d.player.keys.rumble(0.12, 0.3, 40); }
  /** Darts in the air, in the board and on the ground. */
  private fly(dt: number): void {
    for (const f of this.flies) {
      if (!f.state || f.state === 4 || f.still > 1.2) continue; const q = f.flight, v = q.step(dt); if (f.state === 1 && q.since >= 0) { if (f.hit.ring === 'floor') { f.state = 3; q.bounce(0.002, Math.random); } else f.state = 2; this.struck(f); }
      if (v > 0.3 && f.hop++ < 3) { P.setFromMatrixPosition(q.pose(M)); this.noise(FALLEN, P.x, P.y, P.z, clamp(v / 4, 0.15, 0.9)); } if (f.state === 2 && q.since > 0.7) f.still = 9; if (f.state === 3 && q.lies) f.still += dt; f.dart.at.multiplyMatrices(this.lane.out, q.pose(M)); f.dart.moved();
    }
  }
  /** It sticks, or it does not. */
  private struck(f: Fly): void {
    const { side: s, hit: h } = f; s.hits.push(h); s.total += h.points; if (h.ring === 'treble' || h.ring === 'inner' || h.ring === 'outer') s.marks++; if (h.ring !== 'floor') this.sits.push(h); this.last = { hit: h, side: s, t: 0, says: ALSO(called(h), h.points) }; this.hot = h.points >= 40 || h.ring === 'treble' ? 1.6 : -1;
    this.noise(h.ring === 'floor' ? WIRED : h.ring === 'foam' ? PADDED : BOARDED, h.x, BOARD.height + h.y, 0, h.ring === 'floor' ? 0.45 : 0.42); if (s.who === 0) { this.look('near', 0.4); this.back = 0.95; this.d.player.keys.rumble(0.35, 0.15, 60); } if (!s.leaves) this.react(s, h); if (s.hits.length === 3) { s.turns.push(s.sum()); if (!s.leaves) this.jot(s); if (this.me && !s.leaves && this.round === 2 && s.who === 1) this.over = 1.6; } this.tell();
  }
  /** The new total on the slate: whoever keeps the score goes there as soon as the third dart has struck, and is out of the way before the thrower arrives. */
  private jot(s: Side): void { const l = this.stand!.slates[0]; l.jot(s.who, s.turns.length - 1, s.total); if (!this.scribe) l.flush(); }
  /** Is there room before the slate? Nobody steps on a dart that lies there. */
  private roomy(): boolean { if (this.other?.does === 'stores') return false; for (const f of this.flies) if (f.state === 3 && f.flight.pose(M).elements[12] > 0.05) return false; return true;
  }

  // ---- to the board and back --------------------------------------------------------------------------------------------------------------------
  /** All three thrown: what lies on the ground first, then to the board. */
  private toBoard(s: Side): void {
    const side = s.who ? 1 : -1, to = this.spot(s); s.clear = false; s.body.tempo = s.who ? 1.1 : 1; s.is('goes'); s.body.carry(); s.body.eyes(s.body.goal); s.doll.walk([0.6 * side, -2.42, 0.42 * side, Math.min(-1.5, to[1] - 0.25), to[0], to[1]], 0, 1.45); if (s.who === 0) { this.look('pull', 2.1); this.signs = THUMBS.skip; }
    if (!s.leaves && s.turns.length && this.me) this.due = s.who === 0 && this.other ? this.other : this.me.turns.length < 3 ? this.me : null; this.tell();
  }
  /** Where he stands for what he has to do next: before a dart on the ground, or before the board. */
  private spot(s: Side): [number, number] { const f = this.fallen(s), k = mix(1, s.size, 0.6); if (f) { const e = f.flight.pose(M).elements; return [e[12] + 0.13 * k, Math.min(e[14] - 0.4 * k, -0.42)]; } const [x, z] = s.body.before(this.stuck(s).map((q) => q.hit), BOARD.height); return [clamp(x, -0.12, this.scribe ? 0.08 : 0.3 /* beside him somebody writes, and needs room for an elbow */), z]; }
  private arrive(s: Side): void {
    const f = this.fallen(s); if (!f) { this.strip(s); return; } if (!f.flight.lies) return; s.is('lifts'); s.body.lift(f.dart, f.flight.pose(new THREE.Matrix4()), () => { f.state = 0; f.still = 0; }, () => { s.is('goes'); if (!this.fallen(s) && !this.stuck(s).length) { this.finished(s); return; } const to = this.spot(s); s.doll.walk(to, 0, 1.2); });
  }
  /** Pulls them out, the lowest first, so that no hand has to pass between the others. */
  private strip(s: Side): void {
    s.is('pulls'); const l = this.stuck(s).sort((a, b) => a.hit.y - b.hit.y), list = l.map((f) => ({ dart: f.dart, m: f.flight.pose(new THREE.Matrix4()) }));
    s.body.pull(list, (d) => { const f = this.flies.find((q) => q.dart === d)!; f.state = 0; this.noise(PULLED, f.hit.x, BOARD.height + f.hit.y, 0, 0.7); const i = this.sits.indexOf(f.hit); if (i >= 0) this.sits.splice(i, 1); }, () => this.finished(s));
  }
  private finished(s: Side): void { if (s.leaves) s.is('waits'); else this.away(s); }
  private away(s: Side): void {
    const side = s.who ? 1 : -1; s.is('backs'); s.body.carry(); if (this.other) s.doll.walk([0.5 * side, -1.4, 0.8 * side, -2.4, 1.35 * side, -2.9], -side * 0.42, 1.45); else s.doll.walk([0.55 * side, -1.5, 0.6 * side, -2.4, -0.02, s.line], STANCE.turn, 1.45); if (s.who === 0) this.look(this.other ? 'watch' : 'ready', 1.7);
  }
  /** Nods, claps, shrugs. */
  private react(s: Side, h: Hit): void {
    const o = s.who ? null : this.other, great = h.points >= 50 || (h.ring === 'treble' && h.points >= 45), poor = h.ring === 'floor' || h.ring === 'foam', t = this.scribe; if (great) { if (t?.aside) this.soon(0.35, () => { if (t.aside) void t.doll.actor.move('clap'); }); if (o) this.soon(0.45, () => o.body.feel('glad', 1.8)); if (this.said < 3 && o) this.say(h.number === 25 ? SAYS.bull[0] : h.points === 60 ? SAYS.treble[0] : SAYS.treble[1], 0.9); }
    else if (poor) { if (s.who) this.soon(0.55, () => s.body.feel('rueful', 1.5)); if (this.said < 2 && this.other && Math.random() < 0.6) this.say(s.who ? SAYS.own[0] : SAYS.miss[0], 1); } else if (h.points >= 30 && t?.aside) this.soon(0.4, () => { if (t.aside) void t.doll.actor.move('nod'); });
  }
  private soon(s: number, f: () => void): void { const n = this.n; this.d.core()?.later(s, () => { if (this.on && n === this.n) f(); }); }
  private say(l: Text, wait: number): void { this.said++; const a = (this.other?.doll as Student | undefined)?.actor; if (!a) return; const v = new THREE.Vector3(), by: Voice = { name: ROLE.student, actor: a, head: () => (a.alive ? a.head(v) : null) }; this.soon(wait, () => { if (!this.card) this.d.core()?.speech.remark(by, l); }); }
  private noise(make: Noise, x: number, y: number, z: number, gain: number): void { const p = this.world(x, y, z, new THREE.Vector3()); this.sound({ make, position: { x: p.x, y: p.y, z: p.z }, gain, near: 3 }); }

  /** The numbers at the edge of the picture. */
  private tell(): void {
    const { me, other, last } = this; if (!me || !this.on) return; const now = other && other.does !== 'waits' && other.does !== 'backs' && me.clear ? other : me, rows: { label: Text; value: string; hot?: boolean }[] = [{ label: W.you, value: String(me.total), hot: this.hot > 0 && last?.side === me }]; if (other) rows.push({ label: W.them, value: String(other.total), hot: this.hot > 0 && last?.side === other });
    rows.push({ label: W.turn, value: String(now.sum()) }); const b: Board = { title: ROUND(this.round + 1, 3 - now.hits.length), rows, note: me.leaves ? W.home : last && last.t < 6 ? last.says : this.mine(me) ? W.aim : W.skip }; this.counts(b);
  }
  /** It is his turn: the button throws, and nothing runs faster. */
  private mine(s: Side): boolean { const d = s.does; return d === 'comes' || d === 'takes' || d === 'ready' || d === 'aims' || d === 'throws' || d === 'looks'; }
  /** What has come out of it. */
  private result(): void {
    const { me, other } = this, core = this.d.core(); if (!me || !core) return; this.card = true; this.haste(false); const best = core.save.beat('darts', me.total), top = Math.max(0, ...me.turns), line = !other ? END.alone : me.total > other.total ? END.won : me.total === other.total ? END.even : me.total < 60 ? END.far : other.total - me.total > 30 ? END.less : END.lost; if (best && this.stand) { this.stand.slates[1].wipe(); this.stand.slates[1].best(me.total); }
    core.show({ name: W.name, line, figures: [{ label: W.total, value: String(me.total), best }, { label: W.best, value: String(top) }, { label: W.good, value: String(me.marks) }, ...(other ? [{ label: W.theirs, value: String(other.total) }] : [])], choices: [{ text: W.again, go: () => this.fresh() }, { text: W.stop, go: () => { this.quit(); } }] });
  }

  // ---- the end -----------------------------------------------------------------------------------------------------------------------------------
  override get storing(): boolean { return !!this.me?.leaves; }
  /** What is his is fetched and hung into the shelf first, three times as fast; asked for a second time, or when he is somewhere else already, he is free at once. The card with the result goes with the game: nothing on it would answer any more. */
  override quit(cut = false): boolean {
    const { me, other } = this; if (this.card) { this.card = false; (this.d.core() as { results?: { drop(): void } } | null)?.results?.drop(); } if (!this.on || cut || !me || !this.stand || me.leaves || this.arriving) return super.quit(cut); this.due = null; this.over = 0; me.leaves = true; if (other) other.leaves = true; this.shows({ hints: LEAVING }); this.signs = THUMBS.skip; this.haste(true); this.look('wide', 1.4); this.tell(); return true;
  }
  /** He has had enough: what he is about is brought to a proper end, what is out is fetched, and all of it goes into the shelf. Returns true while nothing else is to be done. */
  private leave(s: Side): boolean {
    const { body } = s; if (s.does === 'stores' || s.does === 'goes' || s.does === 'lifts' || s.does === 'pulls') return false; if ((s.does === 'throws' || s.does === 'looks') && (this.flying(s) || body.tau < THROW.off + 0.26)) return false;
    if (s.does === 'aims') { if (s.gone) return false; body.lower(); if (s.who === 0) this.aim.held = -1; s.is('ready'); return true; } if (!body.idle) return true; if (this.fallen(s) || this.stuck(s).length) this.toBoard(s); else if (!body.count && !body.armed) this.done(s); else if (!s.who || !this.scribe || this.scribe.aside) this.toShelf(s); return true;
  }
  /** The visitor's place in the shelf is on the right door, the student's on the left one. */
  private toShelf(s: Side): void { const side = s.who ? 1 : -1, z = s.z; s.body.tempo = s.who ? 1.1 : 1; s.is('stores'); s.hangs = false; s.clear = false; s.body.carry(); const to = s.who ? [0.66, -0.52] : [-0.46, -0.52]; s.doll.walk(z < -1.9 ? [0.7 * side, -2.3, ...to] : to, s.who ? 0.12 : -0.12, 1.45); }
  private done(s: Side): void { if (s === this.me) super.quit(false); else this.let(s); }
  /** Whoever has kept the score is not needed any more; from the slate he goes without a wave. */
  private frees(now: boolean): void { const s = this.scribe; if (!s) return; const idle = s.aside; s.off(); this.scribe = null; this.dismiss(s.doll, now, idle ? 'wave' : null); }
  /** The student has nothing more to do here. */
  private let(s: Side, now = false): void { s.body.drop(); this.dismiss(s.doll as Student, now, 'nod'); if (this.after === s) this.after = null; if (this.other === s) this.other = null; }
  /** Whoever goes says goodbye to the visitor and is led past the beam on the ground, of which the crowd knows nothing; from there everybody finds his own way. */
  private dismiss(q: Student, now: boolean, how: 'wave' | 'nod' | null): void { if (now || !q.actor.alive) { q.actor.release(); return; } if (how) { q.stare('player'); void q.actor.move(how); } this.parting.push({ doll: q, t: how === 'wave' ? -1.9 : how ? -1.1 : -0.01 }); } private readonly parting: { doll: Student; t: number }[] = [];
  private part(dt: number): void { for (let i = this.parting.length - 1; i >= 0; i--) { const p = this.parting[i], q = p.doll, was = p.t; p.t += dt; if (was < 0 && p.t >= 0) q.walk(HOME, 0, 1.3); q.step(dt); if (p.t > 7 || (p.t > 0.1 && q.far < 0.9) || !q.actor.alive) { q.actor.release(); this.parting.splice(i, 1); } } }
  protected end(cut: boolean): void {
    const { d, me } = this, { player, interact, crowd } = d; this.haste(false); this.arriving = false; this.due = null; player.lent.keys = player.lent.view = false; player.keys.settle(); player.keys.touchMain(false); if (interact.only === this.nothing) interact.only = null; if (me) { me.body.drop(); (me.doll as Visitor).halt(); } player.use(null); player.aim(false); this.solid(0); this.frees(cut); crowd?.keepFree?.(PLACE.x, PLACE.z, 0);
    if (this.first && !player.firstPerson) player.toggleView(); this.first = false; if (!cut && me) player.yaw = this.lane.heading; if (cut) this.clear(); else { if (this.stand) this.stand.mask.visible = false; /* seen from far away it would come too near to the face of the boards */ this.view?.leave(0.9); for (const f of this.flies) if (!f.state && f.side === me) f.dart.shown(this.ctx.scene, false); if (this.other) { this.after = this.other; this.after.leaves = true; } } this.me = this.other = null; this.last = null; this.slow = 3;
  }
  /** Nothing of it stands on the terrace any more. */
  private clear(): void { if (this.view) this.near(); if (this.after) this.let(this.after, true); if (this.other) this.let(this.other, true); this.frees(true); for (const p of this.parting) p.doll.actor.release(); this.parting.length = 0; this.block(false); this.stand?.dispose(); this.stand = null; for (const x of this.darts) x.dispose(); this.darts.length = this.flies.length = this.sits.length = 0; this.view = null; this.eyes = null; this.nobody = false; }
  /** He has gone: the stand is carried off as soon as nobody can see it. */
  private tidy(dt: number): void {
    if ((this.slow -= dt) > 0) return; this.slow = 0.5; const c = this.ctx.camera, e = c.matrixWorld.elements, p = this.lane.out.elements, dx = p[12] - c.position.x, dz = p[14] - c.position.z, l = Math.hypot(dx, dz) || 1, ahead = -(e[8] * dx + e[10] * dz) / l; if (l > 90 || (l > 24 && ahead < 0.3)) this.clear();
  }
  override dispose(): void { super.dispose(); for (const f of this.ends) f(); this.clear(); this.programs.dispose(); const l = this.d.player.lenses, i = l.indexOf(this.lens); if (i >= 0) l.splice(i, 1); }

  // ---- every frame ----------------------------------------------------------------------------------------------------------------------------------
  private get fast(): boolean { return this.ctx.time.haste !== undefined; }
  private haste(on: boolean): void { if (on || this.fast) this.ctx.time.haste = on ? 3 : undefined; }
  /** Should anything in here fail, he is not left behind with his hands tied on a campus that runs three times as fast: the game is over then, and the engine says what was wrong. */
  update(dt: number): void { try { this.live(dt); } catch (e) { this.fails(); throw e; } }
  private fails(): void { this.haste(false); try { if (this.on) super.quit(true); else this.clear(); } catch (e) { console.warn('darts', e); } }
  private live(dt: number): void {
    if (this.listed && (!this.view || (!this.on && this.view.over))) { this.near(); const l = this.d.player.lenses, i = l.indexOf(this.lens); if (i >= 0) l.splice(i, 1); this.listed = false; } if (dt <= 0 || !this.stand) return; const { now } = this.ctx.time; if (now - this.clock > 1) this.missed = true; this.clock = now; this.block(true);
    this.part(dt); const { me, after } = this; if (after) { after.doll.step(dt); after.body.read(dt); this.fly(dt); this.play(after, dt, false); if (this.after) after.body.step(dt); } if (!this.on || !me) { if (!this.on) this.tidy(dt); return; }
    const { other, scribe } = this, keys = this.d.player.keys, lent = this.d.lent(), pulls = this.pulled(dt), main = (keys.mainHeld || pulls) && !this.card && !lent, press = main && !this.was; this.was = main; if (!main) { this.stale = false; if (this.sign !== this.signs && !keys.mainHeld) this.shows({ thumbs: (this.sign = this.signs) }); } this.aspect = this.ctx.camera.aspect; if (press && !this.mine(me) && !me.leaves) this.haste(!this.fast); if (!lent) this.steer();
    this.hand(); me.doll.step(dt); me.body.read(dt); if (other) { other.doll.step(dt); other.body.read(dt); } this.fly(dt); this.play(me, dt, main); if (!this.on) return; if (this.other) this.play(this.other, dt, false); me.body.step(dt); this.other?.body.step(dt); scribe?.step(dt, scribe.idle || this.roomy());
    if (this.last) this.last.t += dt; if (this.hot > 0 && (this.hot -= dt) <= 0) this.tell(); if (this.back > 0 && (this.back -= dt) <= 0 && (me.does === 'takes' || me.does === 'ready')) this.look('ready', 0.6); if (!this.other && !me.leaves && !this.card && me.turns.length === 3 && me.does === 'waits' && !this.over) this.over = 0.3; if (this.over > 0 && (this.over -= dt) <= 0) { this.over = 0; this.result(); }
    this.measure(dt); this.seen(dt); this.shut(dt); if ((this.sky += dt) > 2) { this.sky = 0; if (Math.hypot(me.x, me.z) > 15) { super.quit(true); return; } /* he has been set down somewhere else in the very moment in which he arrived here */ const no = me.leaves || this.card ? null : this.why(); if (no) { this.d.tell(no); this.quit(); } }
  }
  /**
   * Where nothing holds the pointer, on a tablet with a trackpad or in a page inside another one, the button of the mouse turns the view and is the main key only when it rests on its place for a moment (src/player/input.ts). With a dart in the hand
   * one does both at once: here it counts as soon as it is down, once it is known that nothing will hold the pointer, and until it is let go, even if the pointer is caught in the meantime. It is one press, and so it is one dart.
   */
  private pulled(dt: number): boolean { const k = this.d.player.keys; if ((k as unknown as { drag?: boolean }).drag) { this.hung += dt / (this.ctx.time.haste ?? 1); if (this.hung > 0.25) this.bare = true; return (this.pulls = this.bare); } this.hung = 0; if (k.locked) this.bare = false; return this.pulls && k.locked; } /** Seconds the button has been down like that; whether it is known that nothing holds the pointer here; and whether it is still the same press. */ private hung = 0; private bare = false; private pulls = false;
  /** The button is let go, or the window is not the one he works in any more: that was no throw. */
  private freed = (e: Event): void => { if ((e as PointerEvent).pointerType === 'touch') return; this.pulls = false; if (e.type === 'blur' && this.d.player.keys.device === 'mouse') this.missed = true; };
  /** Where his head is, without its small movements. */
  private measure(dt: number): void { const s = this.me; if (!s || (s.does !== 'ready' && s.does !== 'aims' && s.does !== 'takes')) return; const f = this.d.player.figure as { frame?(of: 'head', out: THREE.Matrix4): THREE.Matrix4 } | null; if (!f?.frame) return; P.setFromMatrixPosition(f.frame('head', M)).applyMatrix4(this.lane.into); P.y += 0.085 * s.size; this.brow += (P.z - this.brow) * (1 - Math.exp(-14 * dt)); if (!this.headed) { this.headed = s.t > 0.3; this.head.lerp(P, 1 - Math.exp(-6 * dt)); } else this.head.lerp(P, 1 - Math.exp(-1.6 * dt)); }
  /** Leaning on the keys that walk: he wants to go. */
  private shut(dt: number): void { const k = this.d.player.keys, on = Math.hypot(k.moveX, k.moveY) > 0.5 && !this.card && !this.me!.leaves; this.push = on ? this.push + dt : Math.max(0, this.push - 3 * dt); if (this.push > 1.5) { this.push = 0; this.quit(); } }
  protected override action(a: string): void { if (a === 'view') { this.eyes = !this.own; this.look(this.shown, 0.45); } }
  override button(id: string, down: boolean): void { if (id === 'throw') this.d.player.keys.touchMain(down); }

  // ---- the lens --------------------------------------------------------------------------------------------------------------------------------------
  private lens = (dt: number): void => { const v = this.view; if (!v) return; if (this.d.lent() || !this.d.player.cameraEnabled) { this.near(); return; } v.calm = this.d.calm(); v.update(dt / (this.ctx.time.haste ?? 1), this.ctx.camera, this.lane.out); };
  /** The picture begins where it does otherwise. */ private near(): void { const c = this.ctx.camera; if (c.near !== NEAR) { c.near = NEAR; c.updateProjectionMatrix(); } }
  private look(w: Shows, seconds: number): void { const v = this.view; if (v) v.beyond = this.own && (w === 'ready' || w === 'sharp') && (this.shown === 'watch' || (v.beyond !== null && v.left > 0)) ? this.brow + 0.18 : null; this.shown = w; this.owns = this.own; v?.follow(this.lead(w), seconds); if (this.view?.calm) this.d.cut(); }
  /** On a picture that is held upright there is no room beside his head: there he looks with his own eyes unless he wants it otherwise. */
  private get own(): boolean { return this.eyes ?? this.aspect < 0.9; }
  /** With the lens before his own eyes his figure must not dissolve: he wants to see his hand. On the way there and back, through his head, it does. */
  private seen(dt: number): void { if (this.own !== this.owns) this.look(this.shown, 0.4); const w = this.shown, on = this.owns && !this.d.lent() && (w === 'ready' || w === 'sharp' || w === 'near') && (this.whole > 0.5 || (this.view?.left ?? 1) < 0.1); this.whole = this.view?.calm ? +on : clamp(this.whole + (on ? 5 : -9) * dt, 0, 1); this.solid(this.whole); const n = this.d.lent() && ((this.d.player.figure as unknown as { gone?: number } | null)?.gone ?? 0) > 16; if (n !== this.nobody) { this.nobody = n; for (const f of this.flies) if (f.side === this.me) f.dart.object.visible = !n || f.state > 0; } }
  /** In photo mode with the lens where his head is: there he is not drawn, and no dart hangs in the air either. */ private nobody = false;
  private solid(k: number): void { const f = this.d.player.figure as { solid?: number } | null; if (f) f.solid = k; }
  /** 0 held upright … 1 as wide as a screen. */ private get broad(): number { return soft(0.62, 1.45, this.aspect); }
  private lead(w: Shows): Lead {
    const own = this.own, a = this.aim; switch (w) {
      case 'ready': return (o) => { if (own) this.sight(o, 22.5, a.x, a.y, 0.12); else this.past(o, 18, a.x, a.y, 0.08); }; case 'sharp': return (o) => { if (own) this.sight(o, 20, a.x, a.y, 0.16); else this.past(o, 15.4, a.x, a.y, 0.1); };
      case 'near': { const h = this.last?.hit, x = h?.x ?? 0, y = h?.y ?? 0; return (o) => { if (own) this.sight(o, 15, x, y, 0.5); else this.past(o, 12.5, x, y, 0.4); }; }
      case 'pull': return (o) => { const b = this.broad; put(o, mix(-1.0, -1.3, b), mix(1.82, 1.75, b), mix(-2.15, -1.95, b), mix(0.02, 0.1, b), mix(1.5, 1.55, b), -0.15, mix(50, 36, b)); };
      case 'watch': return (o) => { const b = this.broad; put(o, mix(-0.85, -0.9, b), mix(1.82, 1.75, b), mix(-5, -4.6, b), mix(0.42, 0.2, b), mix(1.28, 1.3, b), 0, mix(54, 31, b)); };
      case 'wide': return (o) => { const b = this.broad; put(o, mix(-1.5, -2.35, b), mix(1.75, 1.66, b), mix(-5.2, -4.6, b), mix(0, 0.1, b), mix(1.18, 1.2, b), mix(-0.6, -0.7, b), mix(48, 33, b)); };
    }
  }
  /** Behind his right shoulder, so far aside that his head does not hide the board. `f`: degrees from the lower to the upper edge on a wide screen; upright, the board takes four fifths of the breadth. */
  private past(o: Float64Array, f: number, x: number, y: number, k: number): void {
    const b = this.broad, e = this.head; put(o, e.x + mix(-0.36, -0.66, b), e.y + mix(0.3, 0.1, b), e.z - mix(1.9, 1.3, b), mix(0.035, 0.13, b) + x * k, BOARD.height - mix(0.02, 0.04, b) + y * k, 0, f); this.upright(o, 0.7, f / 15.4);
  }
  /**
   * With his own eyes, over the dart: on a wide picture his hand is at the lower right, on a narrow one below the board. The lens hangs a little behind him, for from the place of the eyes themselves a hand is larger than the board;
   * what is before it up to his nose, his head that is, is left out of the picture.
   */
  private sight(o: Float64Array, f: number, x: number, y: number, k: number): void { const b = this.broad, e = this.head, back = 0.45; put(o, e.x + mix(-0.05, 0.075, b), e.y + mix(0.155, 0.065, b), this.brow - back, x * k, BOARD.height - mix(0.03, 0.05, b) + y * k, 0, f, back + 0.18); this.upright(o, 0.78, f / 20); }
  /** On a narrow picture the board fits the breadth, not the height; `share`: so much of it. */
  private upright(o: Float64Array, share: number, k: number): void { o[6] = Math.max(o[6], 2 * Math.atan(((0.2255 / share) * k) / (Math.max(0.3, this.aspect) * -o[2])) * DEG); }

  // ---- on the glass ----------------------------------------------------------------------------------------------------------------------------------
  override paint(p: Pane, dt: number): boolean {
    const { me } = this; if (!me || this.card || !this.stand) return this.wipe(); const aims = me.does === 'aims' && !me.gone, rests = me.does === 'ready' || me.does === 'takes'; this.faded += ((aims ? 1 : rests && !me.leaves ? 0.45 : 0) - this.faded) * (1 - Math.exp(-(aims ? 9 : 7) * dt)); const g = this.glass(p), { c } = g;
    if (this.faded > 0.02) { const q = me.body.goal; let s = g.at(...this.see(q.x, q.y, 0)); if (s) { const x = s.x, y = s.y; s = g.at(...this.see(q.x + this.aim.spread, q.y, 0)); const r = s ? Math.max(4, Math.hypot(s.x - x, s.y - y)) : 6; c.beginPath(); c.arc(x, y, r, 0, Math.PI * 2); c.globalAlpha = 0.4 * this.faded; c.strokeStyle = INKY; c.lineWidth = 4.2; c.stroke(); c.globalAlpha = this.faded; c.strokeStyle = GILT; c.lineWidth = 1.8; c.stroke(); c.beginPath(); c.arc(x, y, 1.9, 0, Math.PI * 2); c.globalAlpha = 0.6 * this.faded; c.fillStyle = INKY; c.fill(); c.beginPath(); c.arc(x, y, 1.3, 0, Math.PI * 2); c.globalAlpha = this.faded; c.fillStyle = PALE; c.fill(); c.globalAlpha = 1; } }
    const l = this.last; if (l && l.t < 2.4) { const a = soft(0, 0.15, l.t) * (1 - soft(1.9, 2.4, l.t)), s = g.at(...this.see(0, BOARD.height - 0.262, 0)); if (s) this.word(c, pick(l.says), s.x, s.y + g.u, g.u * 1.12, a, 'center', l.hit.points >= 40 ? GILT : PALE); }
    if (this.fast) this.word(c, '3×', g.w - g.pads.r - g.u * 1.4, g.top + g.pads.t + g.u * 2.2, g.u * 1.25, 0.95, 'right', GILT); if (this.push > 0.35) { const a = soft(0.35, 0.55, this.push), y = g.h - g.pads.b - g.u * 5; this.word(c, pick(W.leave), g.w / 2, y, g.u, a, 'center', PALE); c.globalAlpha = 0.9 * a; c.fillStyle = ICY; c.fillRect(g.w / 2 - g.u * 4, y + g.u * 0.6, g.u * 8 * clamp((this.push - 0.35) / 1.15, 0, 1), 3); c.globalAlpha = 1; } return true;
  }
  /** Like `Glass.say`, but its colours and letters are not put together anew in every picture. */
  private word(c: CanvasRenderingContext2D, s: string, x: number, y: number, size: number, a: number, align: CanvasTextAlign, colour: string): void {
    if (a <= 0.01) return; let font = this.fonts.get(size); if (!font) this.fonts.set(size, (font = `600 ${size.toFixed(1)}px ${FACE}`)); c.font = font; c.textAlign = align; c.lineWidth = Math.max(2.4, size * 0.2); c.globalAlpha = 0.62 * a; c.strokeStyle = INKY; c.strokeText(s, x, y); c.globalAlpha = a; c.fillStyle = colour; c.fillText(s, x, y); c.globalAlpha = 1;
  } private readonly fonts = new Map<number, string>();
  private see(x: number, y: number, z: number): [number, number, number] { const p = P.set(x, y, z).applyMatrix4(this.lane.out); SPOT[0] = p.x; SPOT[1] = p.y; SPOT[2] = p.z; return SPOT; }
}
/** Out of a rectangle of the lane if `P` is in it, half as wide as `hx`: over its nearest side. Returns how far it was in it. */
function aside(hx: number, z0: number, z1: number): number { const dx = hx - Math.abs(P.x); if (dx <= 0 || P.z <= z0 || P.z >= z1) return 0; const front = P.z - z0, back = z1 - P.z; if (dx < front && dx < back) { P.x += Math.sign(P.x || 1) * dx; return dx; } P.z = front < back ? z0 : z1; return Math.min(front, back); }
function put(o: Float64Array, x: number, y: number, z: number, lx: number, ly: number, lz: number, fov: number, near = NEAR): void { o[0] = x; o[1] = y; o[2] = z; o[3] = lx; o[4] = ly; o[5] = lz; o[6] = fov; o[7] = near; }
export type { Thing };
