import * as THREE from 'three';
import type { Air, EnvironmentState, GameSystem, QualityTier, Season, WeatherId, WorldQuery } from './core/types.ts';
import { part } from './core/line.ts';
import { Portions } from './core/pace.ts';
import { createCampus, loadCollision, loadModules, type Campus } from './play/boot.ts';
import { FreeCamera } from './play/freecam.ts';
import type { Seat } from './play/interact.ts';
import { SPAWN } from './play/places.ts';
import { SHOTS } from './player/camera.ts';
import type { Above, AudioBus, AvatarOption, Flight, Interactable, SkyControl, Text, UiSound } from './ui/host.ts';
import type { AvatarLike } from './player/player.ts';
import type { PlayerControl, PropSpots } from './play/contracts.ts';
import type { BikeDeps } from './play/bike.ts';
import type { DroneDeps, DroneSystem } from './play/drone/drone.ts';
import type { FrisbeeDeps } from './play/frisbee.ts';
import type { GameDeps } from './play/games/kit.ts';
import type { Shelf } from './play/games/shelf.ts';
import type { ThingMaker } from './characters/crowd.ts';
import type { Lander } from './play/landing.ts';
import type { PlayDeps, PlaySystem } from './play/play.ts';
import type { Casting } from './play/riders.ts';
import type { ShuttleDeps } from './play/shuttle.ts';
import type { Sim } from './characters/npc.ts';
import type { PrintDeps } from './world/prints.ts';
import type { Visitor } from './world/props/crossings.ts';
import type { PropField } from './world/props/field.ts';
import type { OnFoot, Traffic } from './world/props/traffic.ts';
import { voices } from './audio/voices.ts';
import { getLang } from './ui/i18n.ts';
import type { UISystem } from './ui/ui.ts';

type Mode = 'menu' | 'play' | 'map' | 'panel' | 'photo';
interface Sky extends GameSystem, SkyControl { setWeather(id: WeatherId, seconds?: number, air?: Air): void; setSeason(s: Season): void; setDay(day: number): void; /** Every change of sky and light, finished in small portions; until then this sky stands still. */ settle?(sunny?: boolean): Promise<void> }
/** What hangs in the sky: hour, day of the year, weather, campus seconds per real second. */
export interface Light { hour: number; day: number; weather: WeatherId; timeScale: number; /** The real weather of today (src/ui/live.ts). */ air?: Air }
/** A car or a shuttle on the street, as the ear needs it. */
interface Passing { x: number; z: number; v: number; on: boolean; k: { name: string } }
interface Audio extends GameSystem { play(s: UiSound): void; setVolume(b: AudioBus, v: number): void; /** Music steps back while somebody speaks. */ talking(on: boolean): void; cars: (() => readonly Passing[]) | null; bike: { readonly speed: number; readonly pedalling: boolean } | null; crowd: (() => number) | null; rush: (() => number) | null; drone: (() => import('./audio/rotor.ts').Flier | null) | null; out: (() => boolean) | null; piece(): { title: string; author: string; source: string } | null }
/** Automated checks run without pointer lock: a locked headless Chrome reads the real mouse of whoever sits at the machine. */
/** About how many bytes a texture sends to the graphics card. */
const weight = (t: THREE.Texture): number => { const m = (t.mipmaps as { data?: ArrayBufferView | null }[] | null)?.reduce((s, l) => s + (l.data?.byteLength ?? 0), 0) ?? 0, i = t.image as { data?: ArrayBufferView | null; width?: number; height?: number; depth?: number } | null; return m || i?.data?.byteLength || (i?.width ?? 0) * (i?.height ?? 0) * (i?.depth ?? 1) * 4; };
const TEST = new URLSearchParams(location.search).has('test');
const AUDIO = import.meta.glob('./audio/audio.ts') as Record<string, () => Promise<{ AudioSystem: new () => Audio }>>;
/** Where the loading time goes: `performance.getEntriesByType('mark')`. */
const mark = (stage: string): void => { performance.mark(`campus: ${stage}`); }, TAKEN = 'WebGL: the browser has taken the graphics system from the page';
interface Library { world: WorldQuery | null; list(): AvatarOption[] | Promise<AvatarOption[]>; create(id: string, e?: EnvironmentState): Promise<AvatarLike>; today?(id: string, e: EnvironmentState): unknown }
/** What the game asks of the crowd; the module may be missing. */
interface Crowd extends GameSystem { library: Library; about(id: number): { doing: string } | null; nearest(p: THREE.Vector3, r: number): { id: number; distance: number; x: number; z: number } | null; seatTaken(s: Seat): boolean; stays?(x: number, z: number, r: number): boolean; around(x: number, z: number, r: number, out: number[]): number; addSeats(l: readonly Seat[]): void; pushOut(p: THREE.Vector3, r?: number): boolean; startTalk(id: number): string }

