import * as THREE from 'three';
import { part } from '../../core/line.ts';
import type { GameContext } from '../../core/types.ts';
import type { Action } from '../../player/input.ts';
import type { Text } from '../../ui/host.ts';
import { getLang, pick } from '../../ui/i18n.ts';
import { cap } from '../../ui/keycaps.ts';
import type { Pane, Usable } from '../contracts.ts';
import { Toy } from './kit.ts';
import { Arms } from './trees/arms.ts';
import { Device } from './trees/device.ts';
import { Eyes } from './trees/eyes.ts';
import { Eyepiece, round, type Sight } from './trees/eyepiece.ts';
import { GUESSED, heard, hears, lore, PROBABLY, sentence, spot, type Lore } from './trees/lore.ts';
import { Stage } from './trees/stage.ts';
import { Stand, type Tree } from './trees/stand.ts';
import { Survey, wires, type Job, type Why } from './trees/survey.ts';
import * as W from './trees/words.ts';

/** `waits`: his hands are not free yet; `walks`: he has it in his hand and looks for a tree; `aims`: it is at his eye, or on its way there or back; `shows`: what has come of it; `leaves`: back into the bag. */
type Phase = 'waits' | 'walks' | 'aims' | 'shows' | 'leaves';
/** What came of one tree. */
interface Turn { tree: Tree; mine: number; /** Share of the height. */ off: number; cause: W.Cause; far: number }

const DEG = Math.PI / 180, ROUNDS = 5, /** Half of what one sees through it, radians: six times nearer than with the bare eye. */ FIELD = 5.2 * DEG, /** Seconds: a shorter push on the key only lifts it, and it stays up. */ TAP = 0.25, /** Until the number stands still. */ COUNTS = 0.46;
const clamp = (x: number, a: number, b: number): number => (x < a ? a : x > b ? b : x), soft = (a: number, b: number, x: number): number => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }, wrap = (a: number): number => Math.atan2(Math.sin(a), Math.cos(a));
const E = new THREE.Euler(0, 0, 0, 'YXZ'), D = new THREE.Vector3(), O = new THREE.Vector3(), NOBODY: Usable = { x: 0, y: 0, z: 0, reach: 0, label: () => null, use: () => undefined };
/** A short tone of the instrument: hertz, seconds, how loud, and when it begins. */
const tone = (...l: readonly (readonly [hz: number, s: number, loud: number, at: number])[]) => (ac: BaseAudioContext, out: AudioNode, at: number): number => { let end = 0; for (const [hz, s, loud, w] of l) { const o = ac.createOscillator(), a = ac.createGain(), t = at + w; o.type = 'triangle'; o.frequency.value = hz; a.gain.setValueAtTime(0, t); a.gain.linearRampToValueAtTime(loud, t + 0.004); a.gain.setValueAtTime(loud, t + s - 0.014); a.gain.linearRampToValueAtTime(0, t + s); o.connect(a).connect(out); o.start(t); o.stop(t + s + 0.01); end = Math.max(end, w + s + 0.02); } return end; };
const GOT = tone([2730, 0.055, 0.16, 0]), READY = tone([2730, 0.05, 0.16, 0], [3480, 0.09, 0.15, 0.085]), NOTHING = tone([1240, 0.07, 0.13, 0], [1240, 0.07, 0.13, 0.12]);
/** The key: a click, and nothing else is heard of it. */
const CLICK = (ac: BaseAudioContext, out: AudioNode, at: number): number => { const n = Math.round(ac.sampleRate * 0.012), b = ac.createBuffer(1, n, ac.sampleRate), d = b.getChannelData(0), s = ac.createBufferSource(), f = ac.createBiquadFilter(); for (let i = 0; i < n; i++) d[i] = (Math.random() * 2 - 1) * Math.exp(-i / (n * 0.16)) * 0.22; f.type = 'bandpass'; f.frequency.value = 3100; f.Q.value = 1.1; s.buffer = b; s.connect(f).connect(out); s.start(at); return 0.02; };

/**
 * Five trees, measured as foresters do it: how far away the trunk is, how steeply one looks down to its foot and up to its top. The rest is a triangle. Afterwards the number stands beside the one that a survey aircraft found in the winter of 2018.
 * Nothing is made up on the way: the light goes out into the same wood that is drawn, the angles are those of the picture, and whoever stands too near is as far off as in life, because the crown hides its own top.
 */
