import * as THREE from 'three';
import { part } from '../../core/line.ts';
import type { GameContext } from '../../core/types.ts';
import type { Action } from '../../player/input.ts';
import type { Text } from '../../ui/host.ts';
import { getLang, pick } from '../../ui/i18n.ts';
import type { Pane, Usable } from '../contracts.ts';
import { G } from '../../render/globals.ts';
import { Toy } from './kit.ts';
import { Arms } from './trees/arms.ts';
import { Device } from './trees/device.ts';
import { Hand } from './trees/hand.ts';
import { lore, PROBABLY, sentence, type Lore } from './trees/lore.ts';
import { Rule, type Marks } from './trees/rule.ts';
import { Stage, type View } from './trees/stage.ts';
import { Stand, type Tree } from './trees/stand.ts';
import { STATIONS, type Station } from './trees/stations.ts';
import * as W from './trees/words.ts';

/** `comes`: he is on his way to a good place; `turns`: the lens goes to the next tree, and he turns to it; `aims`: he moves the line; `tells`: how good it was; `sums`: all three; `leaves`: the instrument goes back into the bag. */
type Phase = 'comes' | 'turns' | 'aims' | 'tells' | 'sums' | 'leaves';
/** What came of one tree: what he measured, metres; how far that was off, as a share of the height; and something about its kind. */
interface Turn { tree: Tree; mine: number; off: number; fact: Text | null }

const DEG = Math.PI / 180, TREES = 3, /** Seconds: to the first tree, and from one to the next. */ FIRST = 1.35, NEXT = 1.25, /** Where the line begins: at his chest. Metres. */ START = 1.3, /** So near the top, as a share of the height, it is said that this could be it; and so far beside it nobody means it. */ NEAR = 0.05, FAR = 0.15;
const clamp = (x: number, a: number, b: number): number => (x < a ? a : x > b ? b : x), soft = (a: number, b: number, x: number): number => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }, wrap = (a: number): number => Math.atan2(Math.sin(a), Math.cos(a));
const O = new THREE.Vector3(), NOBODY: Usable = { x: 0, y: 0, z: 0, reach: 0, label: () => null, use: () => undefined };
/** Short tones: hertz, seconds, how loud, and when each begins. */
const tone = (...l: readonly (readonly [hz: number, s: number, loud: number, at: number])[]) => (ac: BaseAudioContext, out: AudioNode, at: number): number => { let end = 0; for (const [hz, s, loud, w] of l) { const o = ac.createOscillator(), a = ac.createGain(), t = at + w; o.type = 'triangle'; o.frequency.value = hz; a.gain.setValueAtTime(0, t); a.gain.linearRampToValueAtTime(loud, t + 0.004); a.gain.setValueAtTime(loud, t + s * 0.4); a.gain.linearRampToValueAtTime(0, t + s); o.connect(a).connect(out); o.start(t); o.stop(t + s + 0.01); end = Math.max(end, w + s + 0.02); } return end; };
const GOOD = tone([1046, 0.12, 0.13, 0], [1568, 0.3, 0.13, 0.1]), BEST = tone([1046, 0.1, 0.13, 0], [1318, 0.1, 0.13, 0.09], [1568, 0.1, 0.13, 0.18], [2093, 0.4, 0.12, 0.27]), PLAIN = tone([988, 0.12, 0.12, 0], [1175, 0.24, 0.12, 0.1]), NOT_YET = tone([330, 0.09, 0.12, 0], [294, 0.14, 0.12, 0.09]);
/** The line passes a mark of the rod: the higher, the brighter. */ const tick = (n: number): ReturnType<typeof tone> => tone([520 * Math.pow(2, Math.min(n, 40) / 24), 0.035, 0.05, 0]);

/**
 * How tall is this tree? One thing to do, and everybody has seen it done, at the frame of a door, with a pencil line over somebody's head: he moves a line to the top of the tree and says that this is it. The whole tree is in the picture, a rod stands beside it and grows with the line, and the figures go along.
 * Then a second line shows what a survey aircraft measured with a laser in the winter of 2018. Three trees, each taller than the one before, in half a minute; the game looks for a place near by where they stand free, so nobody has to know what a good tree is.
 * Nothing has to be read first: what is to be done now stands large below, with a sign that does it (src/ui/cue.ts). The figure does what a forester does with the instrument at his eye, and it looks where the line is.
 */