/** The campus as a running game: owns the camera between the player and photo mode. The interface talks to this through `UIHost`. */
export class Game {
  readonly free: FreeCamera; private mode: Mode = 'menu'; /** The lens belongs to the visitor. */ private started = false; private drawn = 0; private dir = new THREE.Vector3(); private avatar = ''; private library: Library | null = null; private cut = 0; /** Where he stands when nothing else is said. */ private home: { x: number; y?: number; z: number; heading: number } = SPAWN;
  private constructor(readonly campus: Campus) {
    const { engine, world, player } = campus; this.free = new FreeCamera(engine.renderer.domElement, engine.camera, world); player.cameraEnabled = false;
    engine.events.on('ui:mode', (e) => this.setMode(e.mode)); engine.events.on('player:teleport', () => this.arrive()); engine.onFrame((dt) => this.frame(dt));
  }

  static async start(host: HTMLElement, tier: QualityTier | 'auto', o: { skip?: ReadonlySet<string>; progress?: (done: number, total: number) => void; /** He was on the campus a moment ago: here. */ at?: { x: number; y?: number; z: number; yaw: number } | null } = {}): Promise<Game> {
    const campus = await createCampus(host, tier, o.progress), g = new Game(campus); mark('ground'); if (o.at) g.home = { x: o.at.x, y: o.at.y, z: o.at.z, heading: (o.at.yaw * 180) / Math.PI };
    // three.js asks for these when the first program is made. By then the graphics card has much to do, and the page would wait for its answer.
    for (const x of ['KHR_parallel_shader_compile', 'WEBGL_clip_cull_distance', 'WEBGL_multi_draw', 'EXT_texture_filter_anisotropic', 'OES_texture_float_linear', 'EXT_clip_control', 'WEBGL_multisampled_render_to_texture']) campus.engine.renderer.extensions.has(x); await loadModules(campus, o.skip); mark('modules'); await loadCollision(campus); mark('collision'); await g.connect(); mark('people'); const s = g.home; campus.player.teleport(s.x, s.z, s.heading); return g;
  }
  /** Sound comes last and may be missing: nobody waits for it. */
  audio: Audio | null = null;
  async loadAudio(volume: Record<AudioBus, number>): Promise<void> {
    const load = AUDIO['./audio/audio.ts']; if (!load) return;
    try { const a = new (await part(load)).AudioSystem(); await a.init(this.engine.ctx); for (const b of Object.keys(volume) as AudioBus[]) a.setVolume(b, volume[b]); this.listen(a); this.engine.add(a); this.audio = a; voices.attach(a); } catch (e) { console.warn('audio', e); }
  }
  /** What passes and who stands near is heard as it is, not as it might be. */
  private listen(a: Audio): void {
    const cars = (this.campus.systems.props as unknown as { traffic?: { list?: readonly Passing[] } } | undefined)?.traffic, crowd = this.crowd, near: number[] = []; let murmur = 0, at = 0;
    a.cars = this.cars ?? (cars?.list ? () => cars.list! : null); a.bike = this.bike; a.rush = () => this.campus.player.falling?.rush ?? 0.42 * (this.drone?.heard?.rush ?? 0); a.drone = () => this.drone?.heard ?? null; a.out = () => !!this.drone?.active;
    if (crowd) a.crowd = () => { const now = performance.now(), p = this.engine.ctx.player.position; if (now - at > 250) { at = now; murmur += (Math.min(1, crowd.around(p.x, p.z, 18, near) / 22) - murmur) * 0.4; } return murmur; };
  }
  private bike: Audio['bike'] = null; /** Traffic and the shuttle one can ride in. */ private cars: Audio['cars'] = null;
  get engine() { return this.campus.engine; }
  get sky(): Sky | undefined { return this.campus.systems.sky as Sky | undefined; }

  private get crowd(): Crowd | undefined { return this.campus.systems.crowd as unknown as Crowd | undefined; }
  /** People and things meet the player here. */
  private async connect(): Promise<void> {
    const { interact, player } = this.campus, { ctx } = this.engine, crowd = this.crowd; interact.onSit = (q) => player.sit(q); interact.onStand = () => player.stand(); interact.onTalk = (id) => this.talk(id);
    if (crowd) { interact.npcNear = (p, r) => crowd.nearest(p, r); interact.sits = (id) => crowd.about(id)?.doing === 'sit'; interact.seatTaken = (s) => crowd.seatTaken(s); crowd.addSeats(interact.allSeats); }
    const traffic = (this.campus.systems.props as unknown as { traffic?: { push?(p: THREE.Vector3, r: number): boolean } } | undefined)?.traffic; // nobody walks through people or cars
    player.people = (p, r) => { const a = crowd?.pushOut(p, r) ?? false, b = traffic?.push?.(p, r) ?? false; return a || b; };
    try { this.streets(); } catch (e) { console.error('streets', e); }
    if (crowd) { const life = this.campus.systems.life as unknown as { people?: unknown } | undefined; if (life) life.people = (x: number, y: number, z: number, r: number, out: Float32Array) => (crowd as unknown as { around(x: number, y: number, z: number, r: number, out: Float32Array): number }).around(x, y, z, r, out); } // birds and squirrels give way to everybody
    const things = this.campus.systems.props as unknown as ThingMaker | undefined; if (things?.thing) (crowd as unknown as { connect?(p: ThingMaker): void } | undefined)?.connect?.(things); // whoever plays, practises or teaches out of doors needs something to do it with
    try { this.library = crowd?.library ?? (await (await part(() => import('./characters/avatars.ts'))).AvatarLibrary.shared(ctx.renderer, ctx.assets, ctx.quality)); } catch (e) { console.error('avatars', e); }
    if (this.library) this.library.world = ctx.world; // the visitor's feet need the ground also where the crowd is missing or still on its way
    this.engine.events.on('env:changed', () => this.clothe()); let next = 0; this.engine.onFrame(() => { const now = performance.now(); if (now > next) { next = now + 1000; this.clothe(); } }); // the last drops fall some time after the sky has cleared
    this.engine.events.on('player:edge', () => this.say?.('', { en: 'This is as far as the campus is modelled. Open the map to go somewhere else.', zh: '校园建模到此为止。可以打开地图，前往其他地方。' }));
  }

