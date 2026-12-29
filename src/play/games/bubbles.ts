import * as THREE from 'three';
import type { GameContext } from '../../core/types.ts';
import { SHOTS } from '../../player/camera.ts';
import type { Spot3, Usable } from '../contracts.ts';
import type { Core } from '../play.ts';
import { Acts } from './bubbles/acting.ts';
import { Drift } from './bubbles/drift.ts';
import { Eyes } from './bubbles/eyes.ts';
import { Film } from './bubbles/film.ts';
import { Folk, type Crowd, type Life } from './bubbles/folk.ts';
import { Look } from './bubbles/look.ts';
import { clamp, soft } from './bubbles/moving.ts';
import * as S from './bubbles/noise.ts';
import { Things, WAND } from './bubbles/things.ts';
import * as W from './bubbles/words.ts';
import { Toy } from './kit.ts';

/** So many may be in the air; how large the picture all round is that they mirror, and how many frames pass until it is looked at again; how many people about look after them at the same time. */
const TIERS: Record<string, { room: number; wide: number; every: number; plain: boolean; folk: number }> = { ultra: { room: 150, wide: 512, every: 3, plain: false, folk: 4 }, high: { room: 150, wide: 512, every: 4, plain: false, folk: 4 }, medium: { room: 60, wide: 256, every: 6, plain: true, folk: 3 }, low: { room: 45, wide: 256, every: 8, plain: true, folk: 2 }, mini: { room: 32, wide: 128, every: 10, plain: true, folk: 1 } };
/** Nothing else is offered while E is his breath. */ const NOBODY: Usable = { x: 0, y: 0, z: 0, reach: 0, label: () => null, use: () => undefined };
const wrap = (a: number): number => Math.atan2(Math.sin(a), Math.cos(a)), /** Within so many metres of him the air flows round people. */ ROUND = 9;
const V = new THREE.Vector3(), U = new THREE.Vector3(), H = new THREE.Matrix4(), COSTS = new Float32Array(27), VIEW = { near: 0, aside: 0, off: 0 }, /** So far the way he blows must be from the line of sight, radians, or his head hides it. */ CLEAR = 1.02;

/**
 * Soap bubbles. The quietest of the games: a little bottle from the side pocket of the bag, a wand, and what the wind does with it. One key: tapped, a string of small ones; held, a single large one that grows as long as it is held, or until it is too large.
 * What he does with his hands is in acting.ts, the film in the ring in film.ts, the way through the air in drift.ts, how it looks in look.ts.
 */
export default class Bubbles extends Toy {
  readonly name = 'bubbles'; look!: Look; acts!: Acts; drift!: Drift; film!: Film; folk!: Folk; private eyes!: Eyes; private things!: Things; private made = ''; private seen = false; private offs: (() => void)[] = [];
  /** waits for empty hands; takes everything out; nothing to do; the ring goes up; he blows; the ring is still there; the ring goes into the bottle; everything goes back. */ phase: 'waits' | 'takes' | 'idle' | 'rises' | 'blows' | 'after' | 'dips' | 'puts' = 'waits'; private t = 0; private T = 0;
  /** The finger on the glass; the key in the last picture; what he has asked for and not got yet: since when, and whether it was let go again. */ private finger = false; private was = false; private wish: { t: number; up: boolean } | null = null;
  private level = 1; private slow = 0; private crowdT = 0; private near = new Float32Array(48); private lost = 0; private name0 = -1; private told = false; private n = 0; /** So many may be heard bursting now; one more every second or so. */ private pops = 4; private breath = new S.Breath(); private shownSize = -1; private hot = 0; /** So fast he goes at most: whoever has an open bottle in his hand does not run, and whoever blows goes slowly, but nobody slows down from one step to the next. */ private pace = 3.1; /** Seen from outside: which side he faces in the picture (1: right, −1: left; 0: he does not stand for it), the way he turns to, and how far he has come with that. */ private side = 0; private to = 0; private way = 0; private wayV = 0; /** The lens that comes nearer: whether it does; how near it was and what it was given last; how far it has set out, 0 … 1, and to which side; metres behind him and to his right, and how fast they change. */ private lens = { on: false, own: 1, put: 1, zoom: 1, e: 0, k: 0, d: 0, dv: 0, s: 0, sv: 0 }; /** The view goes after what he has just let go: whether it does, out of his own eyes or not, and since when it has nothing to do any more; where it began, radians; seconds since something left the ring; whether there is one that he looks after; whether the wind brings it back to him; which way that one goes, m/s; the place the lens turns to. */ private trail = { on: false, own: false, rest: 0, from: 0, t: 99, any: false, back: false, vx: 0, vz: 0, at: { x: 0, y: 0, z: 0 } }; private trails = (): Spot3 | null => (this.trail.on ? this.trail.at : null); /** The wind blew in his face when he let it go. */ private against = false; private note: keyof typeof W.NOTE | '' = ''; private noteT = 0; private said = new Set<string>(); private shake = 0; private buzz = 0;