export default class Trees extends Toy {
  readonly name = 'trees'; arms!: Arms; device: Device | null = null; stage!: Stage; hand!: Hand; readonly rule = new Rule(); stand: Stand | null = null; private lore: Lore | null = null; phase: Phase = 'comes'; /** Seconds since it began. */ private t = 0; private run = 0; private readonly ends: (() => void)[] = [];
  /** Where he is, where he is going, and where he has been in this visit. */ here: Station | null = null; private to: Station | null = null; private used = new Set<Station>(); private arriving = false; /** His own view and his keys are borrowed; he had looked out of his own eyes. */ private lent = false; private first = false;
  trees: Tree[] = []; turns: Turn[] = []; tree: Tree | null = null; /** The line, metres in the world over the foot of the tree: where he wants it, and where it is; how high it goes; and by how much more the figures are than that, because the highest twig is not over the trunk. */ goal = START; line = START; private most = 1; scale = 1; where: 'far' | 'near' | 'over' = 'far'; private drift = 0;
  /** What stands below, so that it is only put together anew when it is something else; seconds for which he is still told that this is not the top. */ private cued = ''; private no = 0; /** The marks that the line has passed, and since when it has been quiet. */ private notch = 0; private hush = 0; /** How much of the second line there is; how much of the one that shows the way. */ private shown = 0; private faint = 0; /** He turns from here to there. */ private yaw0 = 0; private yaw1 = 0; private T = 1; private pitch = 0; private up = false; private read = false;
  /** The picture, and whether there are buttons for the thumbs. */ private size = { w: 0, h: 0, touch: false, over: 0 }; private painted = ''; private tongue = ''; private slow = 0; private card: (() => void) | null = null; private told = false;

  override async init(ctx: GameContext): Promise<void> { await super.init(ctx); const { player: p } = this.d; this.arms = new Arms(p, ctx.scene); this.stage = new Stage(ctx.world, () => p.rig.crowns); this.hand = new Hand(p.keys); p.lenses.push(this.lens); this.ends.push(ctx.events.on('player:teleport', () => { if (this.arriving && this.on && this.phase === 'comes') this.set(); })); }
  begin(): boolean {
    const { player: p, props, tell, interact } = this.d, { env } = this.ctx; if (!props) { tell(W.SAYS.failed); return false; } if (p.riding) { tell(W.SAYS.riding); return false; } if (env.weather === 'storm') { tell(W.SAYS.storm); return false; } if (env.fog > 0.09) { tell(W.SAYS.fog); return false; }
    if (p.seated) p.stand(); this.device ??= new Device(props.field); this.device.show('', '', ''); this.told = false; this.start({ id: 'trees', hints: W.KEYS, view: 'plain', still: true, cue: W.WAIT, thumbs: W.NOTHING, board: { title: W.SHORT, rows: [] } }); interact.only = NOBODY; this.comes(); return true;
  }

  // ---- to a good place ----------------------------------------------------------------------------------------------------------------
  private comes(): void { this.phase = 'comes'; this.t = 0; this.turns = []; this.card = null; this.cued = ''; this.shows({ cue: W.WAIT, thumbs: W.NOTHING, hints: W.KEYS }); this.board(); const n = ++this.run; this.come(n).catch((e: unknown) => { console.warn('trees', e); if (!this.on || n !== this.run) return; super.quit(true); this.d.tell(W.SAYS.failed); }); }
  /** He is set down where three trees stand free; everything there is made ready while it is dark. */
  private async come(n: number): Promise<void> {
    if (!this.stand || !this.lore) { const [s, l] = await Promise.all([Stand.common(this.ctx), part(lore)]); this.stand = this.stage.stand = s; this.lore = l; } if (!this.on || n !== this.run) return;
    const q = (this.to = this.finds()); if (!q) throw new Error('no place'); const [x, z] = q.trees[0]; this.arriving = true; await this.goes(q.x, q.z, Math.atan2(x - q.x, q.z - z) / DEG); if (!this.on || n !== this.run) return; this.arriving = false; if (this.here !== q) this.set();
  }
  /** A place near by where he has not been yet, where nobody sits, and whose trees are all there. A little farther is better than against the sun, or with people sitting before the trunks. */
  private finds(): Station | null {
    const { x, z } = this.ctx.player.position, s = this.stand!, sun = G.uEmSunDir.value, crowd = this.d.crowd as { /** Somebody sits or lies there, or plays. */ stays?(x: number, z: number, r: number): boolean } | undefined, far = new Map<Station, number>();
    for (const q of STATIONS) { let n = Math.hypot(q.x - x, q.z - z); for (const [a, b] of q.trees) { const u = a - q.x, v = b - q.z, l = Math.hypot(u, v), up = Math.min(0.5, 9 / l), c = (u * sun.x + v * sun.z + up * l * sun.y) / (l * Math.hypot(1, up)); n += 70 * soft(0.72, 0.96, c); if (n < 400) for (const k of [0.35, 0.7, 0.95]) if (crowd?.stays?.(q.x + u * k, q.z + v * k, 2)) n += 25; } far.set(q, n); } const l = [...STATIONS].sort((a, b) => far.get(a)! - far.get(b)!);
    for (const old of [false, true]) for (const q of l) { if (this.used.has(q) !== old || (old && q === this.here) || crowd?.stays?.(q.x, q.z, 3)) continue; const t = q.trees.map(([a, b]) => s.near(a, b, 0.5)); if (t.some((i) => i < 0)) continue; if (old) this.used.clear(); this.used.add(q); this.trees = t.map((i) => s.tree(i)); return q; } return null;
  }
  /** He stands there. */
  private set(): void {
    const { player: p, crowd } = this.d, { here } = this, q = this.to!; this.arriving = false; if (here) crowd?.keepFree?.(here.x, here.z, 0); this.here = q; crowd?.keepFree?.(q.x, q.z, 5); if (!this.lent) { this.lent = true; this.first = p.firstPerson; if (this.first) p.toggleView(); p.lent.keys = p.lent.view = true; this.hand.listen(true); } p.aim(true); p.keys.settle(); this.stage.leave(0); this.d.cut(); this.look(0);
  }