  /** Cars brake for people, and people look at the cars before they cross. */
  private streets(): void {
    const { props } = this.campus.systems as unknown as { props?: { setPeople?(f: OnFoot): void; traffic?: Traffic } }, crowd = this.crowd as unknown as { sim?: Sim; settle(): void } | undefined, sim = crowd?.sim, p = this.engine.ctx.player; if (!props?.setPeople || !props.traffic || !sim) return; const me: Visitor = { x: 0, y: 0, z: 0, vx: 0, vz: 0, fx: 0, fz: 1 };
    props.setPeople({ ways: sim.graph, within: (x, z, r, f) => sim.within(x, z, r, f), around: (x, y, z, r, out) => sim.around(x, y, z, r, out), visitor: () => { if (this.rides?.() || p.mode === 'sit' || p.mode === 'lawn') return null; const h = Math.PI - (p.heading * Math.PI) / 180; me.x = p.position.x; me.y = p.position.y; me.z = p.position.z; me.vx = p.velocity.x; me.vz = p.velocity.z; me.fx = Math.sin(h); me.fz = Math.cos(h); return me; } }); const X = (sim.kerb = props.traffic.crossings), g = sim.graph; if (g) { g.stairs({ ways: g.count, metres: g.len.reduce((a, b) => a + b, 0), lanes: [], soft: X.edges, shut: X.shut }); crowd!.settle(); } // on the pavement, not in the gutter
  }
  /** Does the visitor sit in the shuttle? */ private rides: (() => boolean) | null = null;

  /** Conversations, sights, markers. After `ui.init`: they need the places, the outlines, the footpaths and the guide of the interface. Without them the campus is still there to walk. */
  async play(ui: UISystem): Promise<PlaySystem | undefined> {
    const { interact, player, systems } = this.campus;
    try {
      const activities = await this.activities(), { createPlay } = await part(() => import('./play/play.ts')), play = await createPlay({
        ctx: this.engine.ctx, interact, player: player as unknown as Partial<PlayerControl>, crowd: this.crowd as unknown as PlayDeps['crowd'], props: systems.props as unknown as Partial<PropSpots>,
        guide: ui.guide, atlas: ui.atlas, carto: ui.carto, places: ui.content.places, lang: getLang, activities, calm: () => ui.reduced,
        route: (x0, z0, x1, z1) => ui.graph?.route(x0, z0, x1, z1, ui.settings.stepFree) ?? null,
      });
      this.played = play; interact.onTalk = (id) => play.talkTo(id); this.engine.add(play); this.engine.onFrame(() => this.audio?.talking(!!play.talk() || !!voices.telling)); return play;
    } catch (e) { console.error('gameplay', e); this.engine.add(interact); return undefined; }
  }