export default class Trees extends Toy {
  readonly name = 'trees'; arms!: Arms; device: Device | null = null; survey: Survey | null = null; private lore: Lore | null = null; private stage!: Stage; private own!: Eyes; private lens2 = new Eyepiece(); phase: Phase = 'waits'; turns: Turn[] = []; job: Job | null = null; /** What has been read of this tree: the distance, the foot, the top. */ step = 0; private run = 0;
  /** Where he aims, radians. */ yaw = 0; pitch = 0; private eye = new THREE.Vector3(); /** Where the lens is: outside, just before the eyepiece and dark, in it, just out of it and dark; how dark; how far the circle has opened. */ view: 'out' | 'closing' | 'in' | 'leaving' = 'out'; private lid = 0; private open = 0;
  /** He wants it up; it stays up without the key; the key was down in the last picture; it has been let go since the last thing it did. */ private wish = false; private sticks = false; /** The button was touched before he had it in his hand: as soon as he has it, it goes up. */ private soon = false; private was = false; private armed = false; private near = false; private brake = false; private nudges = false; private held = 0; private time = 0;
  private sight: Sight = { line: '', bad: false, value: '', unit: '', word: '', step: 0, done: 0, way: 0, busy: false }; /** Seconds until the line says again what to do. */ private lineT = 0; /** The laser is on its way: seconds left, what comes then. */ private busy = 0; private then: (() => void) | null = null; private flick = 0; private from = { x: 0, z: 0 }; private slow = 1; private slowT = 0; private wayT = 0;
  /** Seconds since he has switched it on, 0: not yet. */ private lit = 0; private painted: Sight | null = null; /** What the picture on the glass was painted for: it stands there until one of these is another. */ private kept = { w: 0, h: 0, rem: 0, wide: 0, by: '', tongue: '' }; /** The tree with both heights is painted, and nothing in it moves. */ private hung = false; /** Pixels from the middle of the picture to its edge, as it was painted last. */ private disc = 0; private told = false; /** Language and unit of what stands in the eyepiece and on the card, and how that card is laid once more. */ private tongue = ''; private tongueT = 0; private card: (() => void) | null = null;

  override async init(ctx: GameContext): Promise<void> { await super.init(ctx); this.arms = new Arms(this.d.player, ctx.scene); this.stage = new Stage(ctx.world); this.own = new Eyes(ctx, this.d.player); this.d.player.lenses.push(this.lens); }
  begin(): boolean {
    const { player: p, props, tell, interact } = this.d, { env } = this.ctx; if (!props) { tell(W.SAYS.failed); return false; } if (p.riding) { tell(W.SAYS.riding); return false; } if (env.weather === 'storm') { tell(W.SAYS.storm); return false; } if (env.fog > 0.09) { tell(W.SAYS.fog); return false; }
    if (p.seated) p.stand(); this.device ??= new Device(props.field); this.device.show('', '', ''); this.phase = 'waits'; this.run++; this.turns = []; this.job = null; this.step = 0; this.survey?.done.clear(); this.view = 'out'; this.lid = this.open = 0; this.wish = this.sticks = this.soon = this.armed = this.was = false; this.busy = 0; this.then = null; this.time = this.lit = 0; this.told = false; this.stage.close(true);
    this.start({ id: 'trees', afoot: true, hints: W.KEYS_DOWN, thumbs: W.THUMBS_DOWN, board: { title: W.NAME, rows: [] } }); interact.only = NOBODY; this.board(); void this.load(this.run); if (env.rain > 0.25) tell(W.SAYS.rain); else if (env.night > 0.6) tell(W.SAYS.night); return true;
  }
  private async load(run: number): Promise<void> {
    if (!this.survey) try { const [s, l, w] = await Promise.all([Stand.common(this.ctx), part(lore), wires(this.d.props)]); this.lore = l; this.survey = new Survey(s, this.ctx.world, (x, z) => l.young.has(spot(x, z))); this.survey.folk = this.folk; this.survey.wire = w; const green = this.d.systems.vegetation as { bushes?(x: number, z: number, r: number): number[] } | undefined; this.survey.shrubs = (x, z, r) => green?.bushes?.(x, z, r) ?? []; } catch (e) { console.warn('trees', e); if (run === this.run && this.on) { this.d.tell(W.SAYS.failed); this.quit(); } return; }
    if (run !== this.run || !this.on) return; const { x, z } = this.ctx.player.position, s = this.survey.stand; if (s.near(x, z, 60, undefined, 9, (i) => s.own(i) && s.height(i) >= 6) < 0) this.d.tell(W.SAYS.none);
  }
  /** Put away first, then the end; at once only when he is somewhere else already. */
  /** He is putting the instrument away: whoever chooses the game once more meanwhile has it again as soon as that is done. */ override get storing(): boolean { return this.phase === 'leaves'; }
  override quit(cut = false): boolean { if (!this.on) return false; if (cut || this.phase === 'waits') return super.quit(cut); if (this.phase !== 'leaves') this.leave(); if (this.arms.doing === 'nothing') return super.quit(false); return true; }
  private leave(): void { if (this.phase === 'shows') { this.drops(); this.stage.close(); } this.wish = this.sticks = this.soon = false; if (this.phase === 'aims') this.release(); this.phase = 'leaves'; this.job = null; if (this.view === 'in') { this.lid = 1; this.d.cut(); } if (this.view !== 'out') this.view = 'leaving'; this.open = 0; this.arms.up.go(0, 0.4); this.arms.puts(); this.shows({ hints: [], thumbs: undefined, board: undefined, view: undefined, afoot: true, still: undefined }); }
  /** The panel with the numbers goes away without an answer. */ private drops(): void { (this.d.core() as unknown as { results?: { drop(): void } } | null)?.results?.drop(); }
  private release(): void { const { player: p } = this.d; p.aim(false); p.lent.keys = p.lent.view = false; }
  protected end(cut: boolean): void { const { player: p, interact } = this.d; this.run++; this.release(); if (interact.only === NOBODY) interact.only = null; if (this.view === 'in' || this.lid) this.d.cut(); this.view = 'out'; this.lid = this.open = 0; this.focus(false); this.wish = this.sticks = this.soon = false; this.job = null; this.then = null; this.busy = 0; if (this.phase === 'shows' && !cut) this.drops(); this.arms.drop(); this.own.off(); this.device?.object.removeFromParent(); this.stage.close(cut); if (p.figure) p.figure.eyes = false; this.phase = 'waits'; }

