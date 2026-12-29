import * as THREE from 'three';
import { smooth as soft, wrap } from '../../player/motor.ts';
import { upright } from '../../player/camera.ts';
import { getLang } from '../../ui/i18n.ts';
import type { LifeSystem } from '../../world/life.ts';
import type { Squirrel } from '../../world/life/squirrels.ts';
import type { Activity, Board, Pane, Spot3 } from '../contracts.ts';
import { Lander } from '../landing.ts';
import { Toy } from './kit.ts';
import { Body } from './squirrel/body.ts';
import { Ground } from './squirrel/ground.ts';
import { about, AGAIN, AWAY, CAME, ENOUGH, FREEZE, HINTS, LINES, metres, NAME, NEAREST, NOTES, SAYS, seconds, WITH, type Run } from './squirrel/lines.ts';
import { Marks } from './squirrel/marks.ts';
import { Quarry, type Comer } from './squirrel/mind.ts';

/** `seeks`: the squirrel is being found, or he is on his way to where there are some; `steals`: he comes up to it; `chases`; `rests`: it is up its tree, he gets his breath back. */
type Phase = 'seeks' | 'steals' | 'chases' | 'rests';
/** Metres that he may be behind it, and for how many seconds more. */ const REACH = 9, GRACE = 1.5;
/** Within so many metres of it he goes bent down, and so fast at most, m/s. */ const NEAR = 15, STEALTH = 1.12;
/** The lawns west of the Quadrangle: old oaks ten to twenty metres apart, short grass, few people, no street. World metres. */ const LAWNS = [[-68, 34], [-60, 30], [-74, 40]] as const;
const DEG = Math.PI / 180, A = new THREE.Vector3(), B = new THREE.Vector3(), C = new THREE.Vector3(), Q = new THREE.Quaternion(), M = new THREE.Matrix4(), UP = new THREE.Vector3(0, 1, 0);

/**
 * The squirrels of Emory, whom nobody has ever caught. He steals up to one that feeds on the lawn, stands still when it looks up, and when it bolts he runs after it for as long as he can keep up.
 * It always wins: nobody ever touches it. What counts is how near he came and how long he stayed with it. The animal is one of those that live on the campus anyway (src/world/life/squirrels.ts), borrowed and given back where it is then.
 */
export default class Chase extends Toy {
  readonly name = 'squirrel'; phase: Phase = 'seeks'; quarry: Quarry | null = null; body!: Body; private land: Ground | null = null; private marks = new Marks(); private turn = 0; /** Set down in the dark: so many pictures until the squirrel is put there as well. */ private placing = 0; private lander: Lander | null = null;
  private comer: Comer = { x: 0, z: 0, vx: 0, vz: 0, low: 0, still: 9 }; private slow = false; private run: Run = { kept: 0, came: 0, least: 99, lost: false }; /** Seconds: of the chase, how long he has been too far behind, since it ended. */ private t = 0; private slip = 0; private after = 0; private smiles = 0; private wide = 0; private aside = 0; /** 0 … 1: how much his eyes are on it alone while he steals up. */ private focus = 0; /** In a picture held upright there is no room beside him: so many metres up the lens goes to look over his head. */ private lift = 0; /** How fast the view is turning after it for him, rad/s: it starts and stops softly. */ private swing = 0; readonly shots = SHOTS; private told = ''; private said = ''; private shownT = 0;
  /** The end, seen from beside him: how much of it; how far round to one side of his back the lens is to stand, radians, and how many metres away (0: there is no room for it); where it is by now, and how fast that changes; seconds until it is looked at again. */ private show = 0; private from = 0; private far = 0; private round = 0; private out = 0; private roundV = 0; private outV = 0; private aired = 0; private paused = false; private legs = false; private stands = 0; private point: Spot3 = { x: 0, y: 0, z: 0 }; private akimbo = false; /** Something stands right before him: there is no room to bend down. */ private tight = false; /** −1: he has not looked yet whether there is; else seconds that he still steps back. */ private backs = -1; /** Radians that he puts his head back to see it up there, out of his own eyes. */ private nod = 0; /** What else keeps the prompts away. */ private asks: (() => boolean) | null = null;

