import * as THREE from 'three';
import type { GameContext, GameSystem } from '../../core/types.ts';
import { upright } from '../../player/camera.ts';
import type { Action } from '../../player/input.ts';
import { clamp, damp, smooth, wrap } from '../../player/motor.ts';
import type { PlayerSystem } from '../../player/player.ts';
import type { Text } from '../../ui/host.ts';
import type { Game, Handling, Play, Spot3, Stage, Trio } from '../contracts.ts';
import { follow, frameOf, glide, grasp, held, holding, toward, type Hold } from '../hands.ts';
import type { InteractSystem } from '../interact.ts';
import type { Pastime } from '../play.ts';
import { AWAY, Battery } from './battery.ts';
import { Flight, Way, type Wish } from './flight.ts';
import { plainCraft, plainRemote, type Craft, type Remote } from './model.ts';
import { Panel } from './panel.ts';
import type { Roofs } from './roofs.ts';
import { BACK, FILM_BACK, FILM_BACK_TALL, FILM_GO, FILM_GO_TALL, GO, HANGS, LEFT_BACK, LEFT_GO, OUT, RIGHT_BACK, RIGHT_GO, SPINE_BACK, SPINE_GO } from './script.ts';
import type { Sight } from './sight.ts';

/** The scan of the campus (src/render/lidar.ts), as far as the drone needs it. */
export interface Scanner { /** Makes its programs, so that nothing stands still when it is asked for. */ ready(): void; /** Metres the ring has come, −1 when nothing is scanned. */ readonly reach: number; readonly on: boolean; start(at: THREE.Vector3): void; /** `at`: from where the picture comes back. */ end(now?: boolean, at?: THREE.Vector3): void; update(dt: number): void; dispose(): void }
export interface DroneDeps {
  player: PlayerSystem; interact: InteractSystem; crowd?: Partial<Pick<Stage, 'noticed' | 'keepFree'>>; /** The two models; without it plain ones do. */ models?(): Promise<{ craft: Craft; remote: Remote }>;
  /** The picture jumps: nothing of the last one holds. */ cut?(): void; /** Photo mode, or a page over the whole picture, has the lens. */ lent?(): boolean; tell?(line: Text): void; scanner?(): Promise<Scanner>; /** The houses for somebody who flies. */ roofs?(): Promise<Roofs>; /** Something drives here, or within `r` metres. */ street?(x: number, z: number, r: number): boolean; calm?(): boolean; /** The key was pressed: whatever else is going on ends first, then `start` is called. */ ask?(): void;
}
/** Seconds the iris needs to close, and to open again. */
export const IRIS = 0.3;
/** Metres from the lens to where the picture begins: beside a figure, and in the air. */
const ONFOOT = 0.12, ALOFT = 0.4;
type Phase = Sight['phase'];
const DEG = Math.PI / 180, UP = new THREE.Vector3(0, 1, 0), ONE = new THREE.Vector3(1, 1, 1), SURE = /grass|turf|concrete|brick|stone|gravel|mulch|dirt|wood/;
/** The first way out, metres from him, up and aside, the best one first; whoever wants to see it all the way takes none of the last ones, which are for places without room. */
const WAYS = [[22, 17, 0], [16, 19, 0], [20, 18, 9], [20, 18, -9], [9, 21, 0], [3, 22, 0], [-9, 21, 0], [14, 8, 0], [9, 5, 0]] as const, LONG = 7;
const P = new THREE.Vector3(), Q = new THREE.Quaternion(), Q2 = new THREE.Quaternion(), S = new THREE.Vector3(), M = new THREE.Matrix4(), V = new THREE.Vector3(), W = new THREE.Vector3(), E = new THREE.Euler(0, 0, 0, 'YXZ'), F = new THREE.Vector3(), ME = new THREE.Vector3();
/** Radians: how the lens looks over the campus when the drone has come up, a little down and level enough to fly ahead. */
const OVER = -10 * DEG;
/** The mouse has every direction. Up and down have their keys as well, straight and without turning the lens, and whoever flies shall know of them: out of its lens, and from beside him. */
type Hint = { key: string; pad?: string; text: Text; out?: true };
const AHEAD: Hint = { key: 'key.left', pad: '', text: { en: 'ahead', zh: '前进' } }, FLY: Hint = { key: 'W A S D', text: { en: 'fly', zh: '飞行' } }, HIGHER: Hint = { key: 'key.space', pad: 'RT', text: { en: 'up', zh: '上升' } }, LOWER: Hint = { key: 'C', pad: 'LT', text: { en: 'down', zh: '下降' } }, FAST: Hint = { key: 'Shift', pad: 'L ↓', text: { en: 'faster', zh: '加速' } }, /** Whoever has had enough looks for a word that says so; that it flies home by itself then is the second half of it. */ HOME: Hint = { key: 'F', pad: 'B', text: { en: 'exit and fly home', zh: '退出并返航' }, out: true };
const INSIDE: Hint[] = [{ key: 'key.mouse', text: { en: 'turn, climb, dive', zh: '转向、升降' } }, AHEAD, FLY, HIGHER, LOWER, FAST, { key: 'E', text: { en: 'laser scan', zh: '激光扫描' } }, { key: 'V', text: { en: 'pilot’s view', zh: '操控者' } }, HOME], BESIDE: Hint[] = [{ key: 'key.mouse', text: { en: 'turn, higher, lower', zh: '转向、升降' } }, AHEAD, FLY, HIGHER, LOWER, FAST, { key: 'V', text: { en: 'back to its lens', zh: '回到镜头' } }, HOME];

/**
 * A drone of one's own.  He sits down, takes it out of his bag and lets it go from his open hand; the lens follows it, goes in at its camera, and from then on the visitor sees what it sees and flies it.
 * On the way back it finds home by itself, comes to his palm, is folded and put away, and he gets up again.  What the body does is written in script.ts, how it flies in flight.ts.
 */