  // ---- every frame -----------------------------------------------------------------------------------------------------------------
  update(dt: number): void {
    if (dt <= 0 || !this.on || !this.device) return; const { player: p } = this.d, { arms, device } = this, lent = this.d.lent(); this.time += dt; const { env } = this.ctx; if (this.survey) { this.survey.haze = env.fog; this.survey.wet = Math.max(env.rain, env.snowfall); }
    if (this.phase === 'waits') { if (p.handsFree && !p.seated && !p.falling && p.figure) { this.phase = 'walks'; this.armed = false; arms.takes(); } return; }
    if (env.weather === 'storm' && this.phase !== 'leaves' && this.phase !== 'shows' && !this.told) { this.told = true; this.d.tell(W.SAYS.thunder); this.quit(); }
    if ((this.tongueT -= dt) <= 0) { this.tongueT = 0.15; const t = getLang() + unit(); if (t !== this.tongue) { this.tongue = t; if (this.phase === 'aims' && !this.busy) this.again(this.job, this.step); else if (this.phase === 'shows' && p.holding) this.card?.(); } } if (!lent) this.keys(dt); if (this.busy > 0 && !lent) this.counting(dt); if (!lent) this.views(dt); if (this.lineT > 0 && !lent && (this.lineT -= dt) <= 0) this.asks();
    const inside = this.view === 'in' && !lent, over = arms.update(dt, this.yaw, this.pitch, Math.hypot(this.ctx.player.velocity.x, this.ctx.player.velocity.z), device, this.own.first && !lent, this.ctx.camera.aspect); if (!inside) this.own.shows(dt, arms.sinks); device.object.visible = !inside && (this.own.near || !this.own.first); this.focus(inside); if (inside && p.figure) p.figure.eyes = true; if (over) { super.quit(false); return; }
    if (!this.lit && arms.key > 0.8) this.lit = 1e-3; if (this.lit && arms.ready && this.phase === 'walks' && !this.job) { this.lit += dt; device.show('HT', this.lit < 0.7 ? '888.8' : '---', unit().toUpperCase()); } if (this.phase === 'aims' && this.view === 'out' && !this.wish && arms.up.x < 0.3) this.lowered();
    if (this.phase === 'shows') { p.pitch += (-0.05 - p.pitch) * (1 - Math.exp(-2.5 * dt)); if (!p.holding && !this.stage.shows) this.next(); }
  }
  private keys(dt: number): void {
    const { player: p } = this.d, k = p.keys, main = k.mainHeld, hit = main && this.armed && !this.was, off = !main && this.was; if (!main) this.armed = true; this.was = main; this.held += dt; if (this.soon) { this.sticks = true; this.soon = this.phase === 'walks' && !this.raise(); }
    if (hit) { if (this.sticks && this.wish) { this.lower(); this.armed = false; } else if (this.phase === 'walks') { this.sticks = false; if (!this.raise()) this.was = false; /* he does not have it yet: whoever goes on pressing gets it then */ } } else if (off && this.wish && !this.sticks) { if (this.held < TAP) this.sticks = true; else this.lower(); }
    const near = k.near, brake = k.device === 'pad' && k.brake > 0.5 && k.moveY > -0.3; if (this.phase === 'aims' && ((near && !this.near) || (brake && !this.brake))) this.fire(); this.near = near; this.brake = brake;
  }
  protected override action(a: Action): void { if (this.phase !== 'aims') return; if (a === 'jump') this.fire(); else if (a === 'bell') this.redo(); }
  override button(id: string, down: boolean): void { if (!down || this.d.lent()) return; this.d.player.keys.device = 'touch'; /* whoever has come straight from the page of games has touched nothing else yet */ if (id === 'up') { this.sticks = true; this.soon = !this.raise(); } else if (id === 'down') this.lower(); else if (id === 'fire') this.fire(); else if (id === 'redo') this.redo(); }