  private get life(): LifeSystem | undefined { return this.d.systems.life as LifeSystem | undefined; }
  override async init(ctx: Parameters<Toy['init']>[0]): Promise<void> {
    await super.init(ctx); this.body = new Body(this.d.player, ctx.assets); ctx.events.on('player:teleport', () => { if (this.on && this.phase === 'seeks' && !this.quarry) this.placing = 3; }); ctx.events.on('player:land', (e) => { const q = this.quarry; if (this.on && q && this.phase === 'steals' && e.impact > 2) q.wary = Math.min(1, q.wary + 0.45 * soft(14, 4, q.d)); }); this.d.player.lenses.push(this.lens); addEventListener('keydown', this.shift);
  }
  begin(): boolean {
    const { player: p, tell } = this.d, { env } = this.ctx, life = this.life; if (!life) { tell(SAYS.none); return false; } if (p.riding) { tell(SAYS.riding); return false; }
    if (soft(-4, 4, env.sunElevation / DEG) < 0.25) { tell(SAYS.night); return false; } if (env.rain > 0.62) { tell(SAYS.rain); return false; }
    if (p.seated) p.stand(); if (!this.asks) { const { interact } = this.d, was = (this.asks = interact.busy); interact.busy = () => this.on || was(); /* nobody is asked to greet people while he runs past them */ } this.akimbo = false; this.phase = 'seeks'; this.turn++; this.quarry = null; this.placing = 0; this.t = this.slip = this.after = this.show = this.smiles = 0; this.said = ''; this.eager = -1; this.shook = false; this.told = ''; this.run = { kept: 0, came: 0, least: 99, lost: false }; this.start({ id: 'squirrel', hints: HINTS, afoot: true, view: 'plain', board: { title: NAME, rows: [] } }); void this.seek(this.turn); return true;
  }
  /** He gets his breath back: whoever chooses the game once more meanwhile has it again as soon as he can run. */ override get storing(): boolean { return this.phase === 'rests'; }
  protected end(cut: boolean): void {
    const { player: p } = this.d; this.turn++; this.quarry?.free(); this.quarry = null; p.limit = Infinity; this.show = cut ? 0 : this.show; this.placing = 0; if (this.legs) { this.legs = false; p.hold(false); p.attend(null); } if (cut || !this.akimbo) { this.akimbo = false; if (cut) this.body.drop(); }
  }