export class DroneSystem implements GameSystem, Pastime {
  readonly name = 'drone'; private ctx!: GameContext; phase: Phase = 'off'; /** Seconds in the script. */ t = 0; private hasty = false; private times = 0; flight!: Flight; private scan: Scanner | null = null; private roofs: Roofs | null = null; /** The houses are known, or will not be. */ private known = false; private asked = false; /** What is to be seen on the controller. */ private panel: Panel | null = null; /** Seconds for which his left thumb is still on the button for the way home. */ private calls = 0;
  private craft: Craft = plainCraft(); private remote: Remote = plainRemote(); private real = false; private plan: Handling = { left: grasp(), right: grasp(), lean: 0, twist: 0, gaze: null }; private look: Spot3 = { x: 0, y: 0, z: 0 }; private aim = grasp(); /** Whose hands they are; how the right one has the drone in this picture. */ private build: 'f' | 'm' = 'm'; private lies: Hold | null = null; private elbows: Record<'left' | 'right', Trio> = { left: [0, 0, 0], right: [0, 0, 0] };
  /** Where he sits: the ground under him, and the way he faces; radians like the view's. */ private seat = new THREE.Matrix4(); private yaw = 0; /** The lens is at his right (1) or at his left, and so much of the way there is free. */ private side = 1; private room = 1; /** Metres free round him in sixteen directions, from ahead on round his right; seconds since the lens left the visitor's own place; the way it goes round; the still picture it shows to whom moving ones make ill. */ private ring: number[] = []; private since = 0; private round = 0; private shot = 0; /** 1 on the grass, where he leans back on his hands, less on a bench. */ private bow = 1; private chest = new THREE.Matrix4(); private rest = new THREE.Matrix4(); private at = new THREE.Matrix4(); private from = new THREE.Matrix4(); private left = false; private power = 0; private hang = new THREE.Vector3();
  /** It flies by itself: away from him in the first seconds, and home. */ private way: { path: Way; t: number } | null = null; /** The iris is closed until then; what happens when it is. */ private gate: { t: number; then: () => void } | null = null; private boot = -1; private outside = false; private az = 0; private el = 0; private span = 1; private mx = 0; private my = 0; private seen = 0;
  /** What was so before. */ private before = { first: false, seated: false }; private walk = { x: 0, z: 0, heading: 0, t: 0, most: 0 }; private wish: Wish = { x: 0, y: 0, up: 0, fast: false, level: false }; /** It has begun to climb; how fast the script went then; radians its lens still has to go up from him to the campus; metres the mouse has asked for, up or down, from beside him. */ private gone = false; private pace = 1; private rise = 0; private tall = 0; private twist = 0; private call = 0; private fov = 60;
  /** What it flies on, and where that is filled again (battery.ts). */ readonly cell = new Battery(); private airborne = false; private rests = 0; /** Seconds for which a second touch of the battery brings it home. */ private asks = 0;
  /** For the tests: the script stands still there. */ halt = NaN;
  get games(): readonly Game[] { return [{ id: 'drone', icon: 'drone', name: { en: 'Drone', zh: '无人机' }, line: { en: 'Sit down, let it go from your hand, and see the campus from above. The laser scan shows what this campus was made from. A battery lasts about four minutes, then the drone comes home by itself; go on to another place, and it is charged on the way. (On the real campus, ask the university first.)', zh: '坐下来，从掌心放飞，从空中看校园。激光扫描会让你看到这座校园是用什么数据建成的。一块电池大约能飞 4 分钟，快用完时会自己飞回来；换个地方，路上就能充好。（在真实校园里放飞，请先征得学校同意。）' }, best: this.cell.spent ? this.charging : null }]; }
  /** How far its battery is, and what fills it. */
  private get charging(): Text { const k = Math.round(this.cell.level * 100), m = this.cell.togo; return { en: `Its battery is charging in your bag: ${k}%. Some ${Math.ceil((m * 3.281) / 50) * 50} feet further away it can fly again.`, zh: `电池正在包里充电：${k}%。再走远约 ${Math.ceil(m / 10) * 10} 米，就能重新放飞。` }; }
  readonly sight: Sight;
  constructor(private d: DroneDeps) {
    const s = this; this.sight = { get phase() { return s.phase; }, get lens() { return s.through; }, get shut() { return s.gate !== null; }, get boot() { return s.boot; }, get flight() { return s.flight; }, get free() { return s.phase === 'fly' && !s.way; }, get outside() { return s.outside; }, get scan() { return s.scan?.on ? s.scan.reach : -1; }, origin: new THREE.Vector3(), get home() { return s.hang; }, get distance() { return Math.hypot(s.flight.pos.x - s.hang.x, s.flight.pos.z - s.hang.z); }, get wind() { return Math.hypot(s.ctx.env.wind.x, s.ctx.env.wind.z); }, sees(x, y, z, own) { const R = s.roofs, o = s.flight.pos; if (!R?.ready) return true; V.set(x - o.x, y - o.y, z - o.z); const l = V.length(); if (l < 4) return true; const t = R.meets(o, V.multiplyScalar(1 / l), l - 2); return t >= l - 2 || own(o.x + V.x * (t + 0.7), o.z + V.z * (t + 0.7)); }, get haste() { return s.phase === 'home' && s.way ? s.way.path.haste * (s.hasty ? 2 : 1) : 1; }, cell: s.cell, get asked() { return s.asks > 0; } };
  }
  async init(ctx: GameContext): Promise<void> {
    this.ctx = ctx; const { player, interact } = this.d; void interact; this.flight = new Flight(ctx.world, () => player.bounds, () => player.rig.crowns, () => (this.roofs?.ready ? this.roofs : null)); this.known = !this.d.roofs; player.keys.onAction((a) => this.act(a)); player.lenses.push(this.leads); ctx.events.on('player:teleport', () => { if (this.phase !== 'off') this.stop(); });
  }
  dispose(): void { this.stop(); const l = this.d.player.lenses, i = l.indexOf(this.leads); if (i >= 0) l.splice(i, 1); this.craft.dispose(); this.remote.dispose(); this.panel?.dispose(); this.scan?.dispose(); }
  /** The visitor sees out of the drone. */
  private get through(): boolean { return (this.phase === 'fly' || this.phase === 'home') && !this.outside; }
  /** The houses for somebody who flies, once they are known. */ get houses(): Roofs | null { return this.roofs?.ready ? this.roofs : null; }
  /** Something is going on with it. */ get active(): boolean { return this.phase !== 'off'; }
  /** The wind in its microphone and the voice of its blades, 0 … 1, for the ear; how far away it is. */
  get heard(): { x: number; y: number; z: number; power: number; load: number; far: number; through: boolean; rush: number } | null { if (this.phase === 'off' || this.power <= 0) return null; const c = this.through ? 0 : this.craft.object.position.distanceTo(this.ctx.camera.position), f = this.flight, v = f.vel.length(); const { x, y, z } = this.craft.object.position; return { x, y, z, power: this.power, load: this.phase === 'fly' || this.phase === 'home' || (this.phase === 'launch' && this.gone) ? clamp(0.25 + v * 0.02 + Math.max(0, f.vel.y) * 0.06 + Math.hypot(f.lean.x, f.lean.y) * 0.5, 0, 1) : 0.25, far: c, through: this.through, rush: this.through ? clamp(v / 26, 0, 1) : 0 }; }
  private inside = { id: 'drone' as const, hints: INSIDE, thumbs: [{ id: 'view', icon: 'eye', text: { en: 'View', zh: '视角' } }, { id: 'scan', icon: 'scan', text: { en: 'Scan', zh: '扫描' } }, { id: 'home', icon: 'home', text: { en: 'Exit', zh: '退出' }, out: true as const }] };
  private beside = { id: 'drone' as const, hints: BESIDE, thumbs: this.inside.thumbs.filter((b) => b.id !== 'scan') };
  activity(): ReturnType<Play['activity']> { return this.phase === 'fly' || this.phase === 'home' ? (this.outside ? this.beside : this.inside) : null; }
  /** A button at the right thumb. */
  button(id: string, down: boolean): void { if (id === 'battery') { if (down && this.phase === 'fly' && !this.gate) { if (this.asks > 0) this.goHome(); else this.asks = 4; } } else if (down) this.act(id === 'scan' ? 'use' : id === 'view' ? 'view' : 'drone'); }
  /** Before anything is out of the backpack it is over at once; a drone in his hand is put away again; one in the air comes home. */
  quit(): boolean { const { phase } = this; if (phase === 'off') return false; if (phase === 'look' || phase === 'walk') this.stop(); else if (phase === 'home' || phase === 'land') this.hasty = true; else this.back = true; return true; }
  /** He wants it back, and gets it as soon as the iris is open. */ private back = false;
  private returns(): void {
    const p = this.d.player; if (this.phase === 'fly') { this.back = false; this.goHome(); } else if (this.phase === 'launch') { this.back = false; if (this.craft.object.parent) this.through2(() => { if (this.gone) { this.way = null; this.at.compose(this.hang, this.nose(this.yaw + Math.PI, Q), ONE); } this.lands(this.left ? 0 : BACK.down); }); else { const up = !this.before.seated; this.stop(); if (up && p.seated) p.stand(); } }
  }