  // ---- up to the eye and down again ------------------------------------------------------------------------------------------------
  private raise(): boolean {
    const { player: p } = this.d, u = this.ctx.player; if (this.phase !== 'walks' || !this.arms.ready || !u.grounded || !this.survey || p.holding || p.falling) return false; this.phase = 'aims'; this.wish = true; this.held = 0; this.nudges = false; p.aim(true); p.lent.keys = p.lent.view = true; p.keys.settle(); this.yaw = p.yaw; this.pitch = clamp(p.pitch, -0.6, 0.9); this.arms.raise(true, this.d.calm());
    if (this.job && Math.hypot(u.position.x - this.from.x, u.position.z - this.from.z) > 0.4) { this.job = null; this.step = 0; this.say(W.MOVED, 2.6, true); } else this.asks(); if (!this.job) this.tells({ value: '', unit: unit(), word: pick(W.READ[0]), step: 0, done: 0 }); this.from.x = u.position.x; this.from.z = u.position.z; this.shows({ hints: W.KEYS_SHOWN, thumbs: this.step ? W.THUMBS_UP : W.THUMBS_FIRST, view: 'plain', afoot: false, still: true }); this.board(); return true;
  }
  private lower(): void { if (this.phase !== 'aims' || !this.wish) return; this.wish = this.sticks = false; if (this.view === 'out') this.arms.raise(false, this.d.calm()); if (this.busy > 0) { this.busy = 0; const f = this.then; this.then = null; f?.(); } }
  /** The hand is down again. */
  private lowered(): void { this.release(); this.phase = 'walks'; if (this.step >= 3 && this.job) this.result(); else { this.shows({ hints: W.KEYS_DOWN, thumbs: W.THUMBS_DOWN, view: undefined, afoot: true, still: undefined }); this.board(); } }
  private views(dt: number): void {
    const up = this.arms.up.x, calm = this.d.calm(); if (this.view === 'out') { if (this.wish && this.phase === 'aims' && up > (calm ? 0.6 : 0.95)) this.view = 'closing'; }
    else if (this.view === 'closing') { this.lid = Math.min(1, this.lid + dt / 0.09); if (!this.wish) { this.view = 'leaving'; this.arms.raise(false, calm); } else if (this.lid >= 1) { this.view = 'in'; this.lid = this.open = 0; this.held = Math.min(this.held, 0.2); this.arms.eye(this.eye); this.reach(); this.d.cut(); } }
    else if (this.view === 'in') { this.open = clamp(this.open + (this.wish ? dt / 0.26 : -dt / 0.15), 0, 1); if (!this.wish && !this.open) { this.view = 'leaving'; this.lid = 1; this.arms.raise(false, calm); this.d.cut(); } }
    else { /* Out of his own eyes the dark goes more slowly: until his hands are out of the picture and nothing in the leaves remembers them. */ this.lid = Math.max(0, this.lid - dt / (this.own.first ? 0.36 : 0.17)); if (!this.lid) this.view = 'out'; }
  }
  /** Metres to the top of the tree that he looks at through the glass. Small devices draw whole boughs in place of the twigs of all trees that are not near; as far as this they draw the twigs, so that a tree is as high on them as on any other. */ private keen = 0;
  private reach(): void { const s = this.survey?.stand, t = this.job || !s ? null : s.trunk(this.eye, D.set(Math.sin(this.yaw), 0, -Math.cos(this.yaw)), 70, 0.12), q = this.job?.seen ?? (t ? s!.top(t.tree, this.eye) : null); this.keen = q ? q.far / Math.cos(q.up) : 0; }
  private focus(on: boolean): void { const f = (this.d.systems.vegetation as { field?: { glass: number } } | undefined)?.field; if (f) f.glass = on ? this.keen : 0; }
  /** After the rig: his eye goes to the eyepiece, looks through it, and comes back. */
  private readonly lens = (dt: number): void => {
    if (!this.on || this.d.lent()) { this.stage.close(true); this.own.off(); return; } const { player: p } = this.d, cam = this.ctx.camera, calm = this.d.calm(); if (this.phase === 'aims') this.looks(dt); this.own.lens(dt, this.arms.shown, this.arms.up.x);
    if (this.view === 'in') { const q = this.shake(); cam.position.copy(this.eye); cam.quaternion.setFromEuler(E.set(this.pitch + q[1], -(this.yaw + q[0]), 0)); const h = innerHeight || 1, r = this.disc || round(innerWidth, h, { t: 0, b: 0 }).r, f = (2 * Math.atan((Math.tan(FIELD) * h) / 2 / r)) / DEG; if (Math.abs(cam.fov - f) > 0.002) { cam.fov = f; cam.updateProjectionMatrix(); } cam.updateMatrixWorld(); }
    else if (this.phase === 'aims' && !p.firstPerson && !calm) { const k = soft(0.12, 0.97, this.arms.up.x); if (k > 0) { const cp = Math.cos(this.pitch), b = 0.1; this.arms.eye(O).add(D.set(-Math.sin(this.yaw) * cp * b, -Math.sin(this.pitch) * b, Math.cos(this.yaw) * cp * b)); cam.position.lerp(O, k); cam.updateMatrixWorld(); } }
    this.stage.lens(dt, cam, calm);
  };
  /** A hand that holds something to an eye is never quite still. When he has held his breath for half a second it nearly is; after a while he has to breathe again. */
  private q: [number, number] = [0, 0];
  private shake(): [number, number] { const { q, held: h, time: t } = this; if (this.d.calm()) { q[0] = q[1] = 0; return q; } const a = 0.22 * DEG * (0.15 + 0.85 * Math.exp(-Math.max(0, h - 0.5) / 0.55)) * (1 + 1.6 * soft(9, 14, h)); q[0] = a * (0.62 * Math.sin(1.31 * t + 0.4) + 0.27 * Math.sin(3.17 * t) + 0.11 * Math.sin(8.3 * t + 2)); q[1] = a * (0.66 * Math.sin(1.07 * t) + 0.24 * Math.sin(2.61 * t + 1) + 0.1 * Math.sin(7.1 * t)); return q; }
  /** Mouse, thumb or stick turn it. A slow hand points, a quick one goes from the foot to the top: as much slower than with the bare eye as things look nearer, up to three times that. */
  private looks(dt: number): void {
    const k = this.d.player.keys, x = k.lookX, y = k.lookY; k.lookX = k.lookY = k.zoom = 0; const pad = k.device === 'pad', touch = k.device === 'touch', v = Math.hypot(x, y) / Math.max(dt, 1e-3), fine = pad ? 0.13 + 0.24 * soft(0.9, 2.8, v) : touch ? 0.13 + 0.25 * soft(0.8, 7, v) : 0.17 + 0.36 * soft(0.9, 4.2, v), in2 = soft(0.35, 0.95, this.arms.up.x); let f = 1 + (fine - 1) * in2;
    if (pad || touch) { if ((this.slowT -= dt) <= 0) { this.slowT = 0.08; this.slow = this.view === 'in' && this.hits() ? 0.5 : 1; } f *= this.slow; } if (!k.moveX && !k.moveY) this.nudges = true; const n = this.nudges && this.view === 'in' ? 0.05 * dt * this.slow : 0;
    this.yaw = wrap(this.yaw + x * f + k.moveX * n); this.pitch = clamp(this.pitch - y * f + k.moveY * n, -1.25, 1.3); const p = this.d.player; p.yaw = this.yaw; p.pitch = this.pitch;
  }
  /** The light does not go through people. They are asked for once, when he presses the key. */
  private folk = (o: THREE.Vector3Like, d: THREE.Vector3Like, max: number): number => {
    const c = this.d.crowd as { around?(x: number, y: number, z: number, r: number, out: Float32Array): number; around?(x: number, z: number, r: number, out: number[]): number; about?(id: number): { doing: string } | null } | undefined, flat = Math.hypot(d.x, d.z), far = Math.min(max, 70) * flat; if (!c?.around || flat < 0.3) return Infinity;
    const ux = d.x / flat, uz = d.z / flat, rise = d.y / flat, mid = far / 2, l = new Float32Array(480), n = c.around(o.x + ux * mid, o.y - 1.6 + rise * mid, o.z + uz * mid, mid + 0.5, l); let first = Infinity;
    for (let i = 0; i < n * 4; i += 4) {
      const x = l[i] - o.x, z = l[i + 1] - o.z, a = x * ux + z * uz, side = Math.abs(x * uz - z * ux); if (a < 0.6 || a > far || a > first || side > 0.25) continue; const y = o.y + rise * a - this.ctx.world.groundHeight(l[i], l[i + 1]); if (y < 0 || y > 1.76 || side > (y < 0.85 ? 0.16 : y < 1.48 ? 0.25 : 0.12)) continue;
      if (y > 0.9 && Math.abs(l[i + 2]) + Math.abs(l[i + 3]) < 0.1) { const id: number[] = []; if (c.around(l[i], l[i + 1], 0.2, id)) { const { doing } = c.about?.(id[0]) ?? { doing: '' }; if (doing === 'lawn' || (doing === 'sit' && y > 1.3)) continue; } } first = a;
    } return first / flat;
  };
  /** What he looks for is under the cross, or nearly. */
  private hits(): boolean { const j = this.job; if (!j) { this.ray(); return !!this.survey!.stand.trunk(this.eye, D, 80, 0.016); } const foot = this.step === 1, w = wrap(this.yaw - (foot ? this.survey!.toward(j) : j.seen.way)); return Math.abs(this.pitch - (foot ? j.low : j.seen.up)) < 0.022 && Math.abs(w) < (foot ? 0.03 : 0.06); }
  private ray(): THREE.Vector3 { const q = this.shake(), a = this.yaw + q[0], b = this.pitch + q[1], c = Math.cos(b); return D.set(Math.sin(a) * c, Math.sin(b), -Math.cos(a) * c); }

