import * as THREE from 'three';
import type { GameSystem, QualityTier, Season, WeatherId } from './core/types.ts';
import { createCampus, loadCollision, loadModules, type Campus } from './play/boot.ts';
import { Flight } from './play/flight.ts';
import { FreeCamera } from './play/freecam.ts';
import type { Seat } from './play/interact.ts';
import { SHOTS, SPAWN } from './play/places.ts';
import type { AudioBus, AvatarOption, Interactable, SkyControl, Text, UiSound } from './ui/host.ts';
import type { AvatarLike } from './player/player.ts';
import type { PlayerControl, PropSpots } from './play/contracts.ts';
import type { BikeDeps } from './play/bike.ts';
import type { FrisbeeDeps } from './play/frisbee.ts';
import type { PlayDeps, PlaySystem } from './play/play.ts';
import type { ShuttleDeps } from './play/shuttle.ts';
import { getLang } from './ui/i18n.ts';
import type { UISystem } from './ui/ui.ts';

type Mode = 'menu' | 'play' | 'map' | 'panel' | 'photo';
interface Sky extends GameSystem, SkyControl { setWeather(id: WeatherId, seconds?: number): void; setSeason(s: Season): void }
/** A car or a shuttle on the street, as the ear needs it. */
interface Passing { x: number; z: number; v: number; on: boolean; k: { name: string } }
interface Audio extends GameSystem { play(s: UiSound): void; setVolume(b: AudioBus, v: number): void; /** Music steps back while somebody speaks. */ talking(on: boolean): void; cars: (() => readonly Passing[]) | null; bike: { readonly speed: number; readonly pedalling: boolean } | null; crowd: (() => number) | null; piece(): { title: string; author: string; source: string } | null }
/** Automated checks run without pointer lock: a locked headless Chrome reads the real mouse of whoever sits at the machine. */
const TEST = new URLSearchParams(location.search).has('test');
const AUDIO = import.meta.glob('./audio/audio.ts') as Record<string, () => Promise<{ AudioSystem: new () => Audio }>>;
/** Where the loading time goes: `performance.getEntriesByType('mark')`. */
const mark = (stage: string): void => { performance.mark(`campus: ${stage}`); };
interface Library { list(): AvatarOption[] | Promise<AvatarOption[]>; create(id: string): Promise<AvatarLike> }
/** What the game asks of the crowd; the module may be missing. */
interface Crowd extends GameSystem { library: Library; nearest(p: THREE.Vector3, r: number): { id: number; distance: number; x: number; z: number } | null; seatTaken(s: Seat): boolean; around(x: number, z: number, r: number, out: number[]): number; addSeats(l: readonly Seat[]): void; pushOut(p: THREE.Vector3, r?: number): boolean; startTalk(id: number): string }

/** The campus as a running game: owns the camera between the player, the opening flight and photo mode. The interface talks to this through `UIHost`. */
export class Game {
  readonly free: FreeCamera; readonly flight: Flight; private mode: Mode = 'menu'; private started = false; private still = matchMedia('(prefers-reduced-motion: reduce)').matches; private dir = new THREE.Vector3(); private avatar = ''; private library: Library | null = null; private cut = 0;
  private constructor(readonly campus: Campus) {
    const { engine, world, player } = campus; this.free = new FreeCamera(engine.renderer.domElement, engine.camera, world); this.flight = new Flight(engine.camera, world, SHOTS); player.cameraEnabled = false;
    engine.events.on('ui:mode', (e) => this.setMode(e.mode)); engine.events.on('player:teleport', () => this.arrive()); engine.onFrame((dt) => this.frame(dt));
  }

  static async start(host: HTMLElement, tier: QualityTier | 'auto', o: { skip?: ReadonlySet<string>; progress?: (done: number, total: number) => void } = {}): Promise<Game> {
    const campus = await createCampus(host, tier, o.progress), g = new Game(campus); mark('ground'); await loadModules(campus, o.skip); mark('modules'); await loadCollision(campus); mark('collision'); await g.connect(); mark('people'); const s = SPAWN; campus.player.teleport(s.x, s.z, s.heading); return g;
  }
  /** Sound comes last and may be missing: nobody waits for it. */
  audio: Audio | null = null;
  async loadAudio(volume: Record<AudioBus, number>): Promise<void> {
    const load = AUDIO['./audio/audio.ts']; if (!load) return;
    try { const a = new (await load()).AudioSystem(); await a.init(this.engine.ctx); for (const b of Object.keys(volume) as AudioBus[]) a.setVolume(b, volume[b]); this.listen(a); this.engine.add(a); this.audio = a; } catch (e) { console.warn('audio', e); }
  }
  /** What passes and who stands near is heard as it is, not as it might be. */
  private listen(a: Audio): void {
    const cars = (this.campus.systems.props as unknown as { traffic?: { list?: readonly Passing[] } } | undefined)?.traffic, crowd = this.crowd, near: number[] = []; let murmur = 0, at = 0;
    a.cars = this.cars ?? (cars?.list ? () => cars.list! : null); a.bike = this.bike;
    if (crowd) a.crowd = () => { const now = performance.now(), p = this.engine.ctx.player.position; if (now - at > 250) { at = now; murmur += (Math.min(1, crowd.around(p.x, p.z, 18, near) / 22) - murmur) * 0.4; } return murmur; };
  }
  private bike: Audio['bike'] = null; /** Traffic and the shuttle one can ride in. */ private cars: Audio['cars'] = null;
  get engine() { return this.campus.engine; }
  get sky(): Sky | undefined { return this.campus.systems.sky as Sky | undefined; }