  /** Conversations, sights, results. */ private played: PlaySystem | null = null; /** The small games. */ games: Shelf | null = null;
  /** Finds the place for whoever is set down from the map. */ lander: Lander | null = null; /** What sees the campus from above. */ drone: DroneSystem | null = null;
  /** What one can do on campus besides walking. Each is a system of its own; one that fails is left out. */
  private async activities(): Promise<NonNullable<PlayDeps['activities']>> {
    const { interact, player, systems } = this.campus, crowd = this.crowd, out: NonNullable<PlayDeps['activities']>[number][] = [];
    try { const { BikeSystem } = await part(() => import('./play/bike.ts')), bike = new BikeSystem({ player, interact, props: systems.props as unknown as BikeDeps['props'], crowd: crowd as unknown as BikeDeps['crowd'] }); await bike.init(this.engine.ctx); this.engine.add(bike); this.bike = bike; if (this.audio) this.audio.bike = bike; out.push(bike); } catch (e) { console.error('bicycle', e); }
    try { const { FrisbeeSystem } = await part(() => import('./play/frisbee.ts')), frisbee = new FrisbeeSystem({ player, interact, props: systems.props as unknown as FrisbeeDeps['props'], crowd: crowd as unknown as FrisbeeDeps['crowd'], go: (x, z, heading) => this.go(x, z, heading), tell: (line) => this.say?.('', line) }); await frisbee.init(this.engine.ctx); this.engine.add(frisbee); out.push(frisbee); } catch (e) { console.error('frisbee', e); }
    try { const { ShuttleSystem } = await part(() => import('./play/shuttle.ts')), shuttle = new ShuttleSystem({ player, interact, props: systems.props as unknown as ShuttleDeps['props'], crowd: crowd as unknown as ShuttleDeps['crowd'] }); await shuttle.init(this.engine.ctx); this.engine.add(shuttle); this.rides = () => shuttle.aboard; this.cars = () => shuttle.heard; if (this.audio) this.audio.cars = this.cars; out.push(shuttle); } catch (e) { console.error('shuttle', e); }
    try { const { DroneSystem } = await part(() => import('./play/drone/drone.ts')), post = this.engine.post, drone = new DroneSystem({ player, interact, crowd: crowd as unknown as DroneDeps['crowd'], ask: () => { if (!this.games?.now) this.played?.start('drone'); /* F lies beside D: in the middle of a game, where no sign speaks of the drone, it does nothing */ }, lent: () => this.free.active, calm: () => player.calm, street: (x, z, r) => (systems.props as unknown as { traffic: Traffic }).traffic.drives(x, z, r), tell: (line) => this.say?.('', line), cut: () => { post.reset(); this.engine.shadows.invalidate(); }, scanner: async () => new (await part(() => import('./render/lidar.ts'))).Lidar(post, this.engine.renderer), roofs: async () => new (await part(() => import('./play/drone/roofs.ts'))).Roofs(await this.engine.assets.bytes('buildings/tops.bin.gz')),
      models: async () => { const { realCraft, realRemote } = await part(() => import('./play/drone/craft.ts')), f = (systems.props as unknown as { field: PropField }).field; return { craft: realCraft(f), remote: realRemote(f) }; } }); await drone.init(this.engine.ctx); this.engine.add(drone); this.drone = drone; out.push(drone); } catch (e) { console.error('drone', e); }
    try {
      const { Shelf } = await part(() => import('./play/games/shelf.ts')), post = this.engine.post, shelf = new Shelf({ player, interact, crowd: crowd as unknown as GameDeps['crowd'], props: systems.props as unknown as GameDeps['props'], systems: systems as unknown as GameDeps['systems'], core: () => this.played, go: (x, z, heading, y, quick) => this.go(x, z, heading, y, quick), tell: (line) => this.say?.('', line), lent: () => this.free.active, calm: () => player.calm, cut: () => { post.reset(); this.engine.shadows.invalidate(); }, over: (o, on) => { if (on) post.over = o; else if (post.over === o) post.over = null; } }); await shelf.init(this.engine.ctx); this.engine.add(shelf); this.games = shelf; out.push(shelf);
    } catch (e) { console.error('games', e); }
    try { const { TreeTalk } = await part(() => import('./play/treetalk.ts')), talk = new TreeTalk({ player, interact, core: () => this.played, lent: () => this.free.active, calm: () => player.calm }); await talk.init(this.engine.ctx); this.engine.add(talk); out.push(talk); } catch (e) { console.error('tree talk', e); }
    try { const { traffic } = (systems.props ?? {}) as unknown as { traffic?: Traffic }, cast = crowd as unknown as Casting | undefined; if (traffic && cast?.sim) { const { RidersSystem } = await part(() => import('./play/riders.ts')), riders = new RidersSystem(traffic, cast); await riders.init(this.engine.ctx); this.engine.add(riders); } } catch (e) { console.error('riders', e); }
    try { const { Lander } = await part(() => import('./play/landing.ts')); this.lander = new Lander(this.engine.ctx.world, () => player.bounds, () => player.rig.crowns, (x, z, r) => (systems.vegetation as unknown as { bushes?(x: number, z: number, r: number): number[] } | undefined)?.bushes?.(x, z, r) ?? [], (x, z, r) => this.crowd?.stays?.(x, z, r) ?? false); } catch (e) { console.error('landing', e); }
    try { const { WayOut } = await part(() => import('./play/wayout.ts')), way = new WayOut({ player, interact }); await way.init(this.engine.ctx); this.engine.add(way); } catch (e) { console.error('way out', e); }
    try { const { Prints } = await part(() => import('./world/prints.ts')), prints = new Prints({ player, crowd: crowd as unknown as PrintDeps['crowd'], bike: this.bike as unknown as PrintDeps['bike'] }); await prints.init(this.engine.ctx); this.engine.add(prints); } catch (e) { console.error('prints', e); }
    return out;
  }