  start(id: string): boolean { if (id !== 'drone') return false; if (this.phase === 'off') this.begin(); return true; }
  private act(a: Action): void {
    const { phase } = this; if (phase === 'off') { if (a === 'drone') { if (this.d.ask) this.d.ask(); else this.begin(); } return; } if (this.d.lent?.()) return;
    if (phase !== 'fly') { if (a !== 'namesOff') this.hasty = true; return; } if (a === 'drone' || a === 'guide' || a === 'bell') this.goHome(); else if (a === 'view') this.other(); else if (a === 'use') this.survey();
  }

  // ---- before and after ----------------------------------------------------------------------------------------------------
  private begin(): void {
    const p = this.d.player, tell = (en: string, zh: string): void => this.d.tell?.({ en, zh }); if (this.cell.spent) { this.d.tell?.(this.charging); return; } if (p.riding) { tell('Get off first, then the drone can fly.', '先下车，再放飞无人机。'); return; } if (p.aiming || p.holding || p.falling) return;
    void this.fetch(); p.busy = p.patient = true; p.lent.keys = p.lent.view = true; p.keys.flies = true; p.autopilot = null; this.before = { first: p.firstPerson, seated: p.seated }; this.t = 0; this.hasty = this.back = false; if (this.known) { this.goes(); return; }
    // The first time he looks up whether the sky is free, and meanwhile the houses come from the net.
    this.phase = 'look'; const q = this.ctx.player.position, a = p.seated ? p.facingYaw : p.yaw, l = this.look, h = this.plan; l.x = q.x + Math.sin(a) * 5; l.y = q.y + 6.5; l.z = q.z - Math.cos(a) * 5; h.gaze = l; h.head = h.face = undefined; h.lean = h.twist = 0; follow(RIGHT_GO, 0, h.right!); follow(LEFT_GO, 0, h.left!); if (p.handsFree) p.use(h);
  }
  /** To the place where he sits down. */
  private goes(): void {
    const p = this.d.player, spot = this.spot(); if (!spot) { this.phase = 'look'; this.stop(); this.d.tell?.({ en: 'There is no room here: a drone needs open sky and a few steps of free ground.', zh: '这里放不开：无人机需要头顶开阔、身前有几步空地。' }); return; }
    p.use(null); if (p.firstPerson) p.toggleView(); this.left = false; this.power = 0; this.t = 0; this.boot = -1; this.way = null; this.gate = null; this.outside = false; this.shot = 0; this.times++; const q = this.ctx.player.position, l = Math.hypot(spot.x - q.x, spot.z - q.z), pace = clamp(l / 1.9, 0.5, 3.4); this.walk = { ...spot, t: 0, most: 1.5 + l / pace };
    if (p.seated) this.phase = 'seat'; else { this.phase = 'walk'; if (l > 0.12) p.dash(spot.x, spot.z, pace); }
  }
  /** The finer models and the scanner come from the net at the first flight, or a little sooner. */
  async fetch(): Promise<void> {
    if (this.asked) return; this.asked = true; const { models, scanner, roofs } = this.d; await Promise.all([
      roofs?.().then((r) => { this.roofs = r; }, (e: unknown) => { this.known = true; console.warn('roofs', e); }),
      models?.().then(({ craft, remote }) => { if (this.real) return; this.real = true; for (const o of [this.craft, this.remote]) o.dispose(); this.craft = craft; this.remote = remote; if (remote.screen) { this.panel = new Panel(); remote.screen.material.emissiveMap = this.panel.map; remote.screen.material.needsUpdate = true; } }, (e: unknown) => console.warn('drone', e)),
      scanner?.().then((s) => { this.scan = s; s.ready(); }, (e: unknown) => console.warn('scanner', e)),
    ]);
  }
  /** A place to sit where a drone can go up: level, free ahead and above, nothing that drives, no water. Here, or within a few steps; and of those the first from which he sees it all the way up. */
  private spot(): { x: number; z: number; heading: number } | null {
    const { world: w } = this.ctx, p = this.ctx.player.position, me = this.d.player, yaw = me.seated ? me.facingYaw : me.yaw, crowns = me.rig.crowns, free = (x: number, y: number, z: number, h: number): boolean => { const s = Math.sin(h), c = Math.cos(h); V.set(s, 0, -c); for (const up of [0.5, 1.5]) if (w.raycast(P.set(x, y + up, z), V, 2.2)) return false; P.set(x + s * HANGS[2], y + HANGS[1], z - c * HANGS[2]); return !w.raycast(P, UP, 9) && !((this.roofs?.top(P.x, P.z) ?? -Infinity) > P.y - 1) && !crowns?.among(P.x, P.y, P.z) && !crowns?.among(P.x, P.y + 0.8, P.z); };
    if (me.seated) return free(p.x, p.y, p.z, yaw) ? { x: p.x, z: p.z, heading: yaw / DEG } : null; let next: { x: number; z: number; heading: number } | null = null, tries = 0;
    for (const r of [0, 0.9, 1.7, 2.6, 3.6, 4.8, 6.4, 8.4, 10.8]) for (let i = 0, n = r ? 8 : 1; i < n; i++) {
      const a = yaw + (i % 2 ? 1 : -1) * Math.ceil(i / 2) * (Math.PI / 4), x = p.x + Math.sin(a) * r, z = p.z - Math.cos(a) * r, y = w.floorHeight(x, z, p.y + 0.7), on = w.surfaceAt(x, z); if (Math.abs(y - p.y) > 0.6 || !(SURE.test(on) || (on === 'asphalt' && this.d.street)) || this.d.street?.(x, z, on === 'asphalt' ? 4.2 : 2.6) /* a crossing laid with bricks is a street too; where cars only stand there is room for him */) continue; let low = y, high = y;
      for (let k = 0; k < 8; k++) { const q = (k * Math.PI) / 4, h = w.floorHeight(x + Math.sin(q) * 0.42, z - Math.cos(q) * 0.42, y + 0.7); low = Math.min(low, h); high = Math.max(high, h); } if (high - low > 0.17) continue; V.set(x, y, z); w.resolveCapsule(V, 0.5, 1.3); if (Math.hypot(V.x - x, V.z - z) > 0.02) continue; if (r) { V.set(x - p.x, 0, z - p.z).normalize(); if (w.raycast(P.set(p.x, p.y + 0.8, p.z), V, r)) continue; }
      for (let k = 0; k < 8; k++) { const h = yaw + (k % 2 ? 1 : -1) * Math.ceil(k / 2) * (Math.PI / 4); if (!free(x, y, z, h)) continue; const at = { x, z, heading: wrap(h) / DEG }; if (this.draws(new THREE.Vector3(x + Math.sin(h) * HANGS[2], y + HANGS[1], z - Math.cos(h) * HANGS[2]), h, true)) return at; next ??= at; if (++tries > 24) return next; }
    }
    return next;
  }
  /** Everything as it was, at once. */
  private stop(): void {
    const p = this.d.player, { cell } = this, over = this.phase === 'land'; if (this.phase === 'off') return; this.phase = 'off'; p.use(null);
    if (this.airborne) { this.airborne = false; cell.lands(this.seat.elements[12], this.seat.elements[14]); if (over && cell.spent) this.d.tell?.({ en: `${cell.forced ? 'The battery is empty.' : 'There is not enough left in the battery for another flight.'} It is charged in your bag while you go on: some ${Math.round((AWAY * 3.281) / 100) * 100} feet from here the drone can fly again.`, zh: `${cell.forced ? '电池用完了' : '剩下的电不够再飞一次'}，会在包里边走边充。换个地方，离开这里约 ${AWAY} 米就能再次放飞。` }); }
    p.busy = p.patient = p.keys.flies = false; p.lent.keys = p.lent.view = false; this.gone = false; this.craft.object.removeFromParent(); this.remote.object.removeFromParent(); this.way = this.gate = null; this.power = 0; this.scan?.end(true); if (this.before.first && !p.firstPerson) p.toggleView(); this.d.crowd?.keepFree?.(0, 0, 0);
  }
  private get calm(): boolean { return this.d.calm?.() ?? this.d.player.calm; }
  /** The iris closes, something happens in the dark behind it, and it opens again. */
  private through2(then: () => void): void { if (!this.gate) this.gate = { t: IRIS + 0.04, then }; }