  private get crowd(): Crowd | undefined { return this.campus.systems.crowd as unknown as Crowd | undefined; }
  /** People and things meet the player here. */
  private async connect(): Promise<void> {
    const { interact, player } = this.campus, { ctx } = this.engine, crowd = this.crowd; interact.onSit = (q) => player.sit(q); interact.onStand = () => player.stand(); interact.onTalk = (id) => this.talk(id);
    if (crowd) { interact.npcNear = (p, r) => crowd.nearest(p, r); interact.seatTaken = (s) => crowd.seatTaken(s); crowd.addSeats(interact.allSeats); }
    const traffic = (this.campus.systems.props as unknown as { traffic?: { push?(p: THREE.Vector3, r: number): boolean } } | undefined)?.traffic; // nobody walks through people or cars
    player.people = (p, r) => { const a = crowd?.pushOut(p, r) ?? false, b = traffic?.push?.(p, r) ?? false; return a || b; };
    if (crowd) { const near: number[] = []; (this.campus.systems.props as unknown as { setPedestrianQuery?(f: (x: number, z: number, r: number) => boolean): void } | undefined)?.setPedestrianQuery?.((x, z, r) => crowd.around(x, z, r, near) > 0); } // cars brake for people
    if (crowd) { const life = this.campus.systems.life as unknown as { people?: unknown } | undefined; if (life) life.people = (x: number, y: number, z: number, r: number, out: Float32Array) => (crowd as unknown as { around(x: number, y: number, z: number, r: number, out: Float32Array): number }).around(x, y, z, r, out); } // birds and squirrels give way to everybody
    try { this.library = crowd?.library ?? (await (await import('./characters/avatars.ts')).AvatarLibrary.shared(ctx.renderer, ctx.assets, ctx.quality)); } catch (e) { console.error('avatars', e); }
    this.engine.events.on('player:edge', () => this.say?.('', { en: 'This is as far as the campus is modelled. Open the map to go somewhere else.', zh: '校园建模到此为止。可以打开地图，前往其他地方。' }));
  }

  /** Conversations, sights, markers. After `ui.init`: they need the places, the outlines, the footpaths and the guide of the interface. Without them the campus is still there to walk. */
  async play(ui: UISystem): Promise<PlaySystem | undefined> {
    const { interact, player, systems } = this.campus;
    try {
      const activities = await this.activities(), { createPlay } = await import('./play/play.ts'), play = await createPlay({
        ctx: this.engine.ctx, interact, player: player as unknown as Partial<PlayerControl>, crowd: this.crowd as unknown as PlayDeps['crowd'], props: systems.props as unknown as Partial<PropSpots>,
        guide: ui.guide, atlas: ui.atlas, places: ui.content.places, lang: getLang, activities, calm: () => ui.reduced,
        route: (x0, z0, x1, z1) => ui.graph?.route(x0, z0, x1, z1, ui.settings.stepFree) ?? null,
      });
      interact.onTalk = (id) => play.talkTo(id); this.engine.add(play); this.engine.onFrame(() => this.audio?.talking(!!play.talk())); return play;
    } catch (e) { console.error('gameplay', e); this.engine.add(interact); return undefined; }
  }

  /** What one can do on campus besides walking. Each is a system of its own; one that fails is left out. */
  private async activities(): Promise<NonNullable<PlayDeps['activities']>> {
    const { interact, player, systems } = this.campus, crowd = this.crowd, out: NonNullable<PlayDeps['activities']>[number][] = [];
    try { const { BikeSystem } = await import('./play/bike.ts'), bike = new BikeSystem({ player, interact, props: systems.props as unknown as BikeDeps['props'], crowd: crowd as unknown as BikeDeps['crowd'] }); await bike.init(this.engine.ctx); this.engine.add(bike); this.bike = bike; if (this.audio) this.audio.bike = bike; out.push(bike); } catch (e) { console.error('bicycle', e); }
    try { const { FrisbeeSystem } = await import('./play/frisbee.ts'), frisbee = new FrisbeeSystem({ player, interact, props: systems.props as unknown as FrisbeeDeps['props'], crowd: crowd as unknown as FrisbeeDeps['crowd'] }); await frisbee.init(this.engine.ctx); this.engine.add(frisbee); out.push(frisbee); } catch (e) { console.error('frisbee', e); }
    try { const { ShuttleSystem } = await import('./play/shuttle.ts'), shuttle = new ShuttleSystem({ player, interact, props: systems.props as unknown as ShuttleDeps['props'], crowd: crowd as unknown as ShuttleDeps['crowd'] }); await shuttle.init(this.engine.ctx); this.engine.add(shuttle); this.cars = () => shuttle.heard; if (this.audio) this.audio.cars = this.cars; out.push(shuttle); } catch (e) { console.error('shuttle', e); }
    return out;
  }