  override async init(ctx: GameContext): Promise<void> {
    await super.init(ctx); if (!this.d.props) return; this.things = new Things(this.d.props.field, ctx.scene); this.acts = new Acts(this.d.player, this.things); this.drift = new Drift(150, ctx.world); this.film = new Film(this.drift); this.folk = new Folk(this.drift, this.d.crowd as Crowd | undefined, this.d.systems.life as Life | undefined); this.eyes = new Eyes(this.d.player, ctx); this.wires(); await this.dress();
    this.offs.push(ctx.events.on('quality:changed', () => void this.dress()), ctx.events.on('player:teleport', () => { if (!this.on) { this.settles(); this.gone(); } this.look.forget(); })); void this.dress(); // another picture may have been chosen while it was being loaded
  }
  /** Drawn as finely as this device can afford. */
  private async dress(): Promise<void> {
    const { tier } = this.ctx.quality, q = TIERS[tier] ?? TIERS.medium; this.drift.room = q.room; this.folk.most = q.folk; const key = `${q.wide} ${q.every} ${q.plain}`; if (key === this.made) return; this.made = key; const l = new Look(this.ctx.renderer, 220, q.wide, q.every, q.plain); l.sky = () => this.ctx.scene.environment; l.man = 1; await l.ready(); if (key !== this.made) { l.dispose(); return; } const old = this.look as Look | undefined; if (this.seen) { this.d.over?.(old!, false); this.d.over?.(l, true); } this.look = l; old?.dispose();
  }
  private wires(): void {
    const { acts, film, drift } = this, at = (): THREE.Vector3 => acts.ring; acts.drawn = () => { film.dip(); this.level = Math.max(0.55, this.level - 0.012); this.sound({ make: S.LIFTED, position: at(), gain: 0.5, near: 1.2 }); this.drops(2); };
    acts.dipped = () => { film.drop(); this.sound({ make: S.DIPPED, position: at(), gain: 0.6, near: 1.2 }); }; acts.shaken = () => { this.sound({ make: S.SHAKEN, position: at(), gain: 0.5, near: 1.2 }); film.drop(); this.drops(9, 1.1); };
    acts.heard = (what) => { const m = what === 'twist' ? S.TWISTED : what === 'off' ? S.UNCAPPED : what === 'in' ? S.SHEATHED : null; if (m) this.sound({ make: m, position: at(), gain: 0.5, near: 1.2 }); else this.sound({ sample: 'cloth', position: this.ctx.player.position, gain: 0.3 }); };
    film.freed = (r, small) => { this.n++; this.trail.t = 0; { const { wind } = this.ctx.env, { axis } = acts; this.trail.back = (wind.x * axis.x + wind.z * axis.z) * 0.31 < -0.28; if (this.trail.back && this.d.player.firstPerson) this.against = true; } if (!small) { this.lost = 0; this.name0 = -1; if (r > 0.05) this.folk.lifts(acts.ring.x, acts.ring.y, acts.ring.z); } else this.lost = Math.min(this.lost, 0.25); /* perhaps one of the new ones is worth more */ }; film.broke = () => { this.says('broke', 4.5); this.d.player.keys.rumble(0.1, 0.35, 60); };
    drift.burst = (x, y, z, r, why) => { if (why !== 'thin' && why !== 'far') this.folk.burst(x, y, z); const c = this.ctx.camera.position, d = Math.hypot(x - c.x, y - c.y, z - c.z); if (d > 5 || this.pops < 1 || why === 'far') return; this.pops--; this.sound({ make: S.popped(r), position: V.set(x, y, z).clone(), gain: 0.5, near: 0.9 }); };
  }
  /** A few drops off the ring. */
  private drops(n: number, fast = 0): void { const { ring, axis } = this.acts; for (let i = 0; i < n; i++) { const a = fast ? Math.random() * 6.283 : 3.1416 + (Math.random() - 0.5) * 0.7, y = Math.cos(a) * WAND.edge, x = Math.sin(a) * WAND.edge; this.drift.drip(ring.x + axis.z * x, ring.y + y, ring.z - axis.x * x, fast * (Math.random() - 0.5) * 1.6 + 0.2 * axis.x, fast * (0.2 - Math.random() * 0.8), fast * (Math.random() - 0.5) * 1.6 + 0.2 * axis.z, fast ? 0.0004 + 0.0006 * Math.random() : 0.0009 + 0.0005 * Math.random()); } }