  // ---- every frame ---------------------------------------------------------------------------------------------------------
  update(dt: number): void {
    if (dt <= 0) return; if (this.phase === 'off') { if ((this.rests -= dt) <= 0) { this.rests = 0.5; const { x, z } = this.ctx.player.position; if (this.cell.charges(x, z)) this.d.tell?.({ en: 'The drone is charged and can fly again.', zh: '无人机充满电了，可以再次放飞。' }); } return; } const p = this.d.player; if (this.roofs && !this.known) this.known = this.roofs.work(this.phase === 'look' ? 3 : 1); if (this.gate && (this.gate.t -= dt) <= 0) { const f = this.gate.then; this.gate = null; f(); if ((this.phase as Phase) === 'off') return; } if (this.back && !this.gate) { this.returns(); if ((this.phase as Phase) === 'off') return; }
    if (this.phase === 'look') { this.quiet(); this.t += dt; if ((this.known && this.t > (this.hasty ? 0.2 : 0.7)) || this.t > 2.6) this.goes(); return; }
    const quick = this.hasty ? 2.4 : this.times > 1 ? 1.4 : 1; if (this.phase === 'walk') { const q = this.ctx.player.position, w = this.walk; w.t += dt; if ((Math.hypot(w.x - q.x, w.z - q.z) < 0.3 && p.handsFree) || w.t > w.most) { p.sit('lawn', w.heading); this.phase = 'seat'; } this.quiet(); return; }
    if (this.phase === 'seat') { this.quiet(); if (p.rested < 0 || !p.handsFree) return; this.settle(); } this.place(); const free = Number.isFinite(this.halt);
    if (this.phase === 'launch' || this.phase === 'land') { this.eager(); this.t = free ? this.halt : this.t + dt * quick; this.since = free ? this.halt : this.since + dt * quick; } if (this.boot >= 0) this.boot += dt;
    if (this.phase === 'launch') { this.launching(); this.things(dt); if (this.t >= GO.seen - (IRIS + 0.04) * quick && !free) this.through2(() => this.enter()); }
    else if (this.phase === 'land') { this.landing(); this.catching(dt); if (this.t >= BACK.away + 0.35 && !this.before.seated && p.seated) p.stand(); if (this.t >= BACK.over) this.stop(); }
    else this.scan?.update(dt);
  }
  /** Where the lens is: called right after the visitor's own rig has written it, before anything else looks where it is. */
  private leads = (dt: number): void => { this.lead(dt); this.glass(); };
  /** In the air nothing comes as near as to somebody on foot. With a picture that begins a little farther out the card tells the depths of distant roofs apart three times as finely: what lies close together there does not flicker. */
  private glass(): void { const cam = this.ctx.camera, near = this.through && !this.d.lent?.() ? ALOFT : ONFOOT; if (cam.near !== near && (near === ALOFT || cam.near === ALOFT)) { cam.near = near; cam.updateProjectionMatrix(); } }
  private lead(dt: number): void {
    const { phase } = this, lent = this.d.lent?.() ?? false; if (phase === 'fly' || phase === 'home') this.fly(dt, lent); else if (lent) return; else if (phase === 'launch') this.film(this.ctx.camera.aspect < 1 ? FILM_GO_TALL : FILM_GO, smooth(0, 2, this.since), true); else if (phase === 'land') this.film(this.ctx.camera.aspect < 1 ? FILM_BACK_TALL : FILM_BACK, 1 - smooth(3.3, BACK.over - 0.05, this.t), false);
  }
  /** Keys that were meant for walking do nothing now, but whoever presses them is in a hurry. */
  private eager(): void { const k = this.d.player.keys; if (this.t > 0.7 && (Math.hypot(k.moveX, k.moveY) > 0.5 || k.mainHeld || k.climb > 0.5)) this.hasty = true; k.lookX = k.lookY = k.zoom = 0; }
  private quiet(): void { const k = this.d.player.keys; k.lookX = k.lookY = k.zoom = 0; }
  /** He sits: from here on everything counts from this place. */
  private settle(): void {
    const p = this.d.player, a = p.figure; this.phase = 'launch'; this.gone = false; this.rise = this.tall = 0; this.yaw = p.facingYaw; this.t = p.rested > 1.3 ? 0.9 : Math.min(1.1, p.rested); p.use(this.plan); this.build = (a as unknown as { info?: { gender?: 'f' | 'm' } } | null)?.info?.gender ?? 'm'; this.remote.fit?.(this.build); a?.frame?.('body', this.seat); this.bow = this.ctx.player.mode === 'lawn' || this.walk.t > 0 ? 1 : 0.3; this.hang.set(...HANGS).applyMatrix4(this.seat); this.d.crowd?.keepFree?.(this.hang.x, this.hang.z, 2.2);
    // The lens goes to the side where it has more room.
    const c = P.set(0, 0.75, 0).applyMatrix4(this.seat).clone(), { world: w } = this.ctx, crowns = p.rig.crowns, way = (side: number): number => { let k = 1; for (const [, x, y, z] of FILM_GO) { V.set(x * side, y, z).applyMatrix4(this.seat).sub(c); const l = V.length(); V.multiplyScalar(1 / l); const h = w.raycast(c, V, l + 0.3); if (h) k = Math.min(k, (h.distance - 0.3) / l); if (crowns) k = Math.min(k, Math.max(0.5, crowns.free(c, V, l) / l)); } return clamp(k, 0.3, 1); }, r = way(1), l = way(-1); this.side = l > r + 0.12 ? -1 : 1; this.room = Math.max(l, r); this.since = this.round = 0;
    this.ring = Array.from({ length: 16 }, (_, i) => { const a = (i * Math.PI) / 8; V.set(-Math.sin(a), 0.08, Math.cos(a)).transformDirection(this.seat); const h = w.raycast(c, V, 5); return Math.max(0.9, Math.min(h ? h.distance - 0.3 : 5, crowns ? Math.max(1.6, crowns.free(c, V, 5)) : 5)); });
  }
  /** The frame of his body: +Z ahead, +X left, on the ground (or as deep under a bench as a seat is high). */
  private place(): void { const a = this.d.player.figure; if (this.phase === 'launch' && this.t < 1.3) { a?.frame?.('body', this.seat); this.hang.set(...HANGS).applyMatrix4(this.seat); } a?.frame?.('chest', this.chest); }