  private setMode(m: Mode): void {
    const was = this.mode, { input, player } = this.campus; this.mode = m; if (m === 'play') this.started = true; input.setEnabled(m === 'play'); if (m === 'play') { if (TEST) input.locked = true; else input.lock(); } else input.unlock();
    if (m === 'photo' && !this.free.active) { player.cameraEnabled = false; this.free.enter(this.drone?.sight.lens ? this.engine.camera.position : this.engine.ctx.player.position); } if (was === 'photo' && m !== 'photo' && m !== 'map') this.free.exit();
    if (!this.free.active) player.cameraEnabled = this.started;
  }
  /** After any cut the previous frame and the old shadows are worthless. */
  private jumpCut(): void { this.engine.post.reset(); this.engine.shadows.invalidate(); this.cut = 0.28; }
  /** Until then it may stay dark. By the clock: the frames of a slow device are shorter on paper than in truth. */ private hold = 0; private jumps = 0; /** Stands in for a place that is still on its way (src/views/bridge.ts). */ bridge: { show(x: number, z: number): void; frame(): void; leave(): boolean; drop(): void } | null = null;
  /** After a jump across the campus the picture stays dark until the ground of the new place lies there: at most four seconds, on a slow line. If it takes more than a moment, a small picture of the place comes first. */
  private arrive(): void {
    this.jumpCut(); this.bridge?.drop(); const n = ++this.jumps, ground = (this.campus.systems.terrain as unknown as { near?: { settled(): Promise<void> } } | undefined)?.near; if (!this.started || !ground) return; const { x, z } = this.engine.ctx.player.position;
    this.hold = performance.now() + 4000; if (!this.covered) this.bridge?.show(x, z); requestAnimationFrame(() => requestAnimationFrame(() => void ground.settled().then(() => { if (n === this.jumps && this.hold > 0) this.open(); })));
  }
  /** Sets him down somewhere else, for a game: the picture goes dark first, and this resolves when it has come back and everything there stands. `quick`: something covers it already. */
  go(x: number, z: number, heading: number, y?: number, quick = false): Promise<void> { this.trip?.done(); return new Promise((done) => { this.trip = { t: quick ? 0 : 0.24, jump: () => this.campus.player.teleport(x, z, heading, y), done }; }); }
  private trip: { t: number; jump: (() => void) | null; done: () => void } | null = null;
  private trips(dt: number): number { const q = this.trip; if (!q) return 1; if (!q.jump) { if (this.hold <= 0 && this.cut < 0.05) { this.trip = null; q.done(); } return 1; } q.t -= Math.min(dt, 0.05); if (q.t <= 0) { const f = q.jump; q.jump = null; f(); return 1; } return q.t / 0.24; }
  /** Nobody sees the campus yet, because a picture of it stands in front: then it need not come out of the darkness. */ covered = false;
  /** The new place can be seen: out of the darkness, or through the picture. */
  private open(): void { this.hold = 0; this.jumpCut(); if (this.bridge?.leave() || this.covered) this.cut = 0; }
  /** To a place that he has chosen on the map, and down to it from high above. While the map still covers everything he is put there, and the lens looks down on the campus just as the map does (`look`); once the place has been drawn it can take over. */
  fly(x: number, z: number, heading: number | undefined, y: number | undefined, look: () => Above, roof?: (x: number, z: number) => number): Flight | null {
    const { player } = this.campus; if (!this.started || this.free.active) return null; this.covered = true; player.teleport(x, z, heading, y); const d = player.descend(look, roof), seen = (): boolean => this.hold <= 0 && this.drawn > 2, down = (): void => { this.covered = false; d.down(); };
    return { lens: d.lens, get ready() { return seen(); }, get over() { return d.over; }, get hasty() { return d.hasty; }, down, hurry: () => d.hurry(), end: () => { if (!d.over) { this.covered = false; player.arrive(); this.jumpCut(); } } };
  }