  // ---- beginning and end ---------------------------------------------------------------------------------------------------------
  begin(): boolean {
    const { player: p, props, tell, interact } = this.d, { env } = this.ctx; if (!props || !this.look) { tell(W.SAYS.failed); return false; } if (p.riding) { tell(W.SAYS.riding); return false; } if (env.weather === 'storm') { tell(W.SAYS.storm); return false; }
    if (p.seated) p.stand(); this.gone(); this.drift.reset(); this.film.drop(); this.phase = 'waits'; this.t = this.T = 0; this.wish = null; this.finger = this.was = this.told = false; this.level = 1; this.pace = 3.1; this.side = 0; this.n = 0; this.shownSize = -1; this.said.clear(); this.note = ''; this.noteT = 0; this.name0 = -1; this.trail.on = this.against = false; this.trail.t = 99; this.film.env = env;
    this.start({ id: 'bubbles', hints: W.HINTS, thumbs: W.THUMBS, afoot: true, board: { title: W.NAME, rows: [] } }); interact.only = NOBODY; this.shown(true); this.board(true); return true;
  }
  override get storing(): boolean { return this.phase === 'puts'; }
  /** Put away first, then the end; at once only when he is somewhere else already. */
  override quit(cut = false): boolean {
    if (!this.on) return false; if (cut || this.phase === 'waits' || this.acts.doing === 'nothing') return super.quit(cut); if (this.phase !== 'puts') { this.phase = 'puts'; this.t = 0; this.T = this.acts.puts(); this.film.stop(); this.acts.blows = 0; this.breath.stop(); this.wish = null; this.shows({ hints: [], thumbs: undefined, board: undefined }); } return true;
  }
  protected end(cut: boolean): void {
    const { player: p, interact } = this.d; p.aim(false); p.limit = Infinity; if (interact.only === NOBODY) interact.only = null; this.acts.drop(); this.breath.stop(); this.film.drop(); this.eyes.off(); this.phase = 'waits'; this.side = 0; this.trail.on = false; if (cut) { this.settles(); this.gone(); return; } if (this.n) this.card();
  }
  /** Those that are still in the air go on for a while after he has stopped: they do not know about games. */
  private gone(): void { this.folk?.clear(); this.drift?.clear(); this.shown(false); }
  private shown(on: boolean): void { if (on === this.seen || !this.look) return; this.seen = on; if (on) this.look.forget(); this.d.over?.(this.look, on); }
  private card(): void {
    const core = this.d.core(), { most, largest, lasted } = this.drift, cm = largest * 100, s = Math.round(lasted); if (!core) return; const best = core.save.beat('bubbles', most), line = W.LINES.find((l) => l.when(most, cm, s))!;
    core.show({ name: W.NAME, line: line.text(most, cm, s), figures: [{ label: W.FIGURES.most, value: String(most), best }, { label: W.FIGURES.size, value: `${cm.toFixed(0)} cm` }, { label: W.FIGURES.long, value: `${s} s` }], choices: [{ text: W.AGAIN, go: () => (core as Core & { start?(id: string): void }).start?.('bubbles') }, { text: W.ENOUGH }] });
  }