  // ---- one tree after the other -------------------------------------------------------------------------------------------------------
  /** The next one: the lens goes to it, he turns, and the line lies low again. */
  private look(i: number): void {
    const t = (this.tree = this.trees[i]), { player: p } = this.d, u = p.motor.pos; this.phase = 'turns'; this.t = 0; this.yaw0 = p.yaw; this.yaw1 = p.yaw + wrap(Math.atan2(t.x - u.x, u.z - t.z) - p.yaw); if (!i) this.yaw0 = p.yaw = this.yaw1; this.frame(this.d.calm() ? 0 : i ? NEXT : FIRST);
    this.goal = this.line = START / this.scale; this.notch = 0; this.where = 'far'; this.drift = this.no = this.shown = this.faint = 0; this.arms.admires = null; this.hand.clear(); this.cued = ''; this.shows({ cue: W.ASK[i], thumbs: W.AIMING }); this.board();
  }
  private view(): View { const { w, h } = this.size; return { w: w || innerWidth, h: h || innerHeight, fov: this.d.player.baseFov, over: this.size.over }; }
  /** The picture of this tree, as this screen has room for it. The figures are right where the line touches the highest twig. */
  private frame(seconds: number): void { const t = this.tree!, v = this.view(), { stage } = this, u = this.d.player.motor.pos, s = stage.finds(t, u, v); stage.go(s, u, v, seconds); this.T = seconds; this.scale = t.h / s.high; this.most = clamp(stage.height(v.h * 0.045), s.high * 1.05, s.high * 1.3); if (!seconds) this.d.cut(); }
  private turning(): void { const { player: p } = this.d; p.yaw = this.yaw0 + (this.yaw1 - this.yaw0) * soft(0, 1, this.T > 0 ? this.t / this.T : 1); if (this.stage.rests && this.t >= this.T) { p.yaw = this.yaw1; this.phase = 'aims'; this.t = 0; this.hand.clear(); } }
  private aims(dt: number): void {
    const t = this.tree!, { stage, hand } = this, r = hand.read(dt, t.h); let g = this.goal; if (r.at !== null) g = stage.height(r.at); else if (r.up) g = stage.height(stage.y(g) - r.up); this.goal = g = clamp(g + r.by / this.scale, 0, this.most); this.line = this.d.calm() || Math.abs(g - this.line) < 0.002 ? g : this.line + (g - this.line) * (1 - Math.exp(-dt / 0.035));
    const mine = this.line * this.scale, off = mine / t.h - 1, w = Math.abs(off) <= (this.where === 'near' ? NEAR * 1.25 : NEAR) ? 'near' : off > 0 ? 'over' : 'far'; if (w === this.where) this.drift = 0; else if ((this.drift += dt) > 0.12) { this.where = w; this.drift = 0; this.no = 0; if (w === 'near') this.d.player.keys.rumble(0.05, 0.2, 40); }
    const n = Math.floor(mine / one()); this.hush += dt; if (n !== this.notch && this.hush > 0.05) { this.notch = n; this.hush = 0; this.sound({ make: tick(n), gain: 0.5 }); } this.faint += (+(!this.turns.length && !hand.moved && !this.d.calm()) - this.faint) * (1 - Math.exp(-9 * dt)); if (r.yes) { this.answers(off); if (this.phase !== 'aims') return; } if (this.no > 0) this.no -= dt; this.asks();
  }
  /** What to do now. The question stays until he has begun, or has had time to read it. */
  private asks(): void { const { device } = this.d.player.keys, by = device === 'pad' ? 'pad' : this.size.touch || device === 'touch' ? 'touch' : 'mouse', id = this.no > 0 ? 'no' : !this.hand.moved && this.t < (this.turns.length ? 0.7 : 1.6) ? '' : this.where + by; if (id === this.cued || id === 'no' || !id) return; this.cued = id; this.shows({ cue: W.AIM(this.where, by), thumbs: this.where === 'near' ? W.RIGHT : W.AIMING }); }
  /** He says that this is the top. */
  private answers(off: number): void {
    const t = this.tree!, k = this.d.player.keys; if (Math.abs(off) > FAR) { this.no = 1.7; this.cued = 'no'; this.shows({ cue: off < 0 ? W.LOW : W.HIGH, thumbs: W.AIMING }); this.sound({ make: NOT_YET, gain: 0.6 }); k.rumble(0.2, 0.05, 90); return; }
    const mine = this.line * this.scale, kind = this.lore?.kinds[t.kind], d = apart(mine, t.h); this.goal = this.line; this.turns.push({ tree: t, mine, off: d / shown(t.h), fact: kind && this.turns.length ? sentence(kind.facts, t.kind, this.d.core()?.save) : null }); this.phase = 'tells'; this.t = 0; this.faint = 0; this.read = false; this.arms.press(); this.device!.show('HT', W.num(mine), W.unit(false).toUpperCase()); this.hand.clear(); this.says(); this.board();
    this.sound({ make: d / shown(t.h) <= 0.01 ? BEST : d / shown(t.h) <= 0.03 ? GOOD : PLAIN, gain: 0.6 }); k.rumble(0.1, 0.35, 70);
  }
  /** How good that was. Said again when he chooses another language or another unit. */
  private says(): void { const l = this.turns, q = l[l.length - 1]; if (!q) return; const { tree: t } = q, kind = this.lore?.kinds[t.kind], d = apart(q.mine, t.h), last = l.length >= TREES; this.shows({ cue: W.RESULT(W.RATED(W.long(d / (W.feet() ? 3.28084 : 1)), d < 0.05, q.off * 100), W.AND(kind ? PROBABLY(kind.name) : null, W.STOREYS(t.h)), l.length === 1 ? W.WHENCE : q.fact, last), thumbs: last ? W.LAST : W.NEXT }); }
  private tells(dt: number): void {
    const { arms, tree: t } = this, r = this.hand.read(dt, 1); this.shown = this.d.calm() ? 1 : Math.min(1, this.shown + dt / 0.55); if (!this.read && arms.ready && arms.up.x < 0.3) { this.read = true; arms.reads(1.2); arms.admires = { x: t!.x, y: t!.y + t!.h * 0.72, z: t!.z }; } if (r.yes && this.t > 0.55) { this.sound({ make: tick(12), gain: 0.6 }); if (this.turns.length < TREES) this.look(this.turns.length); else this.sums(); }
  }
  private board(): void { this.counts({ title: W.SHORT, rows: [{ label: W.TREE, value: `${clamp(this.turns.length + (this.phase === 'tells' ? 0 : 1), 1, TREES)} / ${TREES}` }] }); }