  // ---- letting it go ---------------------------------------------------------------------------------------------------------
  /** Where the controller is while both hands have it, seen from his chest; and the thumbs on its sticks. */
  private works(left: number, right: number, k = 1): void {
    const { plan: h, remote: R } = this, sit = this.bow < 1 ? 0.05 : 0; this.rest.compose(P.set(0.1 * (1 - k), 0.005 + 0.05 * k - sit, 0.31 + 0.02 * k), Q.setFromEuler(E.set(-0.62 + 0.1 * (1 - k), 0.15 * (1 - k), 0.25 * (1 - k))), ONE); toward(h.left!, holding(this.rest, R.left, this.aim), left); toward(h.right!, holding(this.rest, R.right, this.aim), right);
    if (left > 0.85) h.left!.thumb = V.copy(R.thumbs[0]).applyMatrix4(this.rest).toArray(); else h.left!.thumb = undefined; if (right > 0.85) h.right!.thumb = V.copy(R.thumbs[1]).applyMatrix4(this.rest).toArray(); else h.right!.thumb = undefined; this.gives('left', 1); this.gives('right', 1);
  }
  /** The right hand has the drone: `k` 0 at its edge, as it comes out of the bag … 1 on the open palm; `shut`: how far fingers and thumb are where they hold it. */
  private clasp(k: number, shut: number): void {
    const h = this.craft.carry?.(this.build, k), g = this.plan.right!; this.lies = h ?? this.craft.palm; if (!h || shut <= 0) return; for (let i = 0; i < 3; i++) g.curl![i] += (h.curl[i] - g.curl![i]) * shut; const { tip: a, loose: b } = h; g.thumb = V.set(b[0] + (a[0] - b[0]) * shut, b[1] + (a[1] - b[1]) * shut, b[2] + (a[2] - b[2]) * shut).applyMatrix4(frameOf(g, M)).toArray();
  }
  /** The way an elbow gives: 0 back and out, as long as the hand is at the bag … 1 down, when it is before him. */
  private gives(side: 'left' | 'right', k: number): void { const e = this.elbows[side]; e[0] = (side === 'left' ? 1 : -1) * (0.65 - 0.1 * k); e[1] = -0.15 - 0.85 * k; e[2] = -0.75 + 0.6 * k; this.plan[side]!.elbow = e; }
  /** What the body does at this moment. It takes effect in the next picture. */
  private launching(): void {
    const { t, plan: h } = this; follow(RIGHT_GO, t, h.right!); follow(LEFT_GO, t, h.left!); h.lean = glide(SPINE_GO, t, 1) * this.bow; h.twist = glide(SPINE_GO, t, 2); h.head = undefined; this.works(smooth(3.05, 3.75, t), smooth(4.55, 5.25, t), smooth(GO.goes, GO.goes + 0.8, t)); this.clasp(clamp((t - GO.lifts) / (GO.lies - GO.lifts), 0, 1), smooth(GO.has - 0.08, GO.has + 0.06, t) * (1 - smooth(GO.goes, GO.goes + 0.25, t))); this.gives('right', smooth(GO.lifts, GO.lies, t)); this.gives('left', smooth(2.95, 3.5, t)); if (t > GO.has + 0.24 /* before that it is behind his back */) this.watch(); else h.gaze = null; h.face = [0.35 * smooth(GO.goes, GO.goes + 0.6, t), 0.2 * smooth(GO.goes, GO.goes + 0.4, t), 0];
  }
  private watch(): void { const o = this.craft.object.position, l = this.look; l.x = o.x; l.y = o.y; l.z = o.z; this.plan.gaze = l; }
  /** Puts the drone somewhere. `craft.object` is moved by its matrix alone. */
  private put(m: THREE.Matrix4): void { const o = this.craft.object; if (!o.parent) this.ctx.scene.add(o); o.visible = true; o.matrixAutoUpdate = false; o.matrix.copy(m); o.position.setFromMatrixPosition(m); o.updateMatrixWorld(true); }
  private carried(on: boolean, glow: number): void { const r = this.remote, o = r.object; if (!on) { o.removeFromParent(); return; } if (!o.parent) this.ctx.scene.add(o); o.matrixAutoUpdate = false; held(this.d.player.figure!.hand!('left', M), r.left, o.matrix); o.updateMatrixWorld(true); r.glow(glow); }
  /** The picture on the controller, where anybody can see it. */
  private shows(dt: number, live: boolean): void { this.panel?.update(dt, live ? this.flight : null, this.sight.distance, this.ctx.env.night, this.cell.level); }
  /** The turn of the drone when its nose shows to where a view with this `yaw` looks. */
  private nose(yaw: number, out: THREE.Quaternion): THREE.Quaternion { return out.setFromEuler(E.set(0, Math.PI - yaw, 0)); }
  /** The drone and the controller where the hands have them, or where they fly. */
  private things(dt: number): void {
    const { t, craft: c } = this, a = this.d.player.figure!; c.arms(smooth(GO.open, GO.open + 0.5, t), smooth(GO.open + 0.25, GO.wide, t)); const was = this.power; this.power = smooth(GO.turns, GO.goes - 0.1, t); if (was <= 0 && this.power > 0) this.moment('spin'); c.spin(dt, this.power); const on = (x: number): number => smooth(x, x + 0.15, t); c.lamps(on(GO.open + 0.45), on(GO.open + 0.75), on(GO.open + 0.1));
    if (t > GO.has) {
      if (t >= GO.hangs && this.left) this.climbs(dt); else if (t < GO.goes || !this.left) { held(a.hand!('right', M), this.lies ?? c.palm, this.at); if (t >= GO.goes) { this.left = true; this.from.copy(this.at); this.moment('lift'); this.d.crowd?.noticed?.('frisbee', this.hang); } }
      else { const k = smooth(GO.goes, GO.hangs, t), u = smooth(GO.goes, GO.goes + 0.7, t), turn = smooth(GO.goes + 0.35, GO.hangs, t); this.from.decompose(V, Q2, S); W.copy(V); V.lerp(this.hang, k); /* away from him, not up past his face */ V.y = W.y + (this.hang.y - W.y) * (0.35 * u + 0.65 * k); this.nose(this.yaw - 0.35 * (1 - turn) - Math.PI * turn, Q); Q2.slerp(Q, u); this.at.compose(V, Q2, ONE); }
      this.put(this.at);
    } else c.object.removeFromParent();
    c.look(this.gone ? this.flight.pitch : -0.4 * smooth(GO.hangs - 0.6, GO.hangs, t) + 0.5 * Math.sin(clamp((t - 2.8) / 0.6, 0, 1) * Math.PI) * (t < 3.5 ? 1 : 0), 0, 0); this.remote.aerials?.(smooth(3.05, 3.6, t)); c.battery?.(on(GO.open + 0.05) * this.cell.level); this.carried(t > 2.88, smooth(3.6, 3.9, t)); if (t > 3.5) { if (this.left && !this.gone) this.flight.pos.copy(this.craft.object.position); this.shows(dt, t > GO.goes - 0.5); if (this.gone) this.remote.sticks(0, this.way ? 0.8 * smooth(GO.hangs, GO.hangs + 0.3, t) : 0, 0, this.way ? -0.5 * smooth(GO.hangs, GO.hangs + 0.3, t) : 0); }
  }
  /** It hangs before him for a moment only and goes on, back and up, its lens on him: the picture that comes afterwards begins where one has seen it fly to. Under trees it stays where it is. */
  private climbs(dt: number): void {
    const { flight: f } = this; if (!this.gone) { this.gone = true; f.place(this.hang, wrap(this.yaw + Math.PI), -0.4); const path = this.draws(this.hang, this.yaw, true) ?? this.draws(); this.way = path && { path, t: 0 }; }
    const a = this.way; if (a) { a.t = Math.min(1, ((this.t - GO.hangs) / a.path.seconds) * OUT); a.path.at(a.t, V); f.led(dt, V); this.regards(dt, ME.set(0, 0.8, 0.05).applyMatrix4(this.seat), 9); } this.poses();
  }
  /** Where it is in the air, and how it leans there. */
  private poses(): void { const { flight: f } = this; this.nose(f.yaw, Q); Q2.setFromEuler(E.set(f.lean.x * 0.9, 0, f.lean.y * 0.9)); Q.multiply(Q2); this.at.compose(f.pos, Q, ONE); }
  /** By itself it looks at him all the way. `x`, `y`: how far the visitor's hand has turned the lens away; `over`: how far it has gone up from him to the campus. */
  private regards(dt: number, me: THREE.Vector3, pull: number, x = 0, y = 0, over = 0): void {
    const { flight: f } = this, dx = me.x - f.pos.x, dz = me.z - f.pos.z, l = Math.hypot(dx, dz), to = (l > 1.2 ? Math.atan2(dx, -dz) : this.yaw + Math.PI) + x, down = clamp(Math.atan2(me.y - f.pos.y, Math.max(l, 0.6)), -80 * DEG, 0.2), k = 1 - Math.exp(-dt * pull); f.aimYaw += wrap(to - f.aimYaw) * k; f.aimPitch += (clamp(down + (OVER - down) * over + y, -88 * DEG, 32 * DEG) - f.aimPitch) * k; f.aimZoom = 1;
  }
  /** The lens goes round him while he unpacks, over his shoulder after the drone, and in at its camera. `k`: how much of it is not the rig's own. */
  private film(keys: readonly (readonly number[])[], k: number, out: boolean): void {
    let { t } = this; const { side, room, calm } = this, cam = this.ctx.camera, g = (c: number): number => glide(keys, t, c), fov = cam.fov; if (calm) { const shot = out ? (this.since < 1 ? 0 : t < 4.05 ? 1 : 2) : k > 0.5 ? 3 : 4; t = shot === 1 ? 2.7 : shot === 2 ? 5.2 : 2.3; k = shot % 4 ? 1 : 0; if (shot !== this.shot) { this.shot = shot; this.d.cut?.(); } }
    F.set(0, 0.7, 0); V.set(g(1) * side, g(2), g(3)).sub(F).multiplyScalar(room).add(F); W.set(g(4) * side, g(5), g(6)); let wide = upright(g(7) + (1 - room) * 16, cam.aspect);
    if (k < 1) { // round him and never through him, and he stays in the picture all the way
      M.copy(this.seat).invert(); P.copy(cam.position).applyMatrix4(M); S.set(0, 0, -1).applyQuaternion(cam.quaternion).transformDirection(M).multiplyScalar(Math.max(0.5, Math.hypot(P.x, P.z))).add(P); const a = Math.atan2(-P.x, P.z), r = Math.hypot(P.x, P.z); let d = wrap(Math.atan2(-V.x, V.z) - a); this.round ||= Math.sign(d) || 1; if (Math.abs(d) > 2.2 && Math.sign(d) !== this.round) d += this.round * Math.PI * 2;
      const q = a + d * k, i = ((q / Math.PI) * 8 + 32) % 16, j = Math.floor(i) % 16, b = this.ring, l = r + (Math.hypot(V.x, V.z) - r) * k, m = b.length ? b[j] + (b[(j + 1) % 16] - b[j]) * (i - Math.floor(i)) : 5, n = l + (Math.min(l, m) - l) * smooth(0, 0.2, k) * smooth(1, 0.8, k); V.set(-Math.sin(q) * n, P.y + (V.y - P.y) * k, Math.cos(q) * n); W.lerpVectors(S, W, k); }
    V.applyMatrix4(this.seat); W.applyMatrix4(this.seat); if (out && t > GO.hangs) { // it looks after it, and closer the farther it is, so that one still sees what flies there
      const c = this.craft.object.position, q = smooth(GO.hangs, GO.hangs + 0.8, t); W.lerp(c, 0.9 * q); wide += (Math.min(wide, (2 * Math.atan(1.8 / (V.distanceTo(c) * Math.min(1, cam.aspect)))) / DEG) - wide) * q; }
    if (out && t > GO.link) { // up after it and into its eye: nearer, and closer still with the angle
      const u = smooth(GO.link, GO.seen, t), w = u * u, c = this.craft, { yaw: a, pitch: b } = this.flight; F.copy(c.lens).applyMatrix4(c.object.matrix); S.set(Math.sin(a) * Math.cos(b), Math.sin(b), -Math.cos(a) * Math.cos(b)); /* where its camera looks: down at him */ F.addScaledVector(S, 0.26); V.lerp(F, w); W.lerp(F.addScaledVector(S, -0.26), smooth(0, 0.5, u)); wide += (6 - wide) * w; }
    cam.position.copy(V); cam.lookAt(W); cam.fov = fov + (wide - fov) * k; cam.updateProjectionMatrix(); cam.updateMatrixWorld();
  }