  // ---- finding one -----------------------------------------------------------------------------------------------------------------
  private async seek(turn: number): Promise<void> {
    const life = this.life!, here = (): boolean => this.on && this.turn === turn; if (!life.ready) { const wait = setTimeout(() => { if (here()) this.d.tell(SAYS.coming); }, 900); await life.load(); clearTimeout(wait); if (!here()) return; if (!life.ready) { this.d.tell(SAYS.none); this.quit(); return; } }
    const { hab, squirrels } = life, veg = this.d.systems.vegetation as { bushes?(x: number, z: number, r: number): number[] } | undefined, shrubs = (x: number, z: number, r: number): number[] => veg?.bushes?.(x, z, r) ?? []; const land = (this.land ??= new Ground(hab, shrubs, (t) => squirrels.all[0].fits(t))), p = this.ctx.player.position; land.set(p.x, p.z);
    const q = this.choose(land) ?? this.fetch(land, false); if (q) { this.found(q); return; }
    // None about, or only where nobody can run after it: off to the lawns where they live.
    this.shows({ board: { title: NAME, rows: [], note: NOTES.trip } }); const { player, crowd } = this.d, l = (this.lander ??= new Lander(this.ctx.world, () => player.bounds, () => player.rig.crowns, shrubs, (x, z, r) => (crowd as { stays?(x: number, z: number, r: number): boolean } | undefined)?.stays?.(x, z, r) ?? false)), k = (turn + Math.floor(hab.rnd() * 3)) % LAWNS.length;
    const [x, z] = LAWNS[k], [ax, az] = LAWNS[(k + 1) % LAWNS.length], spot = l.find({ x, z, reach: 9, ways: [], sights: [], at: [ax, az] }) ?? { x, y: undefined, z, heading: (Math.atan2(ax - x, -(az - z)) / DEG + 360) % 360 }; await this.goes(spot.x, spot.z, spot.heading, spot.y); if (!here()) return; if (!this.quarry) this.place(); if (!this.quarry) { this.d.tell(SAYS.none); this.quit(); }
  }
  /** Does somebody sit or stand between the two places? He would have to steal across their blanket. */
  private among(x: number, z: number, u: number, v: number): boolean { const c = this.d.crowd as { stays?(x: number, z: number, r: number): boolean } | undefined, d = Math.hypot(u - x, v - z); if (c?.stays) for (let r = 1.5; r < d - 0.5; r += 1.5) if (c.stays(x + ((u - x) * r) / d, z + ((v - z) * r) / d, 1.3)) return true; return false; }
  /** One that feeds on open ground within sight, or at least not far off. */
  private choose(land: Ground): Squirrel | null {
    const { hab, squirrels } = this.life!, w = this.ctx.world, p = this.ctx.player.position; const able: { q: Squirrel; v: number; d: number }[] = [];
    for (const q of squirrels.all) {
      if (q.place !== 0 || q.lent || q.plan === 'leave' || q.plan === 'flee') continue; const d = Math.hypot(q.x - p.x, q.z - p.z); if (d > 60 || d < 5 || land.edge(q.x, q.z) > 0) continue; const room = land.room(q.x, q.z, 8); if (room < 0.72 || land.woods(q.x, q.z, 22) < 1) continue;
      A.set(p.x, p.y + 1.5, p.z); B.set(q.x, q.y + 0.4, q.z).sub(A); const l = B.length(), sees = !w.raycast(A, B.divideScalar(l), l, true); if (!sees && d > 26) continue; const v = room - Math.abs(d - 17) * 0.018 + (sees ? 0.35 : 0) + (land.open(p.x, p.z, q.x, q.z) ? 0.4 : 0) - (this.among(p.x, p.z, q.x, q.z) ? 0.4 : 0) + (hab.sees(q.x, q.y, q.z, 0.4) ? 0.15 : 0) - (hab.busy(q.x, q.z, 3, 4) ? 0.4 : 0); if (v > -1) able.push({ q, v, d });
    }
    able.sort((a, b) => b.v - a.v); for (const { q, d } of able.slice(0, 4)) if (land.walk(p.x, p.z, q.x, q.z) < d * 1.6 + 6 && land.refuge(q.x, q.z)) return q; return null;
  }
  /** One that is somewhere else is put on the lawn here: where he does not look just now, or anywhere while it is dark. */
  private fetch(land: Ground, dark: boolean): Squirrel | null {
    const { hab, squirrels } = this.life!, p = this.ctx.player, h = p.heading * DEG, w = this.ctx.world; const able: { x: number; z: number; k: number }[] = [];
    for (let i = 0; i < 90; i++) { const a = dark ? h + (hab.rnd() - 0.5) * 1.1 : hab.rnd() * 6.28, r = dark ? hab.between(13, 19) : hab.between(12, 32), u = p.position.x + Math.sin(a) * r, v = p.position.z - Math.cos(a) * r; if (!land.free(u, v) || !hab.soft(u, v)) continue; const y = w.groundHeight(u, v); if (!dark && hab.sees(u, y + 0.1, v, 0.6)) continue; const room = land.room(u, v, 8), woods = land.woods(u, v, 20); if (room < 0.76 || woods < 2 || hab.busy(u, v, 3.5, 3)) continue; A.set(p.position.x, p.position.y + 1.5, p.position.z); B.set(u, y + 0.3, v).sub(A); const l = B.length(); if (w.raycast(A, B.divideScalar(l), l, true)) continue; const k = room + Math.min(4, woods) * 0.06 + (land.open(p.position.x, p.position.z, u, v) ? 0.3 : 0) - (this.among(p.position.x, p.position.z, u, v) ? 0.3 : 0); able.push({ x: u, z: v, k }); }
    able.sort((a, b) => b.k - a.k); for (const { x, z } of able.slice(0, 4)) if (land.walk(p.position.x, p.position.z, x, z) < Math.hypot(x - p.position.x, z - p.position.z) * 1.5 + 5 && land.refuge(x, z)) return squirrels.bring(x, z, hab.rnd() * 6.28); return null;
  }
  /** He stands on the lawns now, and nobody sees anything yet. */
  private place(): void { this.placing = 0; const p = this.ctx.player.position, l = this.land!; l.set(p.x, p.z); const q = this.fetch(l, true) ?? this.choose(l) ?? this.fetch(l, false); if (q) this.found(q); }
  private found(q: Squirrel): void { q.borrow(); this.swing = 0; this.quarry = new Quarry(q, this.life!.hab, this.land!); this.phase = 'steals'; this.slow = false; this.shownT = 0; const s = this.point, till = this.ctx.time.now + 1.5; if (!this.d.calm()) this.d.player.attend(() => { if (this.ctx.time.now > till || this.quarry?.q !== q) return null; s.x = q.O[0]; s.y = q.O[1] + 0.5; s.z = q.O[2]; return s; }); }

