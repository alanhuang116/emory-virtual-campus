import * as THREE from 'three';
import type { AssetLoader, QualitySettings, WorldQuery } from '../core/types.ts';
import type { AvatarMoves, Move, MoveOptions, Spot3 } from '../play/contracts.ts';
import { AnimSet, Container, decodeMesh, Transcoder, type FileSet, type MeshData, type Mips, type PeopleManifest, type PersonHead, type PersonInfo, type Outfit, type Tint } from './data.ts';
import { DrawList, makeMaterials, melt, MeshPool, PeopleMesh, PeopleTextures, poseTexture, setTint, type MeshSlot, type PeopleMaterials } from './people.ts';
import { PlayerAnimator, type Held, type MoveState, type Place } from './playerAnimator.ts';
import type { Bike, Riding } from './rider.ts';

export const SLOT: Record<keyof Outfit, number> = { top: 1, bottom: 2, shoes: 3, hair: 4, accent: 5, bag: 6 };
export const BAG_COLOURS = ['#1f2a44', '#26282c', '#5b2d36', '#4c5340', '#6f7680', '#2f5560', '#8a6a35', '#39508a', '#a39a86'];

/** Cloth is never as pure as a screen colour: in linear light the weakest channel of a dyed fabric still returns a good part of the strongest, dark dyes most of all. */
function fabric(c: THREE.Color): THREE.Color {
  const hi = Math.max(c.r, c.g, c.b), lo = Math.min(c.r, c.g, c.b), q = THREE.MathUtils.lerp(0.46, 0.2, THREE.MathUtils.smoothstep(hi, 0.02, 0.4)), l = 0.2126 * c.r + 0.7152 * c.g + 0.0722 * c.b; if (lo >= q * hi || hi <= 0) return c;
  const k = Math.min(1, (q * hi - lo) / Math.max(1e-6, l - lo + (hi - l) * q)); return c.setRGB(c.r + (l - c.r) * k, c.g + (l - c.g) * k, c.b + (l - c.b) * k, THREE.LinearSRGBColorSpace);
}

/** Write one person's clothing colours into a pose row; with random numbers `r` no two garments have quite the same shade. Dark garments are stored brighter than life, so they always need their tint. */
export function dress(row: Float32Array, offset: number, info: Pick<PersonInfo, 'tints'>, outfit: Outfit, r?: () => number): void {
  const c = new THREE.Color(), q = { h: 0, s: 0, l: 0 };
  for (const [name, slot] of Object.entries(SLOT) as [keyof Outfit, number][]) {
    const t = info.tints[name], want = outfit[name]; if (!t) { setTint(row, offset, slot, null, 0); continue; }
    if (want) { c.setStyle(want, THREE.SRGBColorSpace); if (r) { const k = name === 'hair' ? 0.35 : 1; c.getHSL(q, THREE.SRGBColorSpace); c.setHSL(q.h + (r() - 0.5) * 0.05 * k, THREE.MathUtils.clamp(q.s * (1 + (r() - 0.5) * 0.4 * k), 0, 1), THREE.MathUtils.clamp(q.l * (1 + (r() - 0.5) * 0.34 * k), 0.03, 0.93), THREE.SRGBColorSpace); } setTint(row, offset, slot, fabric(c), 1 / (t.stored ?? t.lum)); }
    else if (t.stored || name === 'hair') setTint(row, offset, slot, c.setRGB(...t.mean, THREE.LinearSRGBColorSpace), 1 / (t.stored ?? t.lum)); else setTint(row, offset, slot, null, 0);
  }
}

export interface Maps { color: Mips; normal: Mips; data: Mips; hair: Mips | null; tints: Record<string, Tint> }
export interface PersonFiles extends Maps { info: PersonInfo; mesh: MeshData }