  // ---- what he asks for ------------------------------------------------------------------------------------------------------------
  override button(id: string, down: boolean): void { if (id === 'blow') this.finger = down; }
  /** How hard he blows, 0 … 1: the trigger of a controller says so, a key or a finger cannot. */
  private get push(): number { const k = this.d.player.keys; if (k.device !== 'pad') return 0.75; const p = navigator.getGamepads?.(); let v = 0; if (p) for (let i = 0; i < p.length; i++) v = Math.max(v, p[i]?.buttons[7]?.value ?? 0); return v > 0.05 ? clamp((v - 0.3) / 0.65, 0, 1) : 0.75; }
  private keys(dt: number): void {
    const { player: p } = this.d, down = !this.d.lent() && (p.keys.mainHeld || this.finger); if (down && !this.was) this.wish = { t: 0, up: false }; if (!down && this.was && this.wish) this.wish.up = true; this.was = down; if (this.wish && (this.wish.t += dt) > 7) this.wish = null;
  }
  /** Whatever comes next, by what he has asked for. */
  private go(phase: Bubbles['phase'], T = 0): void { this.phase = phase; this.t = 0; this.T = T; }
  private rises(quick: boolean): void { const T = this.acts.raises(quick); this.acts.breathesIn(quick ? 0.3 : 0.46); this.sound({ make: S.drawnIn, position: this.acts.ring, gain: 0.35, near: 0.8 }); this.go('rises', T); }

  private plays(dt: number): void {
    const { acts, film } = this; this.t += dt;
    switch (this.phase) {
      case 'takes': if (acts.doing === 'has' && this.t >= this.T) { if (!this.wish) acts.lowers(0.25); this.go('idle'); } break;
      case 'idle': if (this.wish) { if (film.on) this.rises(false); else this.go('dips', acts.redips()); } else if (!film.on && this.t > 1.2 && !this.said.has('dry')) { this.said.add('dry'); this.go('dips', acts.redips()); } break;
      case 'dips': if (this.t < this.T) break; if (this.wish) this.rises(false); else { acts.lowers(); this.go('idle'); } break;
      case 'rises': {
        if (this.t < this.T - 0.02 || !acts.aimed || Math.abs(this.side && this.wayV) > 0.9) break; const w = this.wish; if (!film.on) { this.go('dips', acts.redips()); break; } if (w && !w.up && w.t < 0.36) break;
        acts.breathesOut(true); acts.blows = 1; if (w && !w.up) film.grow(); else { film.string(5 + Math.floor(Math.random() * 6)); } this.sound({ make: this.breath.blows(film.stage === 'big' ? 0.45 + 0.5 * this.push : 1), position: acts.ring, gain: 0.5, near: 0.8 }); this.wish = w && !w.up ? w : null; this.go('blows'); break;
      }
      case 'blows': {
        if (film.stage === 'big' && (!this.wish || this.wish.up)) { this.wish = null; if (film.ends()) acts.snaps(); } else if (film.stage === 'closes') { if (!this.shake) { this.shake = 1; acts.snaps(); } }
        const on = film.stage === 'big' || film.stage === 'string'; if (acts.blows && !on) { acts.blows = 0; acts.breathesOut(false); this.breath.stop(); } if (film.stage === 'big') { this.breath.loud(0.45 + 0.5 * this.push); /* the hands feel it tremble */ if ((this.buzz -= dt) <= 0 && film.strain > 0.25) { this.buzz = 0.1; this.d.player.keys.rumble(0, 0.04 + 0.24 * film.strain * film.strain, 110); } }
        if (!film.busy) { this.shake = 0; if (this.wish && !this.wish.up && this.was) this.wish = null; acts.watches(6); this.go('after'); } break;
      }
      case 'after': if (this.wish && film.on) this.rises(true); else if (this.t > (film.on ? 0.6 : 0.42)) { if (film.on) { acts.lowers(); acts.watches(7); this.go('idle'); } else { this.said.delete('dry'); acts.lowers(); acts.watches(2.4); this.go('idle'); } } break;
      case 'puts': case 'waits': break;
    }
  }