  // ---- every frame -----------------------------------------------------------------------------------------------------------------
  update(dt: number): void {
    if (dt <= 0) return; const { player: p } = this.d;
    if (!this.on) { if (this.akimbo && !p.holding) this.akimbo = false; if (this.show > 0) this.show = Math.max(0, this.show - dt / 0.9); this.wide = Math.max(0, this.wide - dt / 0.6); this.body.update(dt, 0, false, this.akimbo, this.akimbo ? 0.5 : 0); return; }
    if (this.placing && --this.placing === 0) this.place(); const q = this.quarry; if (!q) return; const u = this.ctx.player, c = this.comer, v = Math.hypot(u.velocity.x, u.velocity.z), lent = this.d.lent(); c.x = u.position.x; c.z = u.position.z; c.vx = u.velocity.x; c.vz = u.velocity.z; c.still = v < 0.14 ? c.still + dt : 0; c.low = this.body.low;
    // Photo mode has the lens: whatever goes on waits for him, he cannot run meanwhile. The squirrel feeds, or it stops and looks back; and he stays as he is, bent low or over his knees, for that is the picture.
    if (lent) { this.paused = true; if (q.doing === 'feeds' || q.doing === 'stares' || q.doing === 'up') q.step(dt, c); else q.waits(dt, c); this.body.update(dt, this.phase === 'steals' && this.slow ? this.depth(q) : 0, this.phase === 'rests' && this.body.knees > 0.5, false, 0); return; } if (this.paused) { this.paused = false; this.slip = 0; }
    const bolts = q.step(dt, c); if (this.phase === 'steals') this.steals(q, dt, bolts); else if (this.phase === 'chases') this.chases(q, dt); else if (this.phase === 'rests') this.rests(q, dt);
  }
  /** Does he want to run while he steals up to it? Somebody who creeps taps his key, and two taps are a run everywhere else; a stick pushed to its rim is no wish either, for most push it that far always. Here it takes Shift, the trigger or the thumb beyond the ring. */
  private means(): boolean { const k = this.d.player.keys; if (k.device !== 'mouse') return k.sprint; const now = performance.now(); if (!k.sprint && now - this.shifted > 150) this.shifted = -1e9; return k.sprint && this.shifted > -1e8; }
  private shifted = -1e9; private shift = (e: KeyboardEvent): void => { if (e.code.startsWith('Shift')) this.shifted = performance.now(); };
  private steals(q: Quarry, dt: number, bolts: boolean): void {
    const { player: p } = this.d, { env } = this.ctx, wet = env.rain > 0.78; if (wet || soft(-4, 4, env.sunElevation / DEG) < 0.2) { this.d.tell(wet ? SAYS.shelter : SAYS.dusk); this.quit(); return; } /* it is its own master again, and does what every squirrel does then: off to a tree, and up into the crown */
    const runs = this.means(); if (bolts) { this.phase = 'chases'; this.t = 0; this.slip = 0; this.run.came = q.d; this.run.least = q.d; p.limit = Infinity; p.attend(null); this.body.update(dt, 0, false, false, 0); this.note(NOTES.run); this.said = ''; return; }
    this.slow = q.d < (this.slow ? NEAR + 2 : NEAR) && !runs && this.ctx.player.grounded && !p.seated; p.limit = this.slow ? STEALTH + (1.95 - STEALTH) * (1 - this.body.low) : Infinity; this.body.update(dt, this.slow ? this.depth(q) : 0, false, false, 0); this.helps(q, dt, 0.7);
    this.note(q.doing === 'stares' && q.d < NEAR ? NOTES.stared : q.d < NEAR + 4 ? NOTES.steal : NOTES.seek); this.count(dt, q); if (q.d > 75) { this.d.tell(SAYS.left); this.quit(); }
  }
  /** 0 … 1: the nearer the lower he goes. */ private depth(q: Quarry): number { return 0.66 + 0.34 * soft(NEAR - 2, 7, q.d); }
  private chases(q: Quarry, dt: number): void {
    const { run } = this; this.t += dt; run.least = Math.min(run.least, q.d); this.body.update(dt, 0, false, false, 0.25); this.d.player.limit = Math.min(this.brakes(q), this.t > 40 ? Math.max(4.6, 6.4 - 0.05 * (this.t - 40)) : Infinity, /* nobody sprints for a minute */ this.spares(q)); this.helps(q, dt, 1); if (q.d <= REACH) run.kept = this.t; const out = q.d > REACH && this.t > 2.6; this.slip = out ? this.slip + dt : Math.max(0, this.slip - dt * 2); this.count(dt, q);
    if ((this.smiles -= dt) < 0 && this.t > 1.5) { this.smiles = 7; const o = this.ctx.player.position; this.d.crowd?.noticed?.('cheer', { x: o.x, y: o.y, z: o.z }); }
    if (q.doing === 'up' || this.slip > GRACE || this.t > 75) { run.lost = q.doing !== 'up'; if (!run.lost) run.kept = this.t; if (run.lost) q.alone = true; this.phase = 'rests'; this.after = 0; this.stands = 0; this.backs = -1; this.body.puffs(); this.settle(q); }
  }
  /** Nobody treads on a squirrel. With one before his feet he checks his stride, and where it sits in a corner he comes to a stand a step short of it: metres a second at which he still can. */
  private spares(q: Quarry): number {
    const { q: s, d } = q, sits = q.stuck > 0.1; if (d > (sits ? 3.8 : s.v < 2 ? 2.6 : 1.7) || q.doing === 'up') return Infinity; const { position: o, velocity: v } = this.ctx.player, x = (s.O[0] - o.x) / d, z = (s.O[2] - o.z) / d, mine = Math.hypot(v.x, v.z); if (v.x * x + v.z * z < 0.3 * mine) return Infinity; return Math.max(0.3, Math.max(-1, (Math.sin(s.a) * x + Math.cos(s.a) * z) * s.v) + (sits ? Math.sqrt(10 * Math.max(0, d - 1 - 0.15 * mine)) : Math.sqrt(16 * Math.max(0, d - 0.9))));
  }
  /** Nobody runs into a tree: when it goes for one before him he slackens over the last few metres and comes to a stand two steps from the bark. */
  private brakes(q: Quarry): number {
    const t = q.goal; if (t < 0) return Infinity; const T = this.life!.hab.trunks, { position: o, velocity: v } = this.ctx.player, x = T.x[t] - o.x, z = T.z[t] - o.z, l = Math.hypot(x, z), d = l - T.girth[t] * 1.3; return x * v.x + z * v.z < 0.5 * l * Math.hypot(v.x, v.z) ? Infinity : Math.max(1.8, Math.sqrt(11 * Math.max(0, d - 1.8)));
  }
  /** It has won. He stops, and his eyes stay on it. */
  private settle(q: Quarry): void {
    const { player: p } = this.d, s = this.point, { velocity: v } = this.ctx.player; p.limit = Math.max(1.6, Math.hypot(v.x, v.z)); this.show = this.far = 0; p.attend(() => { if (this.quarry !== q) return null; s.x = q.q.O[0]; s.y = Math.max(q.q.O[1] + 0.25, this.ctx.player.position.y + 0.9); s.z = q.q.O[2]; return s; }); this.shows({ board: undefined }); this.stage(q);
  }
  /** Bent over his knees, two breaths; up again, a smile, the head shaken; then what came of it. */
  private rests(q: Quarry, dt: number): void {
    const { player: p } = this.d, u = this.ctx.player, v = Math.hypot(u.velocity.x, u.velocity.z), way = Math.atan2(q.q.O[0] - u.position.x, -(q.q.O[2] - u.position.z)), turned = Math.abs(wrap(way - p.facingYaw)) < 0.5; this.after += dt; if (this.backs > 0) this.backs = Math.max(0, this.backs - dt); else if (v < 0.25 && (turned || this.stands > 0 || this.after > 2.2) && u.grounded && !this.steps()) { if (this.stands === 0) this.tight = this.clear(1, 0.92) < 0.92; this.stands += dt; } const s = this.stands, room = !p.seated && !this.tight, push = Math.hypot(p.keys.moveX, p.keys.moveY) > 0.5; if (!push) this.eager = 0; else if (this.eager === 0 && s > 0.6) this.eager = 1; const hurry = this.eager === 1 && s > 0.6;
    const down = room && s > 0.08 && s < (hurry ? 0 : 3.5), up = s >= 3.5 || hurry; this.body.update(dt, 0, down, !p.seated && (s > (room ? 3.9 : 0.5) || (hurry && this.body.knees < 0.5)), up ? 0.75 : 0.1); if (s >= 4.45 && !this.shook) { this.shook = true; void p.gesture('shake'); }
    // Nobody stops dead out of a sprint: a few steps more, each slower than the last, unless he has let go himself or the trunk is before him.
    if (!this.legs) { p.limit -= 4.6 * dt; if (p.limit < 1.7 || v < 1.2 || this.after > 1.6 || Math.hypot(q.q.O[0] - u.position.x, q.q.O[2] - u.position.z) < 2.4 + (v * v) / 17) { this.legs = true; p.limit = Infinity; p.hold(true); } } if ((this.aired -= dt) < 0) this.stage(q); if (!this.d.calm()) this.show = this.far > 0 ? Math.min(1, this.show + dt / 2.1) : Math.max(0, this.show - dt / 1.2);
    if (s > 5.5 || (hurry && this.body.knees < 0.02)) this.ends(q);
  }
  /** Right before the trunk nobody sees what sits up there, nor can he bend down: a step or two back first, his eyes on it. */
  private steps(): boolean {
    if (this.backs >= 0) return false; this.backs = 0; const { player: p } = this.d, o = this.ctx.player.position, h = p.facingYaw, far = 1.25 - this.clear(1, 1.25), x = o.x - Math.sin(h) * far, z = o.z + Math.cos(h) * far; if (p.seated || far < 0.2 || this.clear(-1, far + 0.45) < far + 0.45 || Math.abs(this.ctx.world.groundHeight(x, z) - o.y) > 0.3) return false; this.backs = 0.45 + far * 0.8; p.dash(x, z, this.backs, this.point); this.backs += 0.12; return true;
  }
  /** Metres before him (`way` 1) or behind him (−1) to whatever stands there as high as his chest, `far` at most. */
  private clear(way: number, far: number): number { const o = this.ctx.player.position, h = this.d.player.facingYaw; return this.ctx.world.raycast(A.set(o.x, o.y + 1.15, o.z), B.set(Math.sin(h) * way, 0, -Math.cos(h) * way), far, true)?.distance ?? far; }
  private eager = -1; private shook = false;
  private ends(q: Quarry): void {
    const { run } = this, core = this.d.core(), best = core?.save.beat('squirrel', Math.round(run.kept * 10) / 10) ?? false, fits = LINES.map((l, i) => ({ l, i })).filter(({ l, i }) => l.when(run) && i !== last), pick = fits[Math.floor(this.life!.hab.rnd() * fits.length)] ?? { l: LINES[1], i: 1 }; last = pick.i; this.akimbo = !this.d.player.seated; this.shook = false; this.eager = -1; void q; this.legs = false; this.d.player.attend(null); this.d.player.hold(false); this.quit();
    core?.show({ name: NAME, line: pick.l.text(run), figures: [{ label: WITH, value: seconds(run.kept, 1), best }, { label: NEAREST, value: metres(run.least) }, { label: CAME, value: metres(run.came) }], choices: [{ text: AGAIN, go: () => { (core as unknown as { start?(id: string): void }).start?.('squirrel'); } }, { text: ENOUGH }] });
  }