  private frame(dt: number): void {
    const { focus, ctx, post, shadows } = this.engine;
    const down = this.campus.player.falling; if (down) this.engine.rest(0.5); if (this.free.active) this.free.update(dt); if (this.hold > 0) { if (performance.now() > this.hold) this.open(); } else this.cut = Math.max(0, this.cut - dt); const lid = this.trips(dt); this.bridge?.frame(); post.fade = lid * (1 - this.cut / 0.28); this.drawn = post.fade < 1 ? 0 : this.drawn + 1; if (down) post.fade *= 1 - down.dark; // through a roof
    const foot = this.started && !this.free.active && !this.drone?.sight.lens; if (foot) { focus.copy(ctx.player.position); this.eye.on = false; } else this.gaze(dt); ctx.gaze = foot ? null : focus; shadows.lamps.under = foot ? 2 : 40; shadows.aloft = this.started && !foot;
  }
  /** Where the fine shadows begin for a lens that flies by itself, from its own place. */ private readonly eye = { on: false, way: new THREE.Vector3(), a: new THREE.Vector3(), b: new THREE.Vector3() };
  /**
   * A visitor on foot has the fine shadows round his feet. A lens that flies by itself has them where it sees the nearest thing, at the lower edge of its picture or in the middle: the ground, a roof, a wall high above the street.
   * What is kept is the way from the lens to there, so that they do not lag behind it; when something else is the nearest, they glide over to that.
   */
  private gaze(dt: number): void {
    const { camera, focus } = this.engine, { way, a, b } = this.eye, p = camera.position; camera.updateMatrixWorld();
    const s = this.meets(Math.tan((camera.fov * Math.PI) / 360) * 0.9, a), t = this.meets(0, b), near = s < t ? a : b, next = s < t ? b : a, l = near.distanceTo(next);
    if (l > 1e-3) near.addScaledVector(next.sub(near), Math.min(1, Math.min(11, 4 + Math.min(s, t) * 0.1) / l)); // the maps themselves lie some metres farther ahead (src/render/sunShadows.ts)
    near.sub(p); if (!this.eye.on || near.distanceToSquared(way) > 6400) way.copy(near); else way.lerp(near, 1 - Math.exp(-6 * dt)); this.eye.on = true; focus.copy(p).add(way);
  }
  /** From the lens to what is seen so far under the middle of the picture (the tangent of the angle): metres to a house or to the ground, at most 240, and the place. */
  private meets(low: number, at: THREE.Vector3): number {
    const { camera, ctx: { world } } = this.engine, p = camera.position, e = camera.matrixWorld.elements, d = this.dir.set(-e[8] - e[4] * low, -e[9] - e[5] * low, -e[10] - e[6] * low).normalize(), houses = this.drone?.houses; let far = 240, last = 0, over = Math.max(0, p.y - world.groundHeight(p.x, p.z));
    if (d.y < 0.05) for (let t = 2; ; t = Math.min(far, t * 1.35)) { const h = p.y + d.y * t - world.groundHeight(p.x + d.x * t, p.z + d.z * t); if (h < 0) { far = last + ((t - last) * over) / (over - h); break; } if (t >= far) break; last = t; over = h; }
    if (houses) far = houses.meets(p, d, far); else far = world.raycast(p, d, far)?.distance ?? far; at.copy(p).addScaledVector(d, far); return far;
  }

  // ---- for the interface ------------------------------------------------------------------------------------------
  async avatars(): Promise<AvatarOption[]> { return (await this.library?.list()) ?? []; }
  async setAvatar(id: string): Promise<void> { if (!this.library || id === this.avatar) return; this.avatar = id; try { const a = await this.library.create(id, this.engine.ctx.env); if (this.avatar === id) { this.campus.player.setAvatar(a); this.engine.ctx.player.avatar = id; this.clothe(); } } catch (e) { console.error('avatar', e); } }
  /** The visitor's figure wears what suits the weather: a warm coat in winter and in snow, a rain jacket in the rain. */
  private clothe(): void { const l = this.library, a = this.campus.player.figure as (AvatarLike & { info?: { id: string }; redress?(info: unknown): Promise<void> }) | null; if (l?.today && a?.redress && a.info?.id === this.avatar /* not a figure that somebody else has given him */) void a.redress(l.today(this.avatar, this.engine.ctx.env)); }
  interactable(): Interactable | null { return this.campus.interact.interactable(); }
  get taken(): boolean { return this.campus.interact.taken; }
  private talk(id: number): void { this.crowd?.startTalk(id); }
  say: ((who: Text | string, line: Text | string) => void) | null = null;
  autopilot(path: Float32Array | null): void { if (!path) { this.campus.player.autopilot = null; return; } const l: THREE.Vector3[] = []; for (let i = 0; i + 1 < path.length; i += 2) l.push(new THREE.Vector3(path[i], 0, path[i + 1])); this.campus.player.autopilot = l; }