  // ---- all three ------------------------------------------------------------------------------------------------------------------------
  private sums(): void {
    const l = this.turns, m = (l.reduce((s, q) => s + q.off, 0) / l.length) * 100, core = this.d.core(), was = core?.save.best('trees') ?? null, best = !!core?.save.beat('trees', Math.round(m * 10) / 10, true) && was !== null, top = l.reduce((a, b) => (b.off < a.off ? b : a)), tall = l.reduce((a, b) => (b.tree.h > a.tree.h ? b : a)); this.phase = 'sums'; this.t = 0; this.shows({ cue: undefined, thumbs: undefined, board: undefined }); if (!core) { this.quit(); return; }
    this.card = (): void => { const zh = getLang() === 'zh', len = (v: number): string => `${v.toFixed(1)} ${W.unit(zh)}`; core.show({ name: W.NAME, line: W.TOTAL.find((q) => m <= q[0])![1], figures: [{ label: W.AVERAGE, value: len(l.reduce((s, q) => s + apart(q.mine, q.tree.h), 0) / l.length), best }, { label: W.BEST, value: len(apart(top.mine, top.tree.h)) }, { label: W.TALLEST, value: len(shown(tall.tree.h)) }], choices: [{ text: W.AGAIN, go: () => { if (this.on && this.phase === 'sums') this.comes(); } }, { text: W.ENOUGH, go: () => { this.quit(); } }] }); }; this.card();
  }
  /** The panel with the numbers goes away without an answer. */ private drops(): void { this.card = null; (this.d.core() as unknown as { results?: { drop(): void } } | null)?.results?.drop(); }