  // ---- every frame -----------------------------------------------------------------------------------------------------------------
  update(dt: number): void {
    if (dt <= 0 || !this.look) return; const { look, ctx, acts, drift, film, d } = this, { player: p } = d, { env } = ctx; if (!this.on && !this.seen) return;
    look.now += dt; look.at.copy(ctx.camera.position); look.him.copy(ctx.player.position); this.pops = Math.min(4, this.pops + 0.9 * dt);
    if (this.on && p.riding) super.quit(true); // whatever took him along, he cannot blow there
    if (this.on) {
      if (this.phase === 'waits') { if (p.handsFree && !p.seated && !p.falling && p.figure) { this.keys(dt); this.go('takes', acts.takes()); } else this.keys(dt); }
      else {
        if (env.weather === 'storm' && this.phase !== 'puts' && !this.told) { this.told = true; d.tell(W.SAYS.thunder); this.quit(); } if (acts.doing === 'nothing') super.quit(false);
        else { this.keys(dt); this.plays(dt); this.turns(dt); acts.lens = this.eyes.see(dt, p.firstPerson && !d.lent() && p.cameraEnabled); this.gazes(dt); this.follows(dt); acts.update(dt); this.things.level(this.level); film.env = env; film.update(Math.min(dt, 0.05), env, acts.ring, acts.axis, this.push); this.board(false); this.notes(dt); }
      }
    }
    this.glides(dt); this.people(dt); drift.update(dt, env, ctx.camera.position, p.rig.crowns); drift.write(look, dt); this.folk.update(dt, ctx.player.position, ctx.camera.position, ctx.camera.getWorldDirection(U), this.on && this.phase !== 'puts'); if (!this.on && !drift.n && !this.folk.now && !this.lens.on) this.shown(false);
  }
  /**
   * Which way he stands and blows. With his own eyes he blows where he looks. Seen from outside he turns until the ring stands clear of him: whoever looks on from behind would see a back, and everything here happens before his mouth.
   * The lens may go round him meanwhile; only when it would come to stand behind him he turns with it. He does so as soon as he has the bottle, for how it is opened is worth seeing as well, and stays like that until it is back in the bag.
   */
  private turns(dt: number): void {
    const { acts, phase } = this, { player: p } = this.d, k = p.keys, view = p.yaw, rel = wrap(p.facingYaw - view), goes = Math.hypot(k.moveX, k.moveY) > 0.25 || !!p.autopilot, own = p.firstPerson, blows = phase === 'rises' || phase === 'blows' || (phase === 'after' && this.t < 1) || (phase === 'dips' && !!this.wish), shows = blows || (phase === 'takes' && this.t > 0.7), sees = Math.abs(rel) < 1.95, v = p.motor.speed;
    if (goes || own || this.d.lent() || (phase === 'idle' && this.t > 4)) { if (p.aiming) p.aim(false); this.side = 0; }
    else if (shows || this.side) {
      const first = !this.side, clear = CLEAR - this.view().off; if (first) { this.way = this.to = p.facingYaw; this.wayV = 0; } if (first || (phase === 'rises' && this.t === 0)) this.to = this.best(view, clear);
      const x = wrap(this.to - view); if (first || Math.abs(x) < 2.5) this.side = x < 0 ? -1 : 1; if (shows && Math.abs(x) < clear && !this.trail.on) this.to = view + this.side * clear;
      const h = Math.min(dt, 0.05), w = 4.8; this.wayV = clamp((this.wayV + wrap(this.to - this.way) * w * w * h) / (1 + 2 * w * h), -2.3, 2.3); this.way = wrap(this.way + this.wayV * h); p.aim(true, wrap(this.way - view));
    }
    this.pace = blows ? Math.max(1.3, Math.min(this.pace, Math.max(v, 1.3)) - 1.1 * dt) : Math.min(3.1, Math.max(this.pace, 1.3) + 1.1 * dt); p.limit = this.pace; acts.aside = this.side ? wrap(p.facingYaw - this.to) : own || sees ? rel : 0; acts.up = own ? p.pitch + 0.1 : sees ? clamp(p.pitch + 0.14, -0.2, 0.55) : 0.06;
  }
  /** The way he turns for it: not far, the ring clear of him, the wind not in his face, no wall and nobody close before him. */
  private best(view: number, clear: number): number {
    const { env, world, player } = this.ctx, q = player.position, { bodies, people } = this.drift, { wind } = env, from = this.way, with0 = Math.atan2(wind.x, -wind.z), k = 1.5 * clamp((Math.hypot(wind.x, wind.z) - 0.8) / 1.5, 0, 1), C = COSTS, /* on the glass the buttons lie at the right edge: what he blows had better drift over the free half */ thumb = this.d.player.keys.device === 'touch' ? 0.3 : 0; let out = from;
    const way = (i: number): number => (i === 25 ? view + clear : i === 26 ? view - clear : from + ((i - 12) * Math.PI) / 12);
    for (let i = 0; i < 27; i++) {
      const y = way(i), x = wrap(y - view); C[i] = Math.abs(wrap(y - from)) + k * Math.max(0, Math.abs(wrap(y - with0)) - 1.25) + (this.side && x * this.side < 0 ? 0.25 : 0) + (x > 0 ? thumb : 0) + 1.5 * Math.max(0, Math.abs(x) - 1.9) /* past the lens they are gone at once */ + (Math.abs(x) < clear - 1e-4 ? 50 : 0);
      for (let j = 1; j < people; j++) { const X = bodies[j].x - q.x, Z = bodies[j].z - q.z; if (X * X + Z * Z < 2.6 && Math.abs(wrap(Math.atan2(X, -Z) - y)) < 0.5) C[i] += 1.2; }
    }
    for (let n = 0; n < 4; n++) { let b = 0; for (let i = 1; i < 27; i++) if (C[i] < C[b]) b = i; out = way(b); if (C[b] >= 20) break; const h = world.raycast(U.set(q.x, q.y + 1.45, q.z), V.set(Math.sin(out), 0, -Math.cos(out)), 1.5); if (!h) break; C[b] += 1.4 * (1.7 - h.distance); /* a wall */ }
    return wrap(out);
  }
  /** How near the lens comes while he blows, how far beside the middle of the picture he stands, both in metres, and the angle that makes. Near enough that on the glass of a phone, too, one sees how his fingers hold the ring and which colours the film has; and on one held upright, which is narrow, he stands almost in the middle. */
  private view(): { near: number; aside: number; off: number } { const v = VIEW, k = clamp((this.ctx.camera.aspect - 0.5) / 0.8, 0, 1); if (this.d.calm()) { v.near = SHOTS.aim.dist; v.aside = 0; v.off = 0; } else { v.near = 1.34; v.aside = 0.25 + 0.27 * k; v.off = Math.atan(v.aside / v.near); } return v; }
  /** The lens glides there and back: nearer, and to the side, so that what he blows drifts across the picture. Whoever turns the wheel meanwhile has it nearer or farther all the same. */
  private glides(dt: number): void {
    const g = this.lens, { player: p } = this.d, { rig } = p, on = this.on && this.side !== 0 && !this.d.calm(); if (!on && !g.on) return; if (rig.first || this.d.lent()) { this.settles(); return; }
    const beside = SHOTS.walk.side * Math.min(1, (g.on ? g.own : rig.reach) * 1.6) * soft(0.35, 1.4, this.ctx.camera.aspect); /* there it is while he walks, see player/camera.ts: from there it starts, and there it goes back to */ if (!g.on) { g.on = true; g.own = g.put = rig.reach; g.d = rig.reach * SHOTS.walk.dist; g.dv = g.sv = g.e = 0; g.s = beside; g.k = this.side; rig.shift.k = 1; } else if (rig.reach !== g.put) { const f = rig.reach / g.put; g.own = clamp(g.own * f, 0.45, 2.6); g.zoom *= f; }
    const v = this.view(), h = Math.min(dt, 0.05), w = 5.5, c = 1 / (1 + 2 * w * h), far = g.own * SHOTS.walk.dist; g.e = clamp(g.e + (on ? h : -h) / 0.6, 0, 1); if (on) g.k += clamp(this.side - g.k, -2 * h, 2 * h); const /* it sets out as softly as it arrives */ u = soft(0, 1, g.e), d = far + (Math.min(far, v.near * g.zoom) - far) * u, s = beside + (g.k * v.aside - beside) * u; g.dv = (g.dv + (d - g.d) * w * w * h) * c; g.d += g.dv * h; g.sv = (g.sv + (s - g.s) * w * w * h) * c; g.s += g.sv * h; rig.shift.to = g.s;
    rig.reach = g.put = Math.max(0.3, g.d / (p.aiming ? SHOTS.aim.dist : SHOTS.walk.dist)); if (!on && !g.e && Math.abs(g.d - far) < 0.01 && Math.abs(g.s - beside) < 0.004) this.settles();
  }
  /** The lens as it was, at once. */
  private settles(): void { const g = this.lens, { rig } = this.d.player; if (!g.on) return; if (rig.reach === g.put) rig.reach = g.own; rig.shift.k = 0; g.on = false; g.zoom = 1; }
  /** What he looks after: one of them, as long as there is something to see of it. */
  private gazes(dt: number): void {
    const { acts, drift } = this, h = acts.lips0; let i = this.name0 >= 0 ? drift.find(this.name0) : -1; if (i < 0 || (this.lost -= dt) <= 0) { const b = drift.finest(h); if (b >= 0) { i = b; this.name0 = drift.name(b); this.lost = 1.6; } } const f = this.trail, e = 1 - Math.exp(-6 * dt); f.any = i >= 0; if (i < 0) { V.copy(acts.axis).multiplyScalar(2).add(h); U.set(0, 0, 0); } else { drift.where(i, V); drift.goes(i, U); } acts.after.lerp(V, e); f.vx += (U.x - f.vx) * e; f.vz += (U.z - f.vz) * e;
  }
  /**
   * What he has let go would be out at the side of a narrow picture within a second or two, just when it begins to be beautiful. So the view goes after it as eyes do: slowly, only as far as is needed to keep it in the middle part, and never against the visitor: with a mouse not at all, and a finger on the picture ends it.
   * After one of them it looks along the wind, more or less, and the next ones fly away into the picture. What the wind blows back into his face it lets go: that passes his ears, and one does not turn on one's heel for it.
   */
  private follows(dt: number): void {
    const f = this.trail, { player: p } = this.d, k = p.keys, { rig } = p, cam = this.ctx.camera, { after } = this.acts; f.t += dt; if (f.on && rig.attending !== this.trails) { f.on = false; f.t = 99; } const own = p.firstPerson; if (!f.on && (f.t < (own ? 0.2 : 0.05) || f.t > 5 || k.still < f.t || k.device === 'mouse' || (own && f.back) || rig.attending || this.d.calm())) return;
    const X = after.x - cam.position.x, Z = after.z - cam.position.z, h = Math.hypot(X, Z), half = Math.tan((cam.fov * Math.PI) / 360), wide = (own ? 0.4 : 0.6) * Math.atan(half * cam.aspect), high = 0.5 * Math.atan(half), now = wrap(Math.atan2(X, -Z) - p.yaw), u = Math.atan2(after.y - cam.position.y, Math.max(0.3, h)) - p.pitch, /* where it will be in a moment: one that drifts towards the lens would be past it before the view has begun to turn */ s = own ? 0.4 : 0.7, X1 = X + f.vx * s, Z1 = Z + f.vz * s; let a = wrap(Math.atan2(X1, -Z1) - p.yaw); const on = wrap(a - now); if (Math.hypot(X1, Z1) < 0.35 || Math.abs(on) > 1.2) a = now + 0.6 * Math.sign(on); if (now * a > 0 && Math.abs(now) > Math.abs(a)) a = now;
    const sees = f.any && f.t < 8 && h > 0.3 && h < 8 && Math.abs(now) < (own ? 1.5 : 1.9) && (!f.on || f.own === own) && !this.d.lent() && (this.phase === 'after' || this.phase === 'idle' || this.phase === 'dips' || (this.phase === 'blows' && !own && this.film.stage === 'string')) && p.motor.speed < 0.3 && Math.hypot(k.moveX, k.moveY) < 0.1; if (!f.on) { if (!sees || Math.abs(a) < wide) return; f.on = true; f.own = own; f.from = p.yaw; f.rest = 0; p.attend(this.trails); } if (Math.abs(wrap(p.yaw - f.from)) > (own ? 1.6 : 2.3)) f.t = 99;
    if (sees) f.rest = 0; else if ((f.rest += dt) > 0.7) { f.on = false; return; } const y = sees && Math.abs(a) > wide ? clamp(2 * (a - Math.sign(a) * wide), -0.35, 0.35) : 0, q = sees && Math.abs(u) > high ? clamp(u - Math.sign(u) * high, -0.15, 0.15) : 0, to = p.yaw + y + 0.05; /* the lens itself puts what it looks at a little beside and over the middle */ f.at.x = rig.pivot.x + 10 * Math.sin(to); f.at.z = rig.pivot.z - 10 * Math.cos(to); f.at.y = rig.pivot.y + 10 * Math.tan(clamp(p.pitch + q + 0.05, -1.2, 1.2));
  }
  /** People about whom the air flows, and hands that touch one. */
  private people(dt: number): void {
    const { drift, ctx } = this, b = drift.bodies, q = ctx.player.position, v = ctx.player.velocity; b[0].x = q.x; b[0].y = q.y; b[0].z = q.z; b[0].vx = v.x; b[0].vz = v.z; b[0].r = 0.2; b[0].h = 1.74;
    if ((this.crowdT -= dt) <= 0) { this.crowdT = 0.12; const c = this.d.crowd as { around?(x: number, y: number, z: number, r: number, out: Float32Array): number } | undefined, n = c?.around ? c.around(q.x, q.y, q.z, ROUND, this.near) : 0; drift.people = 1; for (let i = 0; i < n && drift.people < b.length; i++) { const x = this.near[i * 4], z = this.near[i * 4 + 1]; if (Math.hypot(x - q.x, z - q.z) < 0.15) continue; const o = b[drift.people++]; o.x = x; o.y = ctx.world.floorHeight(x, z, q.y + 1.5); o.z = z; o.vx = this.near[i * 4 + 2]; o.vz = this.near[i * 4 + 3]; o.r = 0.21; o.h = 1.72; } }
    else for (let i = 1; i < drift.people; i++) { b[i].x += b[i].vx * dt; b[i].z += b[i].vz * dt; }
    const f = this.d.player.figure, T = drift.hands; drift.touches = 0; if (!f?.hand || !this.on || this.acts.doing === 'nothing') return; for (let i = 0; i < 8; i += 4) { f.hand(i ? 'right' : 'left', H); T[i] = H.elements[12]; T[i + 1] = H.elements[13]; T[i + 2] = H.elements[14]; T[i + 3] = i ? 0.04 : 0.05; } drift.touches = 2;
  }