  /** Compile every shader and upload every texture before the curtain rises, so that nothing hitches when the player first turns around. Also after a change of quality; then the visitor stays where he is.
   * `stop`: there is something better to show than a campus that moves once in a second. Then the first pictures are timed, and on such a device `engine.hopeless` says so before anything stands still for long.
   * `other`: he wants another quality than the one that is being made ready here. Then this ends early (false), and has to be asked for again once the campus has that quality. */
  async warm(stop = false, other: () => boolean = () => false): Promise<boolean> {
    const { engine } = this, first = !engine.prepare, note = (stage: string): void => { if (first) mark(stage); else performance.mark(`change: ${stage}`); }; engine.prepare = () => this.warm(); note('asked for'); const { renderer, scene, camera } = engine, rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: engine.ctx.quality.msaa }), s = this.home, given = (): boolean => { if (!other()) return false; rt.dispose(); if (first) engine.prepare = null; /* so the next one is the first again */ return true; };
    const card = new Portions(renderer.getContext() as WebGL2RenderingContext), next = async (bytes?: number): Promise<void> => { await card.next(bytes); if (engine.taken()) throw new Error(TAKEN); }, things: THREE.Object3D[] = [], seen = new Set<unknown>(); scene.traverse((o) => { const m = (o as THREE.Mesh).material as THREE.Material | undefined; if (m && !(seen.has(m) && !Array.isArray(m))) { seen.add(m); things.push(o); } });
    const ready = (f: () => void): void => { const old = renderer.getRenderTarget(); try { renderer.setRenderTarget(rt); f(); } catch (e) { if (!engine.taken()) console.warn('warm-up', e); } finally { renderer.setRenderTarget(old); } };
    // `compile` takes the lights from the whole campus and the materials from what it is given.
    for (let i = 0; i < things.length; i += 4) { const some = { traverse: (f: (o: THREE.Object3D) => void) => { for (const o of things.slice(i, i + 4)) f(o); }, traverseVisible() {} } as unknown as THREE.Scene; ready(() => renderer.compile(some, camera, scene)); await next(); }
    for (const x of engine.systems) if (x.compile) { ready(() => x.compile!()); await next(); } ready(() => engine.shadows.compile(camera)); await next(); note('programs asked for'); if (given()) return false;
    // Pictures go to the graphics card one by one; the first frame would send them all at once.
    const kept = (renderer as unknown as { properties: { get(o: unknown): { uniforms?: Record<string, { value: unknown }> } } }).properties, sent = new Set<unknown>();
    for (const o of things) for (const m of [(o as THREE.Mesh).material].flat()) for (const u of Object.values(kept.get(m).uniforms ?? {})) for (const v of Array.isArray(u?.value) ? u.value : [u?.value]) { const t = v as THREE.Texture | null; if (!t?.isTexture || sent.has(t) || !t.version || (t as { isRenderTargetTexture?: boolean }).isRenderTargetTexture) continue; sent.add(t); if ((kept.get(t) as { __version?: number }).__version === t.version) continue; /* there already */ const size = weight(t); ready(() => renderer.initTexture(t)); await next(size); } note('pictures sent'); if (given()) return false;
    rt.dispose();
    // The browser makes the programs side by side. Whoever draws before the last one is ready makes the page stand still.
    const all = (): boolean => (renderer.info.programs as unknown as { isReady(): boolean }[]).every((p) => p.isReady()); for (const end = performance.now() + 60e3; performance.now() < end && !all() && !engine.taken() && !other(); ) await new Promise((r) => setTimeout(r, 20)); if (given()) return false; await card.done(); if (engine.taken()) throw new Error(TAKEN);
    // One of every kind: the same program with vertices of the same form, whether it is to be seen now or not.
    const kinds = new Set<string>(), one: THREE.Object3D[] = [], form = (o: THREE.Mesh): string => `${[o.material].flat().map((m) => m.id)} ${!!o.geometry.index} ${Object.entries(o.geometry.attributes).map(([n, a]) => `${n}${a.itemSize}${a.array?.constructor.name ?? (a as unknown as { type: number }).type}${a.normalized}`)}`;
    scene.traverse((o) => { const m = o as THREE.Mesh; if (!m.material || !m.geometry || !o.layers.test(camera.layers) || (m.material as THREE.MeshBasicMaterial).isMeshBasicMaterial /* only casts a shadow */) return; const k = form(m); if (kinds.has(k)) return; kinds.add(k); one.push(o); }); note('shaders');
    try { for (let i = 0; i < one.length; i += 6) { engine.rehearse(one.slice(i, i + 6)); await next(); } for (const x of [...engine.systems, engine.shadows as { rehearse?(): void }]) if (x.rehearse) { x.rehearse(); await next(); } } catch (e) { if (engine.taken()) throw e; console.warn('rehearsal', e); } note('rehearsal'); if (given()) return false;
    if (!first) { for (let i = 0; i < 2; i++) { engine.renderOnce(); await new Promise((r) => setTimeout(r)); } note('drawn'); return true; }
    if (stop) await card.done(); let quick = Infinity, spent = 0; const lame = (): boolean => stop && engine.crawls(quick), draw = async (): Promise<void> => { const t = performance.now(); engine.renderOnce(); await card.done(4000); if (engine.taken()) throw new Error(TAKEN); const d = performance.now() - t; quick = Math.min(quick, d); spent += d; };
    for (let i = 0; i < 4 && !(i > 1 && spent > 6000 && lame()); i++) { const a = (i * Math.PI) / 2, y = engine.ctx.world.groundHeight(s.x, s.z) + 2; camera.position.set(s.x, y, s.z); camera.lookAt(s.x + Math.sin(a), y, s.z - Math.cos(a)); await draw(); }
    for (let i = 0; i < 2 && spent < 6000 && lame(); i++) await draw(); /* into these comes nothing new */ if ((engine.hopeless = lame())) await card.done(30e3); /* what has been begun has to end first, or the next page would find the graphics card busy and stay empty for as long */ mark('first pictures'); return !given();
  }

  // ---- the first moment ---------------------------------------------------------------------------------------------
  /**
   * The visitor stands on the campus and his lens is alive, although he has not pressed anything yet. `eye`: where he has been looking at the picture of this place (src/views); his body then stands where his lens
   * meets that point, or as near as walls and benches allow. Without it: at the start. On a bridge the ground lies far below, and only the height of his eyes tells the floor he is on; where his body would then be
   * beyond the railing it stands where he has been looking from.
   */
  stand(eye: { x: number; y: number; z: number } | null = null, yaw = (this.home.heading * Math.PI) / 180, pitch = -0.06): void {
    const { player } = this.campus, w = SHOTS.walk, s = Math.sin(yaw), c = Math.cos(yaw), far = w.dist * Math.cos(pitch), side = w.side * Math.min(1, Math.max(0, (this.engine.camera.aspect - 0.35) / 1.05)); this.started = true; player.cameraEnabled = !this.free.active;
    if (eye) {
      const { player: { position: p }, world } = this.engine.ctx, turn = (yaw * 180) / Math.PI, feet = eye.y - 1.72, deck = feet - world.groundHeight(eye.x, eye.z) > 2.5 ? feet : undefined; player.teleport(eye.x + s * far - c * side, eye.z - c * far - s * side, turn, deck);
      if (deck !== undefined && Math.abs(p.y - deck) > 0.8) player.teleport(eye.x, eye.z, turn, deck);
    } else player.teleport(this.home.x, this.home.z, this.home.heading, this.home.y); player.pitch = pitch;
  }
  /** The usual beginning after all, for somebody who was on his way back to another place. */
  begin(): void { this.home = SPAWN; }
  /** Hour, day and weather at once, without the slow change; returns what it was. `sunny`: no cloud before the sun, as in the picture of the start. */
  async light(l: Light, sunny = false): Promise<Light> { const { env } = this.engine.ctx, { sky } = this, was = { hour: env.hour, day: env.dayOfYear, weather: env.weather, timeScale: sky?.timeScale ?? 1 }; if (sky) { sky.setDay(l.day); sky.setTime(l.hour); sky.setWeather(l.weather, 0, l.air); sky.timeScale = l.timeScale; await sky.settle?.(sunny); } return was; }
  /** A small picture of what he sees now, for a page that is going away. Never while he plays: copying it makes the page wait for the graphics card. */
  glimpse(): string | null {
    const { engine } = this, c = engine.renderer.domElement, k = Math.min(1, Math.sqrt(25e4 / (c.width * c.height))), s = document.createElement('canvas'), x = s.getContext('2d', { willReadFrequently: true }), { paused } = engine; if (!engine['running'] || !x) return null; // not while another quality is made ready
    try { engine.paused = false; engine.stop(); engine.renderOnce(); s.width = Math.round(c.width * k); s.height = Math.round(c.height * k); x.drawImage(c, 0, 0, s.width, s.height); const d = x.getImageData(0, 0, s.width, s.height).data; for (let i = 0; i < d.length; i += 388) if (d[i] > 6 || d[i + 1] > 6 || d[i + 2] > 6) return s.toDataURL('image/jpeg', 0.7); return null; /* black: a phone does not draw in the background, or he was just jumping */ } catch { return null; } finally { engine.paused = paused; engine.start(); }
  }
  /** Is there anything to be seen in the next picture? Three rows of it are read back without making the page wait, once, while something else still stands in front: a graphics system on its way out reports success and shows black. */
  shows(): Promise<boolean> {
    const { renderer } = this.engine, g = renderer.getContext() as WebGL2RenderingContext, P = g.PIXEL_PACK_BUFFER;
    return new Promise((ok, no) => this.engine['after'].push(() => void (async () => {
      renderer.setRenderTarget(null); const w = g.drawingBufferWidth, px = new Uint8Array(w * 12), b = g.createBuffer(); g.bindBuffer(P, b); g.bufferData(P, px.length, g.STREAM_READ); [0.3, 0.5, 0.7].forEach((y, i) => g.readPixels(0, Math.floor(g.drawingBufferHeight * y), w, 1, g.RGBA, g.UNSIGNED_BYTE, i * w * 4)); g.bindBuffer(P, null);
      await new Portions(g).done(); g.bindBuffer(P, b); g.getBufferSubData(P, 0, px); g.bindBuffer(P, null); g.deleteBuffer(b); let lo = 255, hi = 0; for (let i = 1; i < px.length; i += 4) { lo = Math.min(lo, px[i]); hi = Math.max(hi, px[i]); } ok(hi - lo > 3);
    })().catch(no)));
  }
  /** Resolves when so many pictures have been drawn of a place that has arrived; after `ms` two of them are enough, for a device that takes half a second for each. */
  async seen(pictures: number, ms = Infinity): Promise<void> { const end = performance.now() + ms; for (this.drawn = 0; this.drawn < pictures && (this.drawn < 2 || performance.now() < end); ) { if (this.engine.taken()) throw new Error(TAKEN); await new Promise((f) => setTimeout(f, 16)); } }
  /** Called once, when the living campus is drawn but nobody sees it yet: half a second to find out what this computer can do, and longer only if another quality suits it better. `stop`: see there. */
  measure(stop = false): Promise<void> { return this.engine.settle((n) => this.seen(n, 1000), stop); }
}