export async function fetchMaps(assets: AssetLoader, tc: Transcoder, id: string, set: FileSet = ''): Promise<Maps & { file: Container<PersonHead> }> {
  const f = `characters/p/${id}${set}.bin.gz`, c = new Container<PersonHead>(await assets.bytes(f), f), t = c.head.tex, map = (k: string, kind: 'rgb' | 'rgba' | 'xy') => tc.decode(c.chunk(t[k]), kind);
  const [color, normal, data, hair] = await Promise.all([map('color', 'rgb'), map('normal', 'xy'), map('data', 'xy'), t.hair === undefined ? null : map('hair', 'rgba')]).catch((e) => { throw new Error(`${f}: ${(e as Error).message ?? e}`); });
  return { file: c, color, normal, data, hair, tints: c.head.tints };
}
export async function fetchPerson(assets: AssetLoader, tc: Transcoder, info: PersonInfo, set: FileSet): Promise<PersonFiles> {
  const maps = fetchMaps(assets, tc, info.id, set), f = `characters/p/${info.id}.mesh.bin.gz`; if (set !== '.near') { const m = await maps; return { ...m, info, mesh: await decodeMesh(m.file) }; }
  const [m, mesh] = await Promise.all([maps, assets.bytes(f).then((b) => decodeMesh(new Container<PersonHead>(b, f)))]); return { ...m, info, mesh };
}

/** The people a visitor can play as, plus everything needed to load them. */
export class AvatarLibrary {
  people: PersonInfo[] = []; /** Most vertices and indices a near version needs. */ near: [number, number] = [0, 0]; anim!: AnimSet; /** The ground under the feet, as soon as there is a world. */ world: WorldQuery | null = null; readonly transcoder: Transcoder; private cache = new Map<string, Promise<PlayerAvatar>>();
  private constructor(private renderer: THREE.WebGLRenderer, private assets: AssetLoader, private quality: QualitySettings) { this.transcoder = new Transcoder(renderer, assets); }
  private static one = new WeakMap<THREE.WebGLRenderer, Promise<AvatarLibrary>>();
  /** The library of this page; the crowd and the avatar picker use the same one, so movements and decoders are loaded once. */
  static shared(renderer: THREE.WebGLRenderer, assets: AssetLoader, quality: QualitySettings): Promise<AvatarLibrary> {
    let p = AvatarLibrary.one.get(renderer); if (p) return p; const l = new AvatarLibrary(renderer, assets, quality);
    p = Promise.all([assets.json<PeopleManifest>('characters/people.json'), AnimSet.load(assets)]).then(([m, a]) => { l.people = m.people; l.near = m.near; l.anim = a; return l; }); AvatarLibrary.one.set(renderer, p); p.catch(() => AvatarLibrary.one.delete(renderer)); return p;
  }
  /** Everyone the player may pick: id, name in both languages, portrait image URL. */
  list(): { id: string; label: { en: string; zh: string }; portrait: string; gender: 'm' | 'f' }[] {
    return this.people.filter((p) => p.player).map((p) => ({ id: p.id, label: p.label, portrait: this.assets.url(`characters/portraits/${p.id}.webp`), gender: p.gender }));
  }
  info(id: string): PersonInfo { return this.people.find((p) => p.id === id) ?? this.people[0]; }
  /** A ready avatar for the player: this person in their first outfit, with a backpack if they carry one. */
  create(id: string): Promise<PlayerAvatar> { let h = 0; for (const c of id) h = h * 31 + c.charCodeAt(0); return this.load(id, 0, BAG_COLOURS[h % BAG_COLOURS.length]); }
  /** Loads once per person and outfit; the result can be handed to the player controller as it is. `bag`: colour of the backpack, or null for none. */
  load(id: string, outfit = 0, bag: string | null = BAG_COLOURS[0]): Promise<PlayerAvatar> {
    const key = `${id}:${outfit}:${bag}`; let p = this.cache.get(key);
    if (!p) { const info = this.info(id), pack = bag && info.bags.includes('backpack') ? fetchMaps(this.assets, this.transcoder, 'backpack') : null;
      p = Promise.all([fetchPerson(this.assets, this.transcoder, info, '.near'), pack]).then(([f, b]) => new PlayerAvatar(this.renderer, this, f, this.quality, { ...info.outfits[outfit], bag: bag ?? undefined }, b)); this.cache.set(key, p); p.catch(() => this.cache.delete(key)); }
    return p;
  }
  private things: Promise<PersonFiles> | null = null;
  /** Phone, umbrella and shoulder bag; loaded once, when somebody first needs them. */
  kit(): Promise<PersonFiles> { return (this.things ??= fetchPerson(this.assets, this.transcoder, { id: 'kit' } as PersonInfo, '')); }
}