  private setMode(m: Mode): void {
    const was = this.mode, { input, player } = this.campus; this.mode = m; if (m === 'play') this.started = true; input.setEnabled(m === 'play'); if (m === 'play') { if (TEST) input.locked = true; else input.lock(); } else input.unlock();
    if (m === 'photo' && !this.free.active) { player.cameraEnabled = false; this.free.enter(this.engine.ctx.player.position); } if (was === 'photo' && m !== 'photo' && m !== 'map') this.free.exit();
    if (!this.free.active) player.cameraEnabled = this.started; if (m === 'play' && was === 'menu') this.jumpCut();
  }
  /** After any cut the previous frame and the old shadows are worthless. */
  private jumpCut(): void { this.engine.post.reset(); this.engine.shadows.invalidate(); this.cut = 0.28; }
  private hold = 0; private jumps = 0;
  /** After a jump across the campus the picture stays dark until the ground of the new place lies there: at most four seconds, on a slow line. */
  private arrive(): void {
    this.jumpCut(); const n = ++this.jumps, ground = (this.campus.systems.terrain as unknown as { near?: { settled(): Promise<void> } } | undefined)?.near; if (!this.started || !ground) return;
    this.hold = 4; requestAnimationFrame(() => requestAnimationFrame(() => void ground.settled().then(() => { if (n === this.jumps && this.hold > 0) { this.hold = 0; this.jumpCut(); } })));
  }

  private frame(dt: number): void {
    const { camera, focus, ctx, post } = this.engine; let dark = 0;
    if (!this.started) { this.flight.update(dt, this.still); dark = this.flight.fade; } else if (this.free.active) this.free.update(dt); if (this.hold > 0) this.hold -= dt; else this.cut = Math.max(0, this.cut - dt); post.fade = 1 - Math.max(dark, this.cut / 0.28);
    if (this.started && !this.free.active) focus.copy(ctx.player.position);
    else { const h = camera.position.y - ctx.world.groundHeight(camera.position.x, camera.position.z); camera.getWorldDirection(this.dir); const l = Math.hypot(this.dir.x, this.dir.z) || 1, k = Math.min(140, 6 + h * 1.6) / l; focus.set(camera.position.x + this.dir.x * k, 0, camera.position.z + this.dir.z * k); focus.y = ctx.world.groundHeight(focus.x, focus.z); }
  }

  // ---- for the interface ------------------------------------------------------------------------------------------
  async avatars(): Promise<AvatarOption[]> { return (await this.library?.list()) ?? []; }
  async setAvatar(id: string): Promise<void> { if (!this.library || id === this.avatar) return; this.avatar = id; try { const a = await this.library.create(id); if (this.avatar === id) { this.campus.player.setAvatar(a); this.engine.ctx.player.avatar = id; } } catch (e) { console.error('avatar', e); } }
  interactable(): Interactable | null { return this.campus.interact.interactable(); }
  private talk(id: number): void { this.crowd?.startTalk(id); }
  say: ((who: Text | string, line: Text | string) => void) | null = null;
  autopilot(path: Float32Array | null): void { if (!path) { this.campus.player.autopilot = null; return; } const l: THREE.Vector3[] = []; for (let i = 0; i + 1 < path.length; i += 2) l.push(new THREE.Vector3(path[i], 0, path[i + 1])); this.campus.player.autopilot = l; }

  /** Compile every shader and upload every texture before the curtain rises, so that nothing hitches when the player first turns around. */
  async warm(): Promise<void> {
    const { engine } = this, { renderer, scene, camera } = engine, rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: engine.ctx.quality.msaa }); const s = SPAWN;
    try { renderer.setRenderTarget(rt); renderer.compile(scene, camera); for (const x of engine.systems) x.compile?.(); engine.shadows.compile(camera); } catch (e) { console.warn('warm-up', e); } finally { renderer.setRenderTarget(null); rt.dispose(); }
    // The browser makes all programs side by side. Whoever draws before the last one is ready makes the page stand still.
    const all = (): boolean => (renderer.info.programs as unknown as { isReady(): boolean }[]).every((p) => p.isReady()); for (const end = performance.now() + 60e3; performance.now() < end && !all(); ) await new Promise((r) => setTimeout(r, 30));
    mark('shaders');
    for (let i = 0; i < 4; i++) { const a = (i * Math.PI) / 2, y = engine.ctx.world.groundHeight(s.x, s.z) + 2; camera.position.set(s.x, y, s.z); camera.lookAt(s.x + Math.sin(a), y, s.z - Math.cos(a)); engine.renderOnce(); await new Promise((r) => setTimeout(r)); }
    mark('first pictures'); this.flight.reset(); this.jumpCut();
  }
}