  // ---- the end --------------------------------------------------------------------------------------------------------------------------
  /** He is putting the instrument away: whoever chooses the game once more meanwhile has it again as soon as that is done. */ override get storing(): boolean { return this.phase === 'leaves'; }
  /** The first time it is put away properly, and he can walk while he does it; asked for a second time, or when he is somewhere else already, he is free at once. */
  override quit(cut = false): boolean { if (!this.on) return false; const was = this.phase; if (was === 'sums') { this.phase = 'tells'; this.drops(); } if (cut || was === 'leaves' || this.arms.doing === 'nothing') return super.quit(cut); this.phase = 'leaves'; this.t = 0; this.run++; const calm = this.d.calm(); this.stage.leave(calm ? 0 : 0.8); if (calm) this.d.cut(); this.release(); this.arms.puts(); this.shows({ hints: [], thumbs: undefined, board: undefined, cue: undefined, view: undefined, still: undefined, afoot: true }); return true; }
  private release(): void { const { player: p } = this.d; if (this.lent) { this.lent = false; p.lent.keys = p.lent.view = false; this.hand.listen(false); p.keys.settle(); if (this.first && !p.firstPerson) p.toggleView(); this.first = false; } p.aim(false); }
  protected end(cut: boolean): void { const { interact, crowd } = this.d; this.run++; this.arriving = false; this.release(); if (interact.only === NOBODY) interact.only = null; if (this.stage.on) { this.stage.leave(0); this.d.cut(); } if (this.here) crowd?.keepFree?.(this.here.x, this.here.z, 0); this.here = this.to = this.tree = null; this.arms.drop(); this.device?.object.removeFromParent(); this.up = false; this.phase = 'comes'; if (cut) this.painted = ''; }

  // ---- every frame ----------------------------------------------------------------------------------------------------------------------
  update(dt: number): void { if (dt <= 0 || !this.on || !this.device) return; try { this.live(dt); } catch (e) { super.quit(true); throw e; } }
  private live(dt: number): void {
    const { arms, stage } = this, device = this.device!, { player: p } = this.d, lent = this.d.lent(), u = p.motor.pos; if (this.ctx.env.weather === 'storm' && this.phase !== 'leaves' && !this.told) { this.told = true; this.d.tell(W.SAYS.thunder); this.quit(); if (!this.on) return; }
    if (!lent) { this.t += dt; if (this.phase === 'turns') this.turning(); else if (this.phase === 'aims') this.aims(dt); else if (this.phase === 'tells') this.tells(dt); else if (this.phase === 'sums' && this.t > 0.5 && !p.holding) { this.quit(); if (!this.on) return; } /* the card has been closed without an answer */ if ((this.slow -= dt) <= 0) { this.slow = 0.15; this.looks(); } }
    if (this.here && arms.doing === 'nothing' && this.phase !== 'leaves' && p.handsFree && !p.seated && !p.falling && p.figure) { arms.takes(); this.up = false; device.show('HT', '---', W.unit(false).toUpperCase()); } const up = this.phase === 'aims'; if (arms.ready && up !== this.up) { this.up = up; arms.raise(up, this.d.calm()); }
    const t = this.tree, k = 1 - Math.exp(-14 * dt); if (t) this.pitch += (clamp(Math.atan2(t.y + this.line - u.y - 1.6, Math.hypot(t.x - u.x, t.z - u.z)), -0.35, 1.15) - this.pitch) * k; if (this.lent) p.pitch += (0.06 - p.pitch) * k; if (stage.on && p.figure) p.figure.eyes = false; const { velocity: v } = this.ctx.player; if (arms.update(dt, p.yaw, this.pitch, Math.hypot(v.x, v.z), device, false, this.ctx.camera.aspect)) super.quit(false);
  }
  /** Another size of the picture, another language, another unit. */
  private looks(): void { const q = getLang() + W.unit(false), { w, h } = this.size, v = this.stage.shot && this.tree && (this.phase === 'aims' || this.phase === 'tells') ? this.framed : null; if (v && w && (Math.abs(v.w - w) > 1 || Math.abs(v.h - h) > 1 || (w < h && Math.abs(v.over - this.size.over) > 8))) { const k = this.scale; this.frame(this.d.calm() ? 0 : 0.3); this.goal *= k / this.scale; this.line *= k / this.scale; } this.framed = { w, h, over: this.size.over }; if (q === this.tongue) return; this.tongue = q; if (this.phase === 'tells') this.says(); else if (this.phase === 'sums' && this.d.player.holding) this.card?.(); } private framed = { w: 0, h: 0, over: 0 };
  protected override action(a: Action): void { if (a === 'jump') this.hand.says(); }
  override button(id: string, down: boolean): void { if (id !== 'ok' || !down || this.d.lent()) return; this.d.player.keys.device = 'touch'; this.hand.says(); }
  /** After the rig. */ private readonly lens = (dt: number): void => { if (this.on && this.stage.on && !this.d.lent() && this.d.player.cameraEnabled) this.stage.lens(dt, this.ctx.camera); };

