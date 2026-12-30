import type * as THREE from 'three';

export type QualityTier = 'mini' | 'low' | 'medium' | 'high' | 'ultra';

/** Everything a system may scale with hardware. By itself the campus takes `high` for an ordinary laptop with integrated graphics and a new phone, `medium` for an old laptop and an ordinary phone, `ultra` for a new laptop and every graphics card, and the two below for whatever is weaker and has WebGL 2 (docs/ANY_DEVICE.md). */
export interface QualitySettings {
  tier: QualityTier; /** The make for a device without a graphics card of its own, see LIGHT in quality.ts. */ light?: boolean;
  /** The picture has as many pixels as the screen, up to `maxDpr` a point and `pixels` in all, and no fewer than `minDpr`; what the engine draws itself is a share of that, between min and max, along both sides. With the share it holds sixty pictures a second, and only where the picture would lose its crispness it allows itself longer frames, down to `targetFps` at the smallest. */
  minScale: number; maxScale: number; minDpr?: number; maxDpr: number; pixels: number; targetFps: number;
  msaa: 0 | 2 | 4;
  shadows: { cascades: 1 | 2 | 3 | 4; mapSize: number; taps: 1 | 5 | 9; };
  ao: 'off' | 'half' | 'full';
  bloom: boolean;
  clouds: 'flat' | 'volumetric';
  groundTexels: number;
  anisotropy: number;
  grass: { radius: number; density: number };
  /** Metres at which tree LOD0→1 and LOD1→impostor switch. */
  trees: { lod0: number; lod1: number };
  crowd: { near: number; total: number };
  particles: number;
  textureScale: 0.5 | 1;
}

export type Season = 'spring' | 'summer' | 'autumn' | 'winter';
export type WeatherId = 'clear' | 'partly' | 'overcast' | 'rain' | 'storm' | 'fog' | 'snow';

/** Written only by the sky system, read by everybody. Shader-side copies live in render/globals.ts. */
export interface EnvironmentState {
  /** Local solar clock at Emory, 0–24. */
  hour: number; dayOfYear: number; season: Season;
  weather: WeatherId;
  /** Unit vector toward the light that casts shadows now (sun by day, moon by night). */
  lightDir: THREE.Vector3; sunElevation: number;
  /** 0 in daylight, 1 when lamps and windows are lit. */
  night: number;
  cloudCover: number; rain: number; snowfall: number; wetness: number; snowCover: number; fog: number;
  wind: THREE.Vector3; exposure: number;
  /** Degrees Celsius out of doors, where a weather report has told them (src/ui/live.ts); otherwise what is usual in this season holds. */ degrees?: number | null;
}

/** What a report of the real weather knows better than the usual weather of its kind (src/sky/weather.ts): m/s, 0…1, metres, 1/m, degrees Celsius. */
export interface Air { wind?: number; gust?: number; /** Where the wind comes from: degrees from north over east. */ from?: number; rain?: number; snow?: number; cover?: number; cirrus?: number; base?: number; fog?: number; degrees?: number }

export type SurfaceType = 'grass' | 'concrete' | 'brick' | 'asphalt' | 'mulch' | 'dirt' | 'gravel' | 'stone' | 'wood' | 'turf' | 'track' | 'water' | 'metal';

export interface RayHit { distance: number; point: THREE.Vector3; normal: THREE.Vector3; surface: SurfaceType }

/** Static world queries. Heights and positions are world units (metres; X east, Y up, Z south). */
export interface WorldQuery {
  /** Terrain only. */
  groundHeight(x: number, z: number): number;
  groundNormal(x: number, z: number, out: THREE.Vector3): THREE.Vector3;
  /** Highest walkable surface (terrain, stairs, bridge, plaza deck) at or below `fromY`. */
  floorHeight(x: number, z: number, fromY: number): number;
  surfaceAt(x: number, z: number): SurfaceType;
  /** Static collision geometry (buildings, walls, trunks, props), not terrain unless `terrain` is true. */
  raycast(origin: THREE.Vector3, dir: THREE.Vector3, maxDistance: number, terrain?: boolean): RayHit | null;
  /** Push a vertical capsule out of static geometry; returns true if it touched something. Mutates `pos` (feet position). */
  resolveCapsule(pos: THREE.Vector3, radius: number, height: number): boolean;
}

export interface PlayerState {
  position: THREE.Vector3; velocity: THREE.Vector3; heading: number;
  mode: 'walk' | 'run' | 'sprint' | 'air' | 'sit' | 'lawn' | 'ride'; grounded: boolean; avatar: string;
  /** 0 … 1: how far the umbrella over his head is open. */ covered?: number;
  /** He comes down from high above (src/player/descent.ts): here the lens will be in a moment, and for this place the ground is made ready. */ soon?: THREE.Vector3 | null;
}