  // ---- what he sees ----------------------------------------------------------------------------------------------------------------
  private note(n: Activity['hints'][number]['text']): void { if (this.told === n.en) return; this.told = n.en; this.said = ''; }
  /** The board changes when a number on it does, and no more than four times a second. */
  private count(dt: number, q: Quarry): void {
    if ((this.shownT -= dt) > 0 && this.said) return; const chase = this.phase === 'chases', a = chase ? seconds(Math.floor(this.t), 0) : '', b = about(q.d), hot = chase && q.d < 3.5, k = `${a} ${b} ${hot}`; if (k === this.said) return; this.said = k; this.shownT = 0.25; const note = Object.values(NOTES).find((n) => n.en === this.told); this.counts({ title: NAME, rows: [...(chase ? [{ label: WITH, value: a }] : []), { label: AWAY, value: b, hot }], ...(note ? { note } : {}) });
  }
  /** With a thumb or a stick the view turns after the squirrel by itself; whoever turns it with a mouse is left alone. */
  private helps(q: Quarry, dt: number, much: number): void {
    const { player: p } = this.d, k = p.keys, was = this.swing; this.swing = 0; if (k.device === 'mouse' || this.d.calm()) return; const o = this.ctx.player.position; if (much >= 1) p.rig.idle = 0; if (k.still < 0.35 || q.d < 1) return; const cam = this.ctx.camera, e = cam.position, near = soft(3, 1.2, q.d), on = much < 1 ? 0 : 0.2 * q.q.v, tall = 1 - soft(0.6, 1.3, cam.aspect), a = wrap(Math.atan2(q.q.O[0] + Math.sin(q.q.a) * on - e.x - (o.x - e.x) * near, -(q.q.O[2] + Math.cos(q.q.a) * on - e.z - (o.z - e.z) * near)) - p.yaw), by = soft(0.35, 0.9, k.still) * much; /* to where it will be */
    // While they run the view goes after it the quicker the nearer it is to the edge of the picture, and quickest when it is out already, for it likes to double back right past him: that way it is seen nearly all the time, and the view turns less than it would by always being quick. A picture held upright is so narrow that one jump aside is enough.
    const off = Math.abs(a), half = Math.atan(Math.tan((cam.fov * DEG) / 2) * cam.aspect), gone = much < 1 ? 0 : soft(0.5 * half, 1.5 * half, off), want = Math.sign(a) * Math.min(1.9 + 0.7 * tall + (1.3 - 0.7 * tall) * gone, Math.max(0, off - 0.06) * (2.6 + tall + 3 * gone)) * by; this.swing = was + (want - was) * (1 - Math.exp(-18 * dt)); p.yaw += this.swing * dt;
    /* and up and down, until it is a little under the middle of the picture */ const to = Math.max(-0.34, Math.min(0, Math.atan2(q.q.O[1] + 0.1 - e.y, Math.hypot(q.q.O[0] - e.x, q.q.O[2] - e.z)) + 0.15 * cam.fov * DEG)); p.pitch += (to - p.pitch) * (1 - Math.exp(-1.2 * by * dt));
  }
  /** From where the end is seen: from beside him, so that he and the trunk are both in the picture; where there is most room, where nobody stands between him and the lens or walks in there just then, and where it gets without passing behind anybody's back. There it stays: somebody may walk by, but nobody may stand there. It is not shown at all when it is nowhere. */
  private stage(q: Quarry): void {
    this.aired = 0.3; if (this.d.player.firstPerson) { this.far = 0; return; } const o = this.ctx.player.position, broad = this.ctx.camera.aspect > 1, most = broad ? 3 : 3.5, back = Math.atan2(q.q.O[0] - o.x, -(q.q.O[2] - o.z)) + Math.PI, now = this.far > 0 ? this.airy(back + this.from, most, false) : 0;
    if (now > 2.3) this.far = now; else {
      let best = now ? now + 0.35 : 1.55; this.far = now; const at = this.show > 0 ? this.round : 0; for (const by of broad ? [0.92, -0.92, 1.45, -1.45] : [0.5, -0.5, 0.95, -0.95]) { const r = this.airy(back + by, most, true); let k = r; if (r) for (let j = 1; j < 5; j++) if (this.clears(back + at + ((by - at) * j) / 5, most, false) < most - 0.3) { k = Math.max(1.56, r - 0.9); break; } if (k > best + (best < 1.6 ? 0 : 0.3)) { best = k; this.far = r; this.from = by; } }
    } if (this.show === 0) { this.round = this.from; this.out = this.far; this.roundV = this.outV = 0; }
    if (this.far && q.doing === 'up') { const a = back + this.from, { x, z } = q.q.bark; q.favours = Math.sign(wrap(Math.atan2(o.x + Math.sin(a) * this.far - x, o.z - Math.cos(a) * this.far - z) - Math.atan2(o.x - x, o.z - z))); } /* and it looks out from behind its trunk on that side */
  }
  /** Metres, `r` at most, from him in that direction (heading) to a hand's breadth before whoever stands there; with `all` also before whoever comes by in the next two seconds. */
  private clears(a: number, r: number, all: boolean): number {
    const o = this.ctx.player.position, s = Math.sin(a), c = -Math.cos(a), { folk: f, folks } = this.life!.hab; for (let i = 0; i < folks * 4; i += 4) { const x = f[i] - o.x, z = f[i + 1] - o.z, vx = f[i + 2], vz = f[i + 3], goes = vx * vx + vz * vz > 0.16; if (x * x + z * z > 90 || (goes && !all)) continue; for (let t = 0; t < (goes ? 2.2 : 0.1); t += 0.35) { const u = x + vx * t, v = z + vz * t, on = u * s + v * c; if (on > 0.4 && on < r + 0.45 && Math.abs(u * c - v * s) < 0.52 + (0.4 * on) / r) r = on - 0.45; } } return r;
  }
  /** The same, and short of walls and leaves. 0: that is too near. */
  private airy(a: number, r: number, all: boolean): number { r = this.clears(a, r, all); if (r < 1.55) return 0; const o = this.ctx.player.position; A.set(o.x, o.y + 1.2, o.z); B.set(Math.sin(a), 0.06, -Math.cos(a)).normalize(); r = Math.min(r, (this.ctx.world.raycast(A, B, r + 0.4, true)?.distance ?? 99) - 0.35, this.d.player.rig.crowns?.free(A, B, r) ?? r); return r < 1.55 ? 0 : r; }
  private lens = (dt: number): void => {
    const cam = this.ctx.camera, { player: p } = this.d, q = this.quarry, b = this.body; if (this.d.lent() || !p.cameraEnabled) return; if (!this.on && b.low + b.knees + this.show + this.wide + this.focus + this.nod < 0.002) { this.aside = this.focus = this.nod = 0; return; } const calm = this.d.calm(), first = p.firstPerson, chase = this.on && this.phase === 'chases'; if (first && b.sunk > 0.001) cam.position.y -= b.sunk - (calm ? 0 : 0.008 * b.heave * b.knees);
    if (first || this.nod > 0.001) { let k = 0; if (first && this.on && this.phase === 'rests' && q && p.rig.attending) { const e = cam.position; A.set(0, 0, -1).applyQuaternion(cam.quaternion); k = Math.max(0, Math.min(0.7, Math.atan2(q.q.O[1] - e.y, Math.hypot(q.q.O[0] - e.x, q.q.O[2] - e.z)) - 0.1 * cam.fov * DEG - Math.asin(A.y))); } this.nod += (k - this.nod) * (calm ? 1 : 1 - Math.exp(-5 * dt)); if (!first) this.nod = 0; else cam.quaternion.multiply(Q.setFromAxisAngle(A.set(1, 0, 0), this.nod)); }
    // Seen from right behind him the squirrel would run before his own legs and be hidden by them. So the lens goes over his shoulder: near and low while he steals up, higher and farther aside while he runs.
    this.wide += ((chase ? 1 : 0) - this.wide) * (calm ? 1 : 1 - Math.exp(-2.5 * dt)); const hides = 1 - soft(0, 1, this.show), low = (0.35 * b.low + 0.65 * this.focus) * (1 - this.wide) * hides, wide = this.wide * hides, long = Math.min(1, 1.78 / cam.aspect), tall = 1 - soft(0.6, 1.3, cam.aspect), { broad: O, tall: U } = this.shots, at = (i: number): number => (O.steal[i] + (U.steal[i] - O.steal[i]) * tall) * low + (O.chase[i] + (U.chase[i] - O.chase[i]) * tall) * wide;
    if (!first && low + wide > 0.004) { const y = p.yaw, wants = at(0), on = at(2) * Math.min(1, p.rig.dist / 3.4) * (1 - 1.4 * (1 - long) * wide), cx = cam.position.x, cz = cam.position.z, me = this.ctx.player.position; let cy = cam.position.y, up = 0; if (tall > 0 && q) { const D = Math.max(0.8, Math.hypot(cx - me.x, cz - me.z) - on), t = D / (D + q.d); up = Math.max(-0.2, Math.min(1.5, ((chase ? 1.55 : 1.75) - (q.q.O[1] + 0.1 - me.y) * t) / (1 - t) - cy + me.y)) * tall * Math.max(b.low * (1 - this.wide) * hides, wide); } this.lift += (up - this.lift) * (calm ? 1 : 1 - Math.exp(-4 * dt)); cy += this.lift; A.set(cx, cy, cz); B.set(Math.cos(y), 0, Math.sin(y)); const h = this.ctx.world.raycast(A, B, wants + 0.35, true), room = Math.max(0, Math.min(wants, (h?.distance ?? 99) - 0.3)); this.aside += (room - this.aside) * (room < this.aside || calm ? 1 : 1 - Math.exp(-6 * dt)); cam.position.set(cx + B.x * this.aside + Math.sin(y) * on, cy + at(1), cz + B.z * this.aside - Math.cos(y) * on); } else this.aside = this.lift = 0;
    // The nearer he gets the more he looks at it alone; when it bolts he sees everything again. The hand on the view gets finer with it.
    const eyes = this.on && this.phase === 'steals' && q ? b.low * soft(NEAR + 1, 5, q.d) : 0; this.focus += (eyes - this.focus) * (1 - Math.exp(-(eyes > this.focus ? 1.5 : 5) * dt)); if (!calm && this.focus + wide > 0.004) { const f = (1 - this.focus * (1 - (O.steal[3] + (U.steal[3] - O.steal[3]) * tall) * Math.sqrt(long))) * (1 - wide * (1 - (O.chase[3] + (U.chase[3] - O.chase[3]) * tall) * long)); /* a long low picture is wide enough as it is */ cam.fov = (Math.atan(Math.tan((cam.fov * DEG) / 2) * f) * 2) / DEG; cam.updateProjectionMatrix(); (p.rig as unknown as { fine: number }).fine *= f; }
    if (this.show > 0 && this.out > 0 && !first) { // round to his side; once there it stays, unless somebody walks in, and goes back the same way
      const k = soft(0, 1, this.show), o = this.ctx.player.position; if (q) { this.goal.set(q.q.O[0], q.q.O[1], q.q.O[2]); } if (this.far > 0) { const t = Math.min(dt, 0.05); this.outV += ((this.far - this.out) * 9 - 6 * this.outV) * t; this.out += this.outV * t; this.roundV += ((this.from - this.round) * 5 - 4.5 * this.roundV) * t; this.round += this.roundV * t; } /* it starts and stops softly */ const back = Math.atan2(this.goal.x - o.x, -(this.goal.z - o.z)) + Math.PI, broad = cam.aspect > 1, a = back + this.round * (0.35 + 0.65 * k), g = this.ctx.world; A.set(o.x + Math.sin(a) * this.out, 0, o.z - Math.cos(a) * this.out); A.y = Math.max(g.groundHeight(A.x, A.z) + 0.55, o.y + 1.42);
      B.set(o.x, o.y + 1.02, o.z).sub(A).normalize(); C.copy(this.goal).sub(A).normalize(); B.add(C).normalize().add(A); M.lookAt(A, B, UP); Q.setFromRotationMatrix(M); cam.position.lerp(A, k); cam.quaternion.slerp(Q, k); const f = upright(broad ? 58 : 60, cam.aspect); cam.fov += (f - cam.fov) * k; cam.updateProjectionMatrix();
    } cam.updateMatrixWorld();
  };
  private goal = new THREE.Vector3();
  override paint(p: Pane, dt: number): boolean {
    const q = this.quarry; if (!q || (this.phase !== 'steals' && this.phase !== 'chases') || this.d.lent()) return this.wipe(); const g = this.glass(p); return this.marks.draw(g, q, dt, this.phase === 'chases', this.slip / GRACE, (g.lens.heading * Math.PI) / 180, FREEZE[getLang()]);
  }
  override dispose(): void { const l = this.d.player.lenses, i = l.indexOf(this.lens); if (i >= 0) l.splice(i, 1); removeEventListener('keydown', this.shift); super.dispose(); }
}
/** Where the lens goes while he steals up, and while he runs: metres over his shoulder, up, and forward from where it is on a walk; and the angle of view as a share of the usual one. A squirrel is as long as a forearm: seen as widely as a campus is it would be a dot. */
const SHOTS = { broad: { steal: [0.5, -0.3, 1.1, 0.56], chase: [0.62, 0.3, 1.3, 0.92] }, tall: { steal: [0.32, 0, 1.6, 0.62], chase: [0.6, 0, 1, 0.82] } };
/** The line of the last time: not the same one twice in a row. */
let last = -1;