  // ---- the three looks -------------------------------------------------------------------------------------------------------------
  /** He presses the key. */
  fire(): void {
    if (this.view !== 'in' || this.open < 0.85 || this.busy > 0 || !this.wish || !this.survey || this.d.lent()) return; this.arms.press(); this.sound({ make: CLICK, gain: 0.5 }); const s = this.survey, d = this.ray(), j = this.job, step = Math.min(this.step, 2); let got: string | null = null, why: Why | null = null, then: () => void;
    if (!j || step === 0) { const q = s.distance(this.eye, d); if (typeof q === 'string') why = q; else { got = num(q.far); then = () => { this.job = q; this.step = 1; this.reach(); this.device!.show('HD', got!, unit().toUpperCase()); const hides = s.hides(q), n = s.better(q); if (hides) this.say(W.HIDES[hides], 4); else if (n > q.far * 1.1) this.say(n < 60 ? W.BACK(W.metres(Math.round(n / 2) * 2, 0)) : W.BROAD, 4); else this.asks(); this.shows({ thumbs: W.THUMBS_UP }); }; } }
    else if (step === 1) { const q = s.foot(j, d); if (typeof q === 'string') why = q; else { got = deg(q); then = () => { j.foot = q; this.step = 2; this.device!.show('INC', got!, '°'); this.asks(); }; } }
    else { const q = s.top(j, d); if (typeof q === 'string') why = q; else { got = deg(q); then = () => { j.top = q; this.step = 3; this.device!.show('INC', got!, '°'); this.busy = 0.75; this.then = () => { const h = num(s.height(j)); this.tells({ value: h, unit: unit(), word: pick(W.READ[3]), done: 3, step: 3 }); this.device!.show('HT', h, unit().toUpperCase()); this.sound({ make: READY, gain: 0.6 }); this.asks(); }; }; } }
    const word = pick(W.READ[step]), u = step ? '°' : unit(), value = got; this.flick = 0; this.busy = COUNTS; this.lineT = 0; this.tells({ busy: true, bad: false, word, unit: u, value: '', way: 0 });
    this.then = () => { this.tells({ busy: false, value: value ?? '---', done: value === null ? this.step : Math.max(this.step, step + 1) }); this.sound({ make: value === null ? NOTHING : GOT, gain: 0.6 }); if (value === null) { this.d.player.keys.rumble(0.12, 0.05, 70); this.say((this.ctx.env.season === 'winter' && W.BARE[why!]) || W.NONE[why!], 2.8, true); } else { this.d.player.keys.rumble(0.05, 0.3, 50); then!(); } }; this.count = value;
  }
  private count: string | null = null;
  /** The figures run for a moment before they stand still. */
  private counting(dt: number): void { this.busy -= dt; if (this.sight.busy && (this.flick -= dt) <= 0) { this.flick = 0.055; const k = Math.max(0, this.busy / COUNTS), v = this.count === null ? 10 + Math.random() * 60 : parseFloat(this.count) + (Math.random() - 0.5) * 9 * k; this.tells({ value: v.toFixed(1) }); } if (this.busy <= 0) { const f = this.then; this.then = null; this.busy = 0; f?.(); } }
  private redo(): void { if (this.phase !== 'aims' || this.busy > 0 || !this.step) return; this.job = null; this.step = 0; this.tells({ value: '', unit: unit(), word: pick(W.READ[0]), done: 0, step: 0 }); this.asks(); this.sound({ make: CLICK, gain: 0.5 }); this.shows({ thumbs: W.THUMBS_FIRST }); }
  /** Another language or another unit, chosen with the instrument at the eye: what stands there is said again. */
  private again(j: Job | null, s: number): void { const three = s >= 3 && j && j.top !== null; this.tells({ word: pick(W.READ[three ? 3 : Math.max(0, s - 1)]), value: !j || !s ? '' : three ? num(this.survey!.height(j)) : s === 2 && j.foot !== null ? deg(j.foot) : num(j.far), unit: s === 2 ? '°' : unit() }); this.asks(); }
  /** What to do now. */
  private asks(): void { const j = this.job, s = this.survey; this.lineT = 0; this.tells({ line: pick(this.step === 1 && j && s && s.lost(j) > 0.02 * j.tree.h ? W.LOWEST : W.AIM[Math.min(this.step, 3)]), bad: false, step: this.step }); if (this.step >= 3) this.shows({ thumbs: W.THUMBS_DONE }); }
  private say(t: Text, s: number, bad = false): void { this.lineT = s; this.tells({ line: pick(t), bad, step: this.step }); }
  private tells(s: Partial<Sight>): void { const o = this.sight; for (const k of Object.keys(s) as (keyof Sight)[]) if (o[k] !== s[k]) { this.sight = { ...o, ...s }; return; } }