export interface GameEvents {
  'player:step': { surface: SurfaceType; speed: number; left: boolean; position: THREE.Vector3 };
  'player:jump': { position: THREE.Vector3 };
  'player:land': { surface: SurfaceType; impact: number; position: THREE.Vector3 };
  'player:teleport': { x: number; z: number; heading?: number };
  /** The player pushes against the end of the modelled campus. */
  'player:edge': { x: number; z: number };
  /** A bicycle: rolling is continuous and read from `player`, these are the moments. */
  'ride:on': { x: number; z: number }; 'ride:off': { x: number; z: number }; 'ride:bell': { x: number; z: number }; 'ride:brake': { strength: number }; /** Kerb, landing of a hop, 0…1. */ 'ride:bump': { strength: number; position: THREE.Vector3 };
  /** Pulling oneself up a ledge. */ 'player:climb': { height: number; position: THREE.Vector3 };
  'disc:throw': { position: THREE.Vector3; power: number }; 'disc:catch': { position: THREE.Vector3; by: 'player' | 'npc'; row: number }; 'disc:land': { position: THREE.Vector3 };
  /** A ball is kicked or caught, or comes down on the grass; how hard, 0…1. */ 'ball:hit': { how: 'kick' | 'catch' | 'bounce'; position: { x: number; y: number; z: number }; power: number };
  /** A small sound of a game, made on the spot: `make` puts it together (`at` in the time of `ac`) and says how many seconds it lasts. Without a position it is in his own hands; `near`: metres at which it is as loud as it was made. */ 'play:sound': { make?(ac: BaseAudioContext, out: AudioNode, at: number): number; position?: { x: number; y: number; z: number } | null; gain?: number; near?: number; /** A recording that is there already instead, and how fast it runs. */ sample?: string; rate?: number };
  /** The visitor's drone: blades start, it leaves the hand, its picture comes, the laser goes round, and the picture comes back; its battery is getting low, and the last seconds are counted; it turns home, it is on the palm, the blades stand. */ 'drone:moment': { what: 'spin' | 'lift' | 'link' | 'scan' | 'clear' | 'low' | 'count' | 'home' | 'touch' | 'still'; position: THREE.Vector3 };
  'shuttle:doors': { open: boolean; position: THREE.Vector3 }; 'shuttle:drive': { on: boolean };
  /** Something small and alive took fright or called. */
  'life:call': { kind: 'squirrel' | 'robin' | 'cardinal' | 'jay' | 'dove' | 'crow' | 'pigeon' | 'hawk'; what: 'chatter' | 'song' | 'flutter' | 'rustle'; position: THREE.Vector3 };
  'env:thunder': { distance: number };
  'env:changed': { weather: WeatherId; season: Season };
  'poi:near': { id: string | null };
  'poi:open': { id: string };
  'npc:talk': { id: number; line: string } ;
  'quality:changed': QualitySettings; /** The picture stands still for a moment while another quality is made ready. */ 'quality:busy': { on: boolean }; /** The visitor has chosen this quality himself, so it stays, but the device does not get along with it. */ 'quality:strained': { tier: QualityTier };
  'ui:mode': { mode: 'menu' | 'play' | 'map' | 'panel' | 'photo' };
  'lang:changed': { lang: 'en' | 'zh' };
}

export interface EventBus {
  on<K extends keyof GameEvents>(type: K, fn: (e: GameEvents[K]) => void): () => void;
  emit<K extends keyof GameEvents>(type: K, e: GameEvents[K]): void;
}

export interface AssetLoader {
  /** Resolves relative to public/assets/. Every call is counted by the loading screen. */
  url(path: string): string;
  json<T>(path: string): Promise<T>;
  /** Fetches bytes; `.gz` files are inflated in the browser. */
  bytes(path: string): Promise<ArrayBuffer>;
  texture(path: string, opts?: { srgb?: boolean; repeat?: boolean; flipY?: boolean }): Promise<THREE.Texture>;
  /** The same picture with its data in memory: itself, or loaded once more when the data has been let go (core/slim.ts). */
  whole<T extends THREE.Texture>(t: T): Promise<T>;
}

export interface GameContext {
  renderer: THREE.WebGLRenderer; scene: THREE.Scene; camera: THREE.PerspectiveCamera;
  quality: QualitySettings; env: EnvironmentState; world: WorldQuery; player: PlayerState;
  assets: AssetLoader; events: EventBus;
  /** What a lens that flies by itself sees first, a roof or a wall or the ground, as of the last picture (src/game.ts); null while the visitor is on foot. Fine things are made ready round this point, else round his feet. */ gaze: THREE.Vector3 | null;
  time: { now: number; dt: number; frame: number; /** So many times as fast as it is everything goes on, while somebody is in a hurry; left out: as fast as it is. Whoever sets it takes it away again. */ haste?: number };
}

/** One module of the game. The engine calls init once, then update every frame in registration order. */
export interface GameSystem {
  readonly name: string;
  init(ctx: GameContext): Promise<void>;
  update(dt: number): void;
  setQuality?(q: QualitySettings): void;
  /**
   * Called once behind the start page, before anything is drawn: start the programs of passes that are not in `ctx.scene` (poses, maps, simulation),
   * with `renderer.compile(passScene, passCamera)` while the pass's own render target is set. Do not wait and do not draw; they are all made side by side.
   */
  compile?(): void;
  /**
   * Called a little later, when all programs are ready: draw once whatever the passes of this module draw only later (after some steps, after a jump), as small as possible. Many graphics systems finish a program only when it meets
   * its first vertices and its first target, and the picture would stand still for 50 to 150 ms. What is in `ctx.scene` is looked after by the engine (Engine.rehearse); `node tools/firsts.mjs` lists what is still missing.
   */
  rehearse?(): void;
}