  // ---- in the air ------------------------------------------------------------------------------------------------------------
  /** Behind the closed iris: from now on the picture is the drone's. It goes on the way it was on, until it is up or somebody takes over; for whom moving pictures make ill it is there already. */
  private enter(): void {
    const { flight: f } = this; this.phase = 'fly'; this.t = GO.seen; this.boot = 0; this.left = this.airborne = true; this.asks = 0; this.cell.begins(); this.power = 1; if (!this.gone) this.climbs(0); this.pace = this.hasty ? 2.4 : this.times > 1 ? 1.4 : 1; const a = this.way; if (a && this.calm) { a.path.at(1, V); const x = this.hang.x - V.x, z = this.hang.z - V.z; f.place(V, Math.hypot(x, z) > 1.2 ? Math.atan2(x, -z) : wrap(this.yaw + Math.PI), OVER); this.way = null; } this.fov = upright(62, this.ctx.camera.aspect); this.moment('link'); this.d.cut?.();
  }
  /** The first way out: back and up, as far as there is room; straight up where there is none; nothing where he sits under trees. `seen`: only one that keeps out of the leaves, and nothing stands between it and him. */
  private draws(h = this.hang, yaw = this.yaw, seen = false): Way | null {
    const s = Math.sin(yaw), c = -Math.cos(yaw);
    for (const [out, up, side] of seen ? WAYS.slice(0, LONG) : WAYS) { const m = V.set(h.x + s * out * 0.28 - c * side * 0.25, h.y + up * 0.38, h.z + c * out * 0.28 + s * side * 0.25).clone(), e = new THREE.Vector3(h.x + s * out - c * side, h.y + up, h.z + c * out + s * side); let k = 0; for (const [a, b] of [[h, m], [m, e]] as const) { F.subVectors(b, a); const l = F.length(); F.multiplyScalar(1 / l); if (this.flight.free(a, F, l) < l - 0.05) { k = -1; break; } k += l; } if (k <= 7) continue; const way = new Way([h.clone(), m, e]); if (!seen || this.sighted(way, h, s, c)) return way; }
    return null;
  }
  /** The lens behind his shoulder has it in sight from the first metre to the last. */
  private sighted(way: Way, h: THREE.Vector3, s: number, c: number): boolean {
    const crowns = this.d.player.rig.crowns, { world: w } = this.ctx, x = h.x - s * 3, y = h.y - 0.2, z = h.z - c * 3; for (const u of [1, 0.75, 0.5, 0.3, 0.15]) {
      way.on(u, P); if (crowns?.among(P.x, P.y, P.z)) return false; V.set(P.x - x, P.y - y, P.z - z); const l = V.length(); V.multiplyScalar(1 / l); if (w.raycast(F.set(x, y, z), V, l - 0.4)) return false; for (let a = 0.8; a < l - 0.5; a += 1.2) if (crowns?.among(x + V.x * a, y + V.y * a, z + V.z * a)) return false; }
    return true;
  }
  /** Where the visitor looks on the way home: the sticks do nothing any more, but the lens follows the hand, and turns back to him before it lands. */
  private readonly gaze = { x: 0, y: 0, still: 0 };
  private fly(dt: number, lent: boolean): void {
    const { flight: f, ctx } = this, p = this.d.player, k = p.keys, me = ME.set(0, 0.8, 0.05).applyMatrix4(this.seat), w = this.wish; let mx = k.lookX, my = k.lookY; k.lookX = k.lookY = 0;
    if (k.zoom) { f.closer(k.zoom); k.zoom = 0; } if (lent) { mx = my = 0; w.x = w.y = w.up = 0; w.fast = false; } else { w.x = k.moveX; w.y = clamp(k.moveY + (k.push ? 1 : 0), -1, 1); w.up = k.climb; w.fast = k.sprint; }
    // What it flies on. A photograph, and the moment in which the iris is closed, cost nothing; where the way home takes what is left, it turns round by itself.
    if (this.asks > 0) this.asks -= dt; if (this.phase === 'home') this.cell.returns(dt * this.sight.haste); else if (!lent && !this.gate) { const now = this.cell.flies(dt, Math.hypot(f.vel.x, f.vel.z), f.vel.y, !!this.scan?.on, this.sight.distance, f.pos.y - this.hang.y); if (now === 'empty') { this.cell.forced = true; this.goHome(); } else if (now) this.moment(now); }
    const touched = !!(w.x || w.y || w.up) || Math.hypot(mx, my) > 0.012; this.twist = damp(this.twist, clamp(mx / Math.max(dt, 1e-3) / 2.4, -1, 1), 10, dt);
    if (this.phase === 'fly' && this.way && touched && this.boot > 0.5) { this.way = null; f.aimYaw = f.yaw; f.aimPitch = f.pitch; this.rise = Math.max(0, OVER - f.pitch); }
    if (this.way) { // by itself: it looks at him all the way, and over the campus when it has come up
      const a = this.way, home = this.phase === 'home', turn = this.gaze; this.pace += (1 - this.pace) * (1 - Math.exp(-dt * 2.5)); a.t += (dt / a.path.seconds) * (home ? (this.hasty ? 2 : 1) : OUT * this.pace); a.path.at(Math.min(1, a.t), V); f.led(dt, V); if (home && !this.outside) { turn.still = mx || my ? 0 : turn.still + dt; const back = a.t > 0.78 ? 7 : turn.still > 0.7 ? 1.8 : 0; turn.x = clamp(turn.x + mx, -Math.PI, Math.PI) * Math.exp(-dt * back); turn.y = clamp(turn.y - my, -1.2, 1.2) * Math.exp(-dt * back); } else if (home) { this.mx += mx * 0.8; this.my = clamp(this.my + my * 0.6, -0.5, 0.7); } if (home) this.regards(dt, me, 5, turn.x, turn.y); else this.regards(dt, me, 9, 0, 0, smooth(0.66, 1, a.t));
      if (a.t >= 1) { this.way = null; if (home) this.arrive(); }
    } else if (this.phase === 'home') this.quiet();
    else { // Whoever takes it while it still looks down at him gets its lens up over the campus first, and it flies level as long as that takes; his hand turns it all the while.
      if (this.rise > 0) { const q = this.rise * (1 - Math.exp(-dt / 0.28)); f.aimPitch += q; this.rise = this.rise - q > 0.01 ? this.rise - q : 0; } w.level = this.outside || this.rise > 0.06; const y = f.pos.y, hand = !!w.up;
      if (this.outside) { this.mx += mx * 0.8; this.tall = hand ? 0 : clamp(this.tall - my * 16, -60, 60); w.up = clamp(w.up + this.tall * 0.7, -1, 1); f.aimYaw += wrap(this.az - f.aimYaw); } else f.turn(mx, my); f.step(dt, w, ctx.env.wind, this.calm); if (this.tall) { this.tall = (this.tall - (f.pos.y - y)) * Math.exp(-dt * 0.4); if (Math.abs(this.tall) < 0.1) this.tall = 0; }
    }
    if (k.near && !this.outside) f.aimZoom = Math.max(f.aimZoom, 2.6); else if (this.seen !== +k.near && !k.near) f.aimZoom = 1; this.seen = +k.near;
    // The drone itself, his hands on the sticks, and the lens.
    const c = this.craft; this.poses(); this.put(this.at); c.object.visible = !this.through; c.spin(dt, 1); c.look(f.pitch, 0, 0); c.lamps(1, 1, 1); this.works(1, 1); this.remote.sticks(this.twist, w.up, w.x, w.y); this.carried(true, 1); if (this.outside) { this.shows(dt, true); c.battery?.(this.cell.level); } const h = this.plan; follow(RIGHT_GO, 9, h.right!); follow(LEFT_GO, 9, h.left!); this.works(1, 1); if (this.calls > 0 && this.remote.buttons) { this.calls -= dt; const b = this.remote.buttons[0], q = smooth(0.42, 0.3, this.calls) * smooth(0, 0.12, this.calls); b.position.y = 0.011 - 0.001 * smooth(0.6, 1, q); V.copy(b.position).applyMatrix4(this.rest); const u = h.left!.thumb; if (u) h.left!.thumb = [u[0] + (V.x - u[0]) * q, u[1] + (V.y - u[1]) * q, u[2] + (V.z - u[2]) * q]; } h.lean = 0.46 * this.bow; h.twist = 0;
    const near = f.pos.distanceTo(me) < 26 && this.boot < 5; if (this.outside || near || this.phase === 'home') { this.watch(); h.head = undefined; h.face = [0.4, 0.1, 0]; } else { h.gaze = null; h.head = [0.34, 0, 0]; h.face = [0.1, 0, 0]; }
    this.call -= dt; if (this.call <= 0) { this.call = 3.5; if (f.height < 14) this.d.crowd?.noticed?.('frisbee', { x: f.pos.x, y: f.pos.y - f.height, z: f.pos.z }); }
    if (lent) return; if (this.outside) this.stands(dt, me); else this.sees();
  }
  /** Out of its lens. The camera hangs still in the wind; a curve tips it a little. */
  private sees(): void { const { flight: f } = this, cam = this.ctx.camera, k = this.calm ? 0 : 1; cam.position.copy(f.pos); cam.position.y -= 0.02; cam.quaternion.setFromEuler(E.set(f.pitch - f.lean.x * 0.05 * k, -f.yaw, -f.lean.y * 0.3 * k)); this.lens(this.fov, f.zoom); }
  private lens(fov: number, zoom: number): void { const cam = this.ctx.camera, a = (Math.atan(Math.tan((fov * DEG) / 2) / zoom) * 2) / DEG; if (Math.abs(cam.fov - a) > 0.004) { cam.fov = a; cam.updateProjectionMatrix(); } cam.updateMatrixWorld(); }
  /** Behind him: he sits in the foreground, the drone is where it flies, and the lens keeps both, with a wider angle when it is high above him. The mouse goes round him for as long as it moves. */
  private stands(dt: number, me: THREE.Vector3): void {
    const { flight: f, ctx } = this, cam = ctx.camera, dx = f.pos.x - me.x, dz = f.pos.z - me.z, l = Math.hypot(dx, dz), to = l > 3 ? Math.atan2(dx, -dz) : this.az; this.az += wrap(to - this.az) * (1 - Math.exp(-dt * 2.6)); this.mx *= Math.exp(-dt * 0.5); this.my *= Math.exp(-dt * 0.5); const az = this.az + this.mx, s = Math.sin(az), c = -Math.cos(az), o = cam.aspect < 1 ? 0.26 : 0.5, v = V.set(me.x - s * 2.15 - c * o, me.y - 0.22 + this.my, me.z - c * 2.15 + s * o), d = F.subVectors(v, me), r = d.length(), hit = ctx.world.raycast(me, d.multiplyScalar(1 / r), r + 0.25); if (hit) v.copy(me).addScaledVector(d, Math.max(0.7, hit.distance - 0.25));
    const g = ctx.world.groundHeight(v.x, v.z) + 0.32; if (v.y < g) v.y = g; cam.position.copy(v); const up = Math.atan2(f.pos.y - v.y, Math.max(1, Math.hypot(f.pos.x - v.x, f.pos.z - v.z))), top = up + 0.16, low = Math.atan2(me.y + 0.06 - v.y, 2.2) - 0.2, base = upright(56, cam.aspect) * DEG, wide = clamp(top - low, base, base * 1.32); this.el = damp(this.el, Math.min(low + wide / 2, Math.max(0.35 * up, top - wide / 2)), 4, dt); this.span = damp(this.span, wide, 4, dt); cam.quaternion.setFromEuler(E.set(this.el, -az, 0)); this.lens(this.span / DEG, 1);
  }
  /** V: out of the drone to him, and back. */
  private other(): void { if (this.gate) return; this.through2(() => { this.outside = !this.outside; const { flight: f } = this; if (this.outside) { this.az = this.d.player.facingYaw; if (Math.hypot(f.pos.x - this.hang.x, f.pos.z - this.hang.z) > 3) this.az = Math.atan2(f.pos.x - this.hang.x, -(f.pos.z - this.hang.z)); this.mx = this.my = this.tall = this.rise = 0; this.el = 0.1; this.span = upright(56, this.ctx.camera.aspect) * DEG; if (this.scan?.on) this.scan.end(true); } else { f.aimPitch = f.pitch; } this.moment('link'); this.d.cut?.(); }); }
  /** E: the laser goes round, and the campus turns into what it was made from. */
  private survey(): void { const s = this.scan; if (!s || this.outside) return; if (s.on) s.end(false, this.flight.pos); else { s.start(this.flight.pos); (this.sight.origin as THREE.Vector3).copy(this.flight.pos); } this.moment(s.on ? 'scan' : 'clear'); }
  private goHome(): void { if (this.phase !== 'fly' || this.gate) return; this.scan?.end(false, this.flight.pos); this.hasty = false; this.asks = 0; this.gaze.x = this.gaze.y = this.gaze.still = 0; this.calls = 0.42; this.phase = 'home'; this.way = { path: this.flight.home(this.hang), t: 0 }; this.moment('home'); }
  /** It hangs before him again. */
  private arrive(): void { if (this.outside) { this.gate = null; this.lands(); } else this.through2(() => this.lands()); }
  /** `t`: where the taking back begins; `BACK.down` when it lies on his palm already. */
  private lands(t = 0): void { this.phase = 'land'; this.t = t; this.since = this.round = 0; this.boot = -1; this.hasty = false; this.left = t > 0; this.from.copy(this.at); this.outside = false; this.scan?.end(true); this.d.cut?.(); }