/** One person under the player's control. `object3D` stands on its origin and faces +Z; it has to be in its place before `update`. Where it jumps (onto a seat, off a bicycle) the change is hidden. */
export class PlayerAvatar implements AvatarMoves {
  readonly object3D = new THREE.Group(); private body = new THREE.Group(); readonly animator: PlayerAnimator; readonly info: PersonInfo;
  private pool: MeshPool; private tex: PeopleTextures; private mats: PeopleMaterials; private pose = poseTexture(1); private row = this.pose.image.data as Float32Array;
  private color: DrawList; private shadow: DrawList; private cards: DrawList; private pack: DrawList; private slot: MeshSlot; private meshes: PeopleMesh[] = []; private packTex: PeopleTextures | null = null; private packMats: PeopleMaterials | null = null;
  private tool: DrawList; private toolMesh: PeopleMesh | null = null; private toolSlot: MeshSlot | null = null; private toolBin: { dispose(): void }[] = []; private shown: Held = null; private textures: (m: Maps) => PeopleTextures; private msaa: boolean;
  private p0 = new THREE.Vector3(1e9, 0, 0); private q0 = new THREE.Quaternion(); private p1 = new THREE.Vector3(); private q1 = new THREE.Quaternion(); private s1 = new THREE.Vector3(1, 1, 1); private inv = new THREE.Matrix4(); private v = new THREE.Vector3(); private place: Place;
  constructor(private renderer: THREE.WebGLRenderer, private library: AvatarLibrary, f: PersonFiles, q: QualitySettings, outfit: Outfit, private bag: Maps | null = null) {
    const tc = library.transcoder, anim = library.anim; this.msaa = q.msaa > 0; this.info = f.info; this.object3D.name = `avatar-${f.info.id}`;
    const list = (triangles: number): DrawList => new DrawList(renderer, triangles); this.color = list(12000); this.shadow = list(6000); this.cards = list(6000); this.pack = list(4000); this.tool = list(2000);
    this.pool = new MeshPool(renderer, f.mesh.vertices, f.mesh.index.length); this.slot = this.pool.add(f.mesh)!;
    const textures = this.textures = (m: Maps): PeopleTextures => { const t = new PeopleTextures(renderer, tc, { color: m.color.width, normal: m.normal.width, data: m.data.width, hair: m.hair?.width ?? 4, layers: 1, hairLayers: 1, anisotropy: Math.min(8, q.anisotropy) }); t.color.set(0, m.color); t.normal.set(0, m.normal); t.data.set(0, m.data); if (m.hair) t.hair.set(0, m.hair); return t; };
    this.tex = textures(f); this.mats = makeMaterials(tc, this.tex, this.pool, this.pose, this.msaa); this.wear(outfit);
    this.shadow.push(this.slot.lods[1].opaque, 0, 0); if (bag) this.shadow.push(this.slot.parts.backpack[1].opaque, 0, 0); this.shadow.commit(); this.debugLod(0);
    const body = new PeopleMesh(this.pool, this.mats.opaque, this.mats.opaqueDepth, this.color); body.name = 'body'; body.castShadow = body.receiveShadow = true; body.onBeforeRender = (_r, _s, c) => { this.near(c); body.use(this.color); }; body.onBeforeShadow = () => body.use(this.shadow); this.meshes.push(body);
    if (this.cards.count) { const hair = new PeopleMesh(this.pool, this.mats.cards, this.mats.cardsDepth, this.cards); hair.castShadow = hair.receiveShadow = true; this.meshes.push(hair); }
    if (bag) { this.packTex = textures(bag); this.packMats = makeMaterials(tc, this.packTex, this.pool, this.pose, false); const m = new PeopleMesh(this.pool, this.packMats.opaque, this.packMats.opaqueDepth, this.pack); m.name = 'backpack'; m.receiveShadow = true; this.meshes.push(m); }   // its shadow is in the list of the body
    this.body.add(...this.meshes); this.object3D.add(this.body); this.animator = new PlayerAnimator(anim, f.info.gender);
    this.place = { stand: { x: 0, y: 0, z: 0, yaw: 0, scale: 1 }, ground: null, up: [0, 1, 0], movedQ: new Float32Array([0, 0, 0, 1]), movedT: [0, 0, 0], aim: (w, o) => { const a = this.v.set(w.x, w.y, w.z).applyMatrix4(this.inv); o[0] = a.x; o[1] = a.y; o[2] = a.z; } }; this.update(0, { speed: 0, grounded: true, verticalSpeed: 0, mode: 'walk', turnRate: 0 });
  }
  update(dt: number, s: MoveState): void {
    const a = this.animator, o = this.object3D, w = this.place, { p0, q0, p1, q1, s1 } = this; o.updateWorldMatrix(true, false); o.matrixWorld.decompose(p1, q1, s1); this.inv.copy(o.matrixWorld).invert(); const k = s1.y, world = this.library.world; if (p0.x === 1e9) { p0.copy(p1); q0.copy(q1); }
    const c = w.movedQ as Float32Array, t = this.v.copy(p0).sub(p1).divideScalar(k); q0.premultiply(q1.conjugate()); c[0] = q0.x; c[1] = q0.y; c[2] = q0.z; c[3] = q0.w; t.applyQuaternion(q1); w.movedT[0] = t.x; w.movedT[1] = t.y; w.movedT[2] = t.z; t.set(0, 1, 0).applyQuaternion(q1); w.up[0] = t.x; w.up[1] = t.y; w.up[2] = t.z; q1.conjugate(); p0.copy(p1); q0.copy(q1);
    const g = w.stand; g.x = p1.x; g.y = p1.y; g.z = p1.z; g.scale = k; g.yaw = Math.atan2(2 * (q1.w * q1.y + q1.x * q1.z), 1 - 2 * (q1.x * q1.x + q1.y * q1.y)); w.ground = world ? (this.floor ??= (x, z, y) => this.library.world!.floorHeight(x, z, y)) : null;
    a.update(dt, s, w); a.skeleton.write(this.row); this.pose.needsUpdate = true; this.body.rotation.set(a.leanPitch, 0, a.leanRoll); this.body.position.y = a.lift; const h: Held = a.moves.phone ? 'phone' : a.held; if (h !== this.shown) this.show(h);
  }
  private floor: ((x: number, z: number, y: number) => number) | null = null;
  // ---- what the game asks for: call these before `update` in a frame, `ride` last ------------------------------------------------------------
  /** Radians from straight ahead, left and down positive; stays until the next call. */
  look(yaw: number, pitch: number): void { this.animator.lookYaw = yaw; this.animator.lookPitch = pitch; }
  /** Metres in front of a seat where one stands before sitting down, and after getting up. */
  get sitTravel(): { down: number; up: number } { return this.animator.sitTravel; }
  /** `at` is read again in every frame. */
  move(m: Move, at?: Spot3, o: MoveOptions = {}): Promise<void> { let left = false; if (at) { this.object3D.updateWorldMatrix(true, false); left = this.v.set(at.x, at.y, at.z).applyMatrix4(this.inv.copy(this.object3D.matrixWorld).invert()).x > 0.05; } return this.animator.moves.start(m, at ?? null, o, left); }
  ride(b: Bike | null, now?: Riding): void { this.animator.bike = b; if (b && now) this.animator.riding = now; }
  hand(side: 'left' | 'right', out: THREE.Matrix4): THREE.Matrix4 {
    const { at, y, z, x } = HAND; this.animator.limbs.palmAt(side, at, y, z); x[0] = y[1] * z[2] - y[2] * z[1]; x[1] = y[2] * z[0] - y[0] * z[2]; x[2] = y[0] * z[1] - y[1] * z[0]; this.body.updateWorldMatrix(true, false);
    return out.set(x[0], y[0], z[0], at[0], x[1], y[1], z[1], at[1], x[2], y[2], z[2], at[2], 0, 0, 0, 1).premultiply(this.body.matrixWorld);
  }
  /** Lips and hands for as long as a line takes to say. */
  speak(seconds: number): void { this.animator.talking = seconds; }
  /** An umbrella over the head, a phone to read; null: empty hands. */
  hold(what: Held): void { this.animator.held = what; }
  private carried(): void { const k = this.toolSlot?.parts[(this.shown === 'umbrella' ? 'umbrella_' : 'phone_text_') + this.info.gender]; this.tool.reset(); if (k && this.shown && this.gone < 32) this.tool.push(k[0].opaque, 0, 0, this.gone / 32); this.tool.commit(); }
  private show(h: Held): void {
    this.shown = h; this.tool.reset(); this.tool.commit(); if (!h) return; if (this.toolSlot) { this.carried(); return; } if (this.toolBin.length) return; this.toolBin.push(this.tool);
    void this.library.kit().then((f) => { const p = new MeshPool(this.renderer, f.mesh.vertices, f.mesh.index.length), t = this.textures(f), m = makeMaterials(this.library.transcoder, t, p, this.pose, false); this.toolSlot = p.add(f.mesh); this.toolBin.push(p, t, m); this.toolMesh = new PeopleMesh(p, m.opaque, m.opaqueDepth, this.tool); this.toolMesh.castShadow = this.toolMesh.receiveShadow = true; this.body.add(this.toolMesh); this.carried(); }).catch((e) => { this.toolBin.length = 0; console.warn('kit', e); });
  }
  onFoot(cb: (left: boolean) => void): void { this.animator.onFoot = cb; }
  wear(outfit: Outfit): void { dress(this.row, 0, { tints: { ...this.info.tints, ...this.bag?.tints } }, outfit); this.pose.needsUpdate = true; }
  /** Force a level of detail, 0 or 1 (test pages). */
  debugLod(l: number): void { this.lod = l; this.lists(); }
  private lod = 0; /** 0 … 1 in 32 steps: how much of the figure is missing. */ private gone = 0;
  private lists(): void {
    const l = this.lod, q = this.gone / 32, on = q < 1, L = [this.color, this.cards, this.pack]; for (const d of L) d.reset(); if (on) { this.color.push(this.slot.lods[l].opaque, 0, 0, q); this.cards.push(this.slot.lods[l].cards, 0, 0, q); if (this.bag) this.pack.push(this.slot.parts.backpack[l].opaque, 0, 0, q); } for (const d of L) d.commit(); if (this.shown) this.carried();
  }
  /** A wall may push the camera right against the figure: it dissolves instead of filling the picture. Measured from the lens to the line from the head over the hips to the feet. */
  private near(c: THREE.Camera): void {
    const e = this.v.setFromMatrixPosition(c.matrixWorld).applyMatrix4(this.inv), P = this.animator.skeleton.P, A = this.library.anim, h = A.bone('Head') * 3, f = A.bone('L Foot') * 3, g = A.bone('R Foot') * 3, k = this.s1.y;
    const gone = e.lengthSq() * k * k > 16 ? 0 : Math.round(32 * melt(k * Math.min(far(e, P[0], P[1], P[2], P[h], P[h + 1] + 0.12, P[h + 2]), far(e, P[0], P[1], P[2], (P[f] + P[g]) / 2, (P[f + 1] + P[g + 1]) / 2, (P[f + 2] + P[g + 2]) / 2)))); if (gone !== this.gone) { this.gone = gone; this.lists(); }
  }
  get triangles(): number { return this.color.triangles + this.cards.triangles + this.pack.triangles; }
  dispose(): void { this.pool.dispose(); for (const x of [this.tex, this.mats, this.packTex, this.packMats, this.color, this.shadow, this.cards, this.pack, ...this.toolBin]) x?.dispose(); this.pose.dispose(); }
}
/** Metres from a point to the line a–b. */
function far(p: THREE.Vector3, ax: number, ay: number, az: number, bx: number, by: number, bz: number): number { const x = bx - ax, y = by - ay, z = bz - az, t = Math.min(1, Math.max(0, ((p.x - ax) * x + (p.y - ay) * y + (p.z - az) * z) / (x * x + y * y + z * z || 1))); return Math.hypot(p.x - ax - x * t, p.y - ay - y * t, p.z - az - z * t); }
const HAND = { at: new Float32Array(3), x: new Float32Array(3), y: new Float32Array(3), z: new Float32Array(3) };