  // ---- what came of it --------------------------------------------------------------------------------------------------------------
  private board(): void { const l = this.turns, n = l.length; this.counts({ title: W.NAME, rows: [{ label: W.TREE, value: `${Math.min(n + 1, ROUNDS)} / ${ROUNDS}` }, ...(n ? [{ label: W.MEAN, value: `${mean(l).toFixed(1)}%` }] : [])], ...(n < 2 && this.phase !== 'aims' ? { note: n ? W.NEXT : W.WALK } : {}) }); }
  private result(): void {
    const j = this.job!, s = this.survey!, t = j.tree, mine = s.height(j), off = apart(mine, t.h) / shown(t.h), cause = s.cause(j), core = this.d.core(), { player: p } = this.d, me = this.ctx.player.position, cam = this.ctx.camera, /** As long as the card is there, the cross of a controller moves between the answers, and on a telephone the card takes the place of the sign to leave by: for both the way out stands among them. */ asks = p.keys.device === 'pad' || p.keys.device === 'touch', kind = this.lore?.kinds[t.kind], n = this.turns.length + 1, first = n === 1 && !heard('tree.guessed', core?.save); this.job = null; this.step = 0; s.done.add(t.i); this.turns.push({ tree: t, mine, off, cause, far: j.far }); this.phase = 'shows'; this.armed = false;
    if (!p.firstPerson) this.arms.reads(1.5); this.arms.admires = { x: t.x, y: t.y + t.h * 0.72, z: t.z }; if (first) hears('tree.guessed', core?.save); const fact = kind && cause === 'fine' ? sentence(kind.facts, t.kind, core?.save) : null, line = (): Text => { const why = W.WHENCE[cause](j.seen.near, s.lost(j)); return first ? (cause === 'fine' ? GUESSED : W.both(why, GUESSED)) : fact ?? (cause === 'fine' ? GUESSED : why); };
    this.shows({ board: undefined, thumbs: undefined, hints: W.KEYS_SHOWN, view: 'plain', afoot: true, still: undefined }); const r = p.rig; this.stage.open(t, mine, me, 1.62, p.firstPerson, cam.aspect, r.fov, clamp(r.cover, 0.3, 0.62), r.above, (a) => { const d = D.set(t.x - a.x, t.y + t.h * 0.96 - a.y, t.z - a.z), l = d.length(); return !s.stand.leaves(a, d.divideScalar(l), Math.max(1, l - t.r), t.i); });
    this.card = (): void => core?.show({ name: W.NAME, ...(kind ? { role: PROBABLY(kind.name) } : {}), line: line(), figures: [{ label: W.YOURS, value: len(mine) }, { label: W.LASER, value: len(t.h) }, { label: W.OFF, value: `${apart(mine, t.h).toFixed(1)} ${unit()}, ${(off * 100).toFixed(1)}%` }], choices: [{ text: n < ROUNDS ? W.ON : W.SUM, go: () => (n < ROUNDS ? this.next() : this.total()) }, ...(asks ? [{ text: W.ENOUGH, go: () => { this.quit(); } }] : [])] }); this.card(); if (!core) this.next();
  }
  private next(): void { if (!this.on || this.phase !== 'shows') return; this.stage.close(); this.phase = 'walks'; this.armed = false; this.arms.admires = null; this.arms.reads(0.01); this.device!.show('HT', '---', unit().toUpperCase()); this.shows({ hints: W.KEYS_DOWN, thumbs: W.THUMBS_DOWN, view: undefined, afoot: true }); this.board(); }
  private total(): void {
    if (!this.on) return; const l = this.turns, m = mean(l), core = this.d.core(), was = core?.save.best('trees') ?? null, best = !!core?.save.beat('trees', Math.round(m * 10) / 10, true) && was !== null, top = l.reduce((a, b) => (b.off < a.off ? b : a)), tall = l.reduce((a, b) => (b.mine > a.mine ? b : a)), many: Record<string, number> = {}; for (const q of l) if (q.cause !== 'fine') many[q.cause] = (many[q.cause] ?? 0) + q.off; const worst = (Object.keys(many) as W.Cause[]).sort((a, b) => many[b] - many[a])[0] ?? 'fine'; this.stage.close();
    this.card = (): void => core?.show({ name: W.NAME, line: W.TOTAL.find((q) => m <= q[0])?.[1] ?? W.MOSTLY[worst], figures: [{ label: W.AVERAGE, value: `${m.toFixed(1)}%`, best }, { label: W.BEST, value: `${(top.off * 100).toFixed(1)}%` }, { label: W.TALLEST, value: len(tall.mine) }], choices: [{ text: W.AGAIN, go: () => { this.turns = []; this.survey?.done.clear(); this.next(); } }, { text: W.ENOUGH, go: () => { this.quit(); } }] }); this.card();
  }