  // ---- taking it back --------------------------------------------------------------------------------------------------------
  private landing(): void {
    const { t, plan: h } = this; follow(RIGHT_BACK, t, h.right!); follow(LEFT_BACK, t, h.left!); h.lean = glide(SPINE_BACK, t, 1) * this.bow; h.twist = glide(SPINE_BACK, t, 2); h.head = undefined; this.works(1 - smooth(3.15, 3.5, t), 1 - smooth(0.12, 0.6, t)); this.clasp(1 - clamp((t - BACK.shut) / (BACK.grips - BACK.shut), 0, 1), smooth(BACK.down - 0.3, BACK.down + 0.1, t) * (1 - smooth(4.06, 4.16, t))); this.gives('right', 1 - smooth(BACK.shut, BACK.grips, t)); this.gives('left', 1 - smooth(3.2, 3.6, t)); if (t < 3.6) this.watch(); else h.gaze = null; h.face = [0.4 * (1 - smooth(3.4, 4.2, t)), 0, 0];
  }
  private catching(dt: number): void {
    const { t, craft: c } = this, a = this.d.player.figure!; c.object.visible = true; const was = this.power; this.power = 1 - smooth(BACK.down + 0.06, BACK.still, t); if (was > 0 && this.power <= 0) this.moment('still'); c.spin(dt, this.power); c.arms(1 - smooth(2.95, BACK.shut, t), 1 - smooth(2.72, 3.12, t)); const off = 1 - smooth(2.7, 3, t); c.lamps(off, off, 1 - smooth(3.1, 3.3, t)); c.look(-0.38 * (1 - smooth(0.6, 1.4, t)), 0, 0);
    if (t < BACK.away) {
      held(a.hand!('right', M), this.lies ?? c.palm, this.at); if (t < BACK.down) { const u = smooth(0.7, 1.8, t), k = 0.8 * smooth(BACK.comes, 1.5, t) + 0.2 * smooth(1.45, BACK.down, t); /* down before him at arm's length first, and only then in over the hand */ this.at.decompose(W, Q2, S); this.from.decompose(V, Q, S); V.x += (W.x - V.x) * u; V.z += (W.z - V.z) * u; V.y += (W.y - V.y) * k; this.nose(this.yaw + Math.PI * (1 - smooth(BACK.comes, 1.5, t)), Q); Q.slerp(Q2, smooth(1.4, BACK.down, t)); this.at.compose(V, Q, ONE); } else if (!this.left) { this.left = true; this.moment('touch'); }
      this.put(this.at);
    } else c.object.removeFromParent();
    this.remote.aerials?.(1 - smooth(3.3, 3.65, t)); c.battery?.((1 - smooth(3.1, 3.3, t)) * this.cell.level); this.carried(t < 4, 1 - smooth(3.2, 3.5, t)); this.shows(dt, t < 3.3);
  }
  private moment(what: 'spin' | 'lift' | 'link' | 'scan' | 'clear' | 'low' | 'count' | 'home' | 'touch' | 'still'): void { this.ctx.events.emit('drone:moment', { what, position: this.craft.object.position }); }
}