  // ---- what stands on the glass ----------------------------------------------------------------------------------------------------
  private says(id: keyof typeof W.NOTE, seconds: number): void { this.note = id; this.noteT = seconds; this.slow = 0; }
  private notes(dt: number): void {
    const { env } = this.ctx; if (this.noteT > 0 && (this.noteT -= dt) <= 0) { this.note = ''; this.slow = 0; } if (this.note || this.phase === 'takes') return; const once = (id: keyof typeof W.NOTE, s: number): void => { if (!this.said.has(id)) { this.said.add(id); this.says(id, s); } };
    if (!this.n) { if (document.documentElement.classList.contains('thumbs')) once('first', 12); /* with keys the same words stand beside them already */ } else if (env.rain > 0.05) once('rain', 6); else if ((env.degrees ?? 9) <= -5) once('frost', 7); else if (Math.hypot(env.wind.x, env.wind.z) > 6.5) once('wind', 6); else if (this.against) once('against', 6); else if (env.wetness > 0.5 || env.fog > 0.012) once('damp', 6);
  }
  private board(now: boolean): void {
    if (!now && (this.slow -= this.ctx.time.dt) > 0) return; this.slow = 0.25; if (this.phase === 'puts') return; const { drift } = this, n = drift.aloft, most = drift.most, cm = Math.round(drift.largest * 100), s = Math.round(drift.lasted); if (cm > this.shownSize && this.shownSize > 0) this.hot = 6; else if (this.hot > 0) this.hot--;
    this.shownSize = cm; this.counts({ title: W.NAME, rows: [{ label: W.ROWS.now, value: String(n) }, { label: W.ROWS.most, value: String(most) }, { label: W.ROWS.size, value: cm ? `${cm} cm` : '–', ...(this.hot > 0 ? { hot: true } : {}) }, { label: W.ROWS.long, value: s ? `${s} s` : '–' }], ...(this.note ? { note: W.NOTE[this.note] } : {}) });
  }
  override dispose(): void { super.dispose(); for (const f of this.offs) f(); this.settles(); this.gone(); this.look?.dispose(); this.things?.dispose(); }
}