  // ---- on the glass ---------------------------------------------------------------------------------------------------------------------
  override paint(p: Pane): boolean {
    const { room } = p, { stage, tree: t } = this, s = stage.shot; this.size.w = room.w; this.size.h = room.h; this.size.touch = room.touch; this.size.over = Math.max(room.left?.y ?? 0, room.right?.y ?? 0); const now = this.phase === 'turns' || this.phase === 'aims' || this.phase === 'tells'; if (!now || !t || !s || this.d.lent() || !this.here) { this.painted = ''; return this.wipe(); } const a = this.phase === 'turns' ? soft(0.62, 1, stage.gone) : 1; if (a <= 0) { this.painted = ''; return this.wipe(); }
    const tells = this.phase === 'tells', q = tells ? this.turns[this.turns.length - 1] : null, ft = W.feet(), zh = getLang() === 'zh', step = one() / this.scale, mine = this.line * this.scale, eye = this.phase === 'aims' && this.arms.up.x > 0.92 ? this.arms.eye(O) : null, go = (this.t % 2.5) / 2.5, rise = soft(0.04, 0.6, go), len = (m: number): string => `${W.num(m)} ${W.unit(zh)}`, name = (x: Text, m: number): string => `${pick(x)} ${len(m)}`;
    const m: Marks = { shot: s, line: this.line, tag: q ? name(W.YOU, q.mine) : len(mine), most: name(W.YOU, t.h), there: tells || this.where === 'near', truth: q ? this.line + (s.high - this.line) * soft(0, 1, this.shown) : null, shown: soft(0, 0.4, this.shown), says: q ? name(W.PLANE, t.h) : '', ghost: this.line + (s.high * 0.93 - this.line) * rise, faint: this.phase === 'aims' ? this.faint * soft(0, 0.06, go) * (1 - soft(0.78, 0.95, go)) : 0, eye, one: step, many: ft ? 4 : 5, count: ft ? 20 : 5 };
    const key = [m.line.toFixed(3), m.tag, m.there, m.truth?.toFixed(3), m.shown.toFixed(2), m.says, m.faint > 0.01 ? m.ghost.toFixed(2) + m.faint.toFixed(2) : '', eye ? `${Math.round(eye.x * 40)},${Math.round(eye.y * 40)},${Math.round(eye.z * 40)}` : '', room.w, room.h, room.rem, a].join('|'); if (key === this.painted && stage.rests) return true; this.painted = key; this.rule.draw(this.glass(p), m, a); return true;
  }
  override dispose(): void { super.dispose(); for (const f of this.ends) f(); this.device?.dispose(); this.device = null; const l = this.d.player.lenses, i = l.indexOf(this.lens); if (i >= 0) l.splice(i, 1); }
}
/** One mark of the rod, metres: a metre, or five feet. */ const one = (): number => (W.feet() ? 1.524 : 1);
/** A length as it stands on the screen, in his unit, and how far apart two of them are: whoever subtracts the one number there from the other finds the third. */
const shown = (m: number): number => parseFloat(W.num(m)), apart = (a: number, b: number): number => Math.abs(shown(a) - shown(b));