  // ---- on the glass ----------------------------------------------------------------------------------------------------------------
  override paint(p: Pane, dt: number): boolean {
    if (!this.on || this.d.lent()) { this.painted = null; this.hung = false; return this.wipe(); } const { room } = p, kept = this.keeps(room.w, room.h, room.rem);
    if (this.view === 'in') { this.hung = false; if ((this.wayT -= dt) <= 0) { this.wayT = 0.1; this.way(); } if (this.painted === this.sight && this.open >= 1 && kept) return true; const g = this.glass(p); this.painted = this.open >= 1 ? this.sight : null; const q = round(g.w, g.h, g.pads); this.disc = q.r; this.lens2.draw(g, q, this.open, this.sight, g.face.width / g.w, room.touch ? [] : this.help()); return true; }
    this.painted = null; this.disc = 0; if (this.lid > 0) { this.hung = false; this.lens2.dark(this.glass(p), this.lid); return true; } if (this.stage.shows && this.turns.length) { if (this.hung && kept && this.stage.rests) return true; const g = this.glass(p), t = this.turns[this.turns.length - 1]; this.hung = false; if (this.stage.draw(g, dt, `${pick(W.YOU)} ${len(t.mine)}`, `${pick(W.THEN)} ${len(t.tree.h)}`)) { this.hung = this.stage.rests; return true; } } this.hung = false; return this.wipe();
  }
  private keeps(w: number, h: number, rem: number): boolean { const k = this.kept, { aspect } = this.ctx.camera, { device } = this.d.player.keys, { tongue } = this; if (k.w === w && k.h === h && k.rem === rem && k.wide === aspect && k.by === device && k.tongue === tongue) return true; k.w = w; k.h = h; k.rem = rem; k.wide = aspect; k.by = device; k.tongue = tongue; return false; }
  /** Which way to go when what he looks for is out of the picture. */
  private way(): void { const j = this.job; if (!j || this.busy > 0 || this.step > 2) { this.tells({ way: 0 }); return; } const d = (this.step === 1 ? j.low : j.seen.up) - this.pitch; this.tells({ way: Math.abs(d) > FIELD * 0.9 ? Math.sign(d) : 0 }); }
  /** The keys, for whoever has some: they stand in the black beside the picture. Where there are buttons for the thumbs they say the same. */
  private help(): readonly (readonly [string, string])[] { const pad = this.d.player.keys.device === 'pad'; return [[pad ? 'A' : pick(W.SPACE), pick(W.MEASURE)], [pad ? 'B' : cap('B'), pick(W.REDO)], [pad ? 'RT' : pick(W.MOUSE), pick(this.sticks ? W.PRESS : W.LET_GO)]]; }
  override dispose(): void { super.dispose(); this.device?.dispose(); this.device = null; }
}
const mean = (l: readonly Turn[]): number => (l.reduce((s, t) => s + t.off, 0) / Math.max(1, l.length)) * 100;
/** On the instrument: metres or feet to a tenth, degrees to a tenth. */
const unit = (): string => (W.feet() ? 'ft' : 'm'), num = (m: number): string => (W.feet() ? m * 3.28084 : m).toFixed(1), deg = (r: number): string => (r / DEG).toFixed(1), len = (m: number): string => `${num(m)} ${unit()}`;
/** A length as it stands on the screen, and how far apart two of them are: whoever subtracts the one number there from the other finds the third. */
const shown = (m: number): number => parseFloat(num(m)), apart = (a: number, b: number): number => Math.abs(shown(a) - shown(b));
