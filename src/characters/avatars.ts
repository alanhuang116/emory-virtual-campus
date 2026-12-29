import { Treads } from './treads.ts';
import * as THREE from 'three';
import type { AssetLoader, EnvironmentState, QualitySettings, WorldQuery } from '../core/types.ts';
import type { AvatarMoves, Handling, Move, MoveOptions, Spot3 } from '../play/contracts.ts';
import { rodOf, type Cover } from './brolly.ts';
import { dressed, weather } from './clothes.ts';
import { AnimSet, BONE_COUNT, Container, decodeMesh, kept, Transcoder, type FileSet, type MeshData, type Mips, type PeopleManifest, type PersonHead, type PersonInfo, type Outfit, type Tint } from './data.ts';
import type { Ground, Sole } from './feet.ts';
import { LAMP } from '../render/globals.ts';
import { DrawList, fabric, makeMaterials, melt, MeshPool, PeopleMesh, PeopleTextures, setRod, setTint, type MeshSlot, type PeopleMaterials, type Style } from './people.ts';
import { BAG_SLOT, FACE_OFFSET, pack, PoseTable, ROW_FLOATS } from './poses.ts';
import { PlayerAnimator, type Held, type MoveState, type Place } from './playerAnimator.ts';
import type { Bike, Riding } from './rider.ts';

export const SLOT: Record<keyof Outfit, number> = { top: 1, bottom: 2, shoes: 3, hair: 4, accent: 5, bag: BAG_SLOT };
export const BAG_COLOURS = ['#1f2a44', '#26282c', '#5b2d36', '#4c5340', '#6f7680', '#2f5560', '#8a6a35', '#39508a', '#a39a86'];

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
  const maps = fetchMaps(assets, tc, info.id, set), f = `characters/p/${info.id}.mesh.bin.gz`; if (set !== '.near') { const m = await maps; return { ...m, info, mesh: await decodeMesh(m.file, set ? undefined : info.gender) }; }
  const [m, mesh] = await Promise.all([maps, assets.bytes(f).then((b) => decodeMesh(new Container<PersonHead>(b, f), info.gender))]); return { ...m, info, mesh };
}

/** Only the mesh of a file, without its pictures. */
export async function fetchMesh(assets: AssetLoader, id: string, set: FileSet): Promise<MeshData> { const f = `characters/p/${id}${set}.bin.gz`; return decodeMesh(new Container<PersonHead>(await assets.bytes(f), f)); }

/** The people a visitor can play as, plus everything needed to load them. */
export class AvatarLibrary {
  people: PersonInfo[] = []; bags!: PeopleManifest['bags']; /** Most vertices, indices and moving vertices a near version needs. */ near: [number, number, number] = [0, 0, 0]; anim!: AnimSet; /** The ground under the feet, as soon as there is a world. */ world: WorldQuery | null = null; /** The steps of the stairs on it. */ treads: Treads | null = null; readonly transcoder: Transcoder; private cache = new Map<string, Promise<PlayerAvatar>>();
  /** Shared by all materials of people. */ readonly style: Style = { merged: true, relief: true, tress: true }; /** Whoever has such materials, and the figures. */ readonly styled = new Set<{ restyle(): void }>();
  /** What feet stand on: the ground, and on stairs the steps one sees. */
  readonly ground: Ground = (x, z, y, step) => { const W = this.world!; let h = W.floorHeight(x, z, y); if (h < y - 1.05) for (const d of [-0.03, 0.03]) h = Math.max(h, W.floorHeight(x + d, z, y), W.floorHeight(x, z + d, y)); /* a crack between two floors is no hole */ if (step) step.y = NaN; return this.treads ? this.treads.at(x, z, h, step) : h; };
  /** Does the visitor's figure have its full mesh on this machine? */ rich = true;
  /** Of the pictures at flat angles. */ get sharp(): number { return Math.min(8, this.quality.anisotropy); }
  private constructor(private renderer: THREE.WebGLRenderer, private assets: AssetLoader, private quality: QualitySettings) { this.transcoder = new Transcoder(renderer, assets, () => (this.rich ? 2 : 1)); this.restyle(quality); }
  /** The tier has changed. */
  restyle(q: QualitySettings): void { const s = this.style, was = JSON.stringify(s); s.merged = q.msaa === 0; s.relief = q.tier !== 'mini'; s.tress = q.shadows.mapSize > 1024 || q.shadows.taps > 1; const rich = this.rich; this.rich = q.tier !== 'mini' && q.tier !== 'low'; if (JSON.stringify(s) !== was || rich !== this.rich) for (const m of [...this.styled]) m.restyle(); }
  private static one = new WeakMap<THREE.WebGLRenderer, Promise<AvatarLibrary>>();
  /** The library of this page; the crowd and the avatar picker use the same one, so movements and decoders are loaded once. */
  static shared(renderer: THREE.WebGLRenderer, assets: AssetLoader, quality: QualitySettings): Promise<AvatarLibrary> {
    let p = AvatarLibrary.one.get(renderer); if (p) return p; const l = new AvatarLibrary(renderer, assets, quality);
    p = Promise.all([assets.json<PeopleManifest>('characters/people.json'), AnimSet.load(assets), assets.json<{ ramps: number[][] }>('characters/treads.json').catch(() => null)]).then(([m, a, t]) => { l.treads = Treads.from(t); l.people = m.people; const faces = new Map<string, number>(); for (const p of m.people) { const who = p.of ?? p.id; if (!faces.has(who)) faces.set(who, faces.size); p.face = faces.get(who)!; } l.near = m.near; l.bags = m.bags; l.anim = a; setRod(false, rodOf(a, 'm')); setRod(true, rodOf(a, 'f')); return l; }); AvatarLibrary.one.set(renderer, p); p.catch(() => AvatarLibrary.one.delete(renderer)); return p;
  }
  /** Everyone the player may pick: id, name in both languages, portrait image URL. */
  list(): { id: string; label: { en: string; zh: string }; portrait: string; gender: 'm' | 'f' }[] {
    return this.people.filter((p) => p.player).map((p) => ({ id: p.id, label: p.label!, portrait: this.assets.url(`characters/portraits/${p.id}.webp`), gender: p.gender }));
  }
  info(id: string): PersonInfo { return this.people.find((p) => p.id === id) ?? this.people[0]; }
  /** Somebody a visitor may be, in what they wear in this weather: their own clothes, a warm coat or a rain jacket. */
  today(id: string, e: EnvironmentState): PersonInfo { return dressed(this.info(id), this.people, weather(e)); }
  /** A ready avatar for the player: this person in their first outfit, or as the weather asks for (`e`), with a backpack if they carry one. Of those chosen before only the last one is kept. If they cannot be had, somebody the browser has kept from an earlier visit steps in. */
  async create(id: string, e?: EnvironmentState): Promise<PlayerAvatar> {
    const get = async (who: string): Promise<PlayerAvatar> => { let h = 0; for (const c of who) h = h * 31 + c.charCodeAt(0); const bag = BAG_COLOURS[h % BAG_COLOURS.length], now = e ? this.today(who, e) : null; if (now && now.id !== who) try { return await this.load(who, 0, bag, now); } catch { /* their own clothes will do */ } return this.load(who, 0, bag); }, other = async (): Promise<string | undefined> => { const has = await kept(this.assets), file = (p: string): string => `characters/p/${p}.bin.gz`; return has(file(id)) ? undefined : this.people.find((p) => p.player && has(file(p.id)))?.id; };
    const spare = navigator.onLine === false ? await other() : undefined, a = await get(spare ?? id).catch(async (e) => { const o = await other(); if (!o) throw e; return get(o); }); for (const [k, p] of this.cache) void p.then((b) => { if (b === a || b.object3D.parent || this.cache.get(k) !== p) return; this.cache.delete(k); b.dispose(); }, () => {}); return a;
  }
  /** Loads once per person and outfit; the result can be handed to the player controller as it is. `bag`: colour of the backpack, or null for none. It comes with a light body; where there is power enough the fine one follows (`PlayerAvatar.finest`). */
  load(id: string, outfit = 0, bag: string | null = BAG_COLOURS[0], now: PersonInfo | null = null): Promise<PlayerAvatar> {
    const key = `${id}:${outfit}:${bag}`; let p = this.cache.get(key);
    if (!p) { const info = this.info(id), w = now ?? info, carried = bag !== null && w.bags.includes('backpack'); p = this.files(w, '', carried).then((f) => new PlayerAvatar(this.renderer, this, f, { ...w.outfits[now ? 0 : outfit], bag: bag ?? undefined }, info)); this.cache.set(key, p); p.catch(() => this.cache.delete(key)); }
    return p;
  }
  /** Everything for a figure: light ('') or fine ('.near'); the light one with a distant body, which is enough for its shadow. */
  async files(info: PersonInfo, set: '' | '.near', bag: boolean): Promise<FigureFiles> {
    const { assets, transcoder: tc } = this, [body, back, far] = await Promise.all([fetchPerson(assets, tc, info, set), bag ? fetchMaps(assets, tc, 'backpack', set ? '' : '.far').catch(() => null) : null, set || this.rich ? null : fetchMesh(assets, info.id, '.far').catch(() => null)]); return { info, body, bag: back, far, fine: set !== '' };
  }
  /** Phone, umbrella and shoulder bag, when somebody first needs them. */
  kit(): Promise<PersonFiles> { return fetchPerson(this.assets, this.transcoder, { id: 'kit' } as PersonInfo, this.rich ? '' : '.far'); }
}
interface FigureFiles { info: PersonInfo; body: PersonFiles; bag: Maps | null; /** For the shadow. */ far: MeshData | null; fine: boolean }

/** What is seen of a figure: its mesh, its pictures and what to draw of them. When a finer one has been loaded it takes the place of this one. */
class Figure {
  readonly slot: MeshSlot; readonly body: PeopleMesh; readonly hair: PeopleMesh | null; readonly carried: boolean; private far: MeshSlot | null; private pool: MeshPool; private tex: PeopleTextures; private mats: PeopleMaterials; private colour: DrawList; private cards: DrawList; private shadow: DrawList; private none: DrawList; private near = false;
  constructor(renderer: THREE.WebGLRenderer, private lib: AvatarLibrary, f: FigureFiles, pose: THREE.Texture, before: (c: THREE.Camera) => void) {
    const tc = lib.transcoder, m = f.body.mesh, a = f.far, list = (n: number): DrawList => new DrawList(renderer, n); this.colour = list(f.fine ? 15000 : 5000); this.shadow = list(f.fine ? 6000 : 4000); this.cards = list(f.fine ? 2000 : 1000); this.none = list(1); this.carried = !!f.bag;
    this.pool = new MeshPool(renderer, m.vertices + (a ? a.vertices + 512 : 0), m.index.length + (a ? a.index.length + 1024 : 0), 1, m.face?.vertices ?? 0); this.slot = this.pool.add(m)!; this.far = a ? this.pool.add(a) : null;
    this.tex = new PeopleTextures(renderer, tc, { color: f.body.color.width, normal: f.body.normal.width, data: f.body.data.width, hair: f.body.hair?.width ?? 4, layers: f.bag ? 2 : 1, hairLayers: 1, anisotropy: lib.sharp }); [f.body, f.bag].forEach((p, i) => { if (p) { this.tex.color.set(i, p.color); this.tex.normal.set(i, p.normal); this.tex.data.set(i, p.data); } }); if (f.body.hair) this.tex.hair.set(0, f.body.hair);
    this.mats = makeMaterials(tc, this.tex, this.pool, pose, lib.style); lib.styled.add(this.mats); const near = (c: THREE.Camera): boolean => (c as THREE.OrthographicCamera).right < 20, b = (this.body = new PeopleMesh(this.pool, this.mats.opaque, this.mats.opaqueDepth, this.colour)); b.name = 'body'; b.castShadow = b.receiveShadow = true;
    b.onBeforeRender = (_r, _s, c) => { before(c); b.use(this.colour); }; b.onBeforeShadow = (_r, _o, _c, s) => { if (LAMP.id) { b.use(this.shadow); return; } const n = near(s); b.use(n || !this.near ? this.shadow : this.none); this.near = n; };   // the finer shadow map is drawn first, and it is all the visitor's own shadow needs
    this.hair = f.body.hair ? new PeopleMesh(this.pool, this.mats.cards, this.mats.cardsDepth, this.cards) : null; if (this.hair) { this.hair.name = 'hair'; this.hair.castShadow = this.hair.receiveShadow = true; }
  }
  /** `lod`: 0 or 1; `gone`: 0 … 1. */
  lists(fine: boolean, lod: number, gone: number): void {
    const { colour: c, cards: h, shadow: s, slot: k } = this, one = this.lib.style.merged, l = k.lods[fine ? lod : 0], bag = this.carried ? k.parts.backpack : undefined; for (const d of [c, h, s]) d.reset(); const strands = this.hair; if (strands) { if (one) strands.removeFromParent(); else if (this.body.parent) this.body.parent.add(strands); }   // not there at all rather than hidden: otherwise its programs would be made for nothing
    if (gone < 1) { c.push(l.opaque, 0, 0, gone); if (bag) c.push(bag[fine ? lod : 0].opaque, 0, 1, gone); if (one) c.cards(l.cards, 0, 0, gone); else h.push(l.cards, 0, 0, gone); }
    const f = this.far, w = f ?? k, i = fine ? 1 : 0; s.push(w.lods[i].opaque, 0, 0); const b = this.carried ? w.parts.backpack : undefined; if (b) s.push(b[i].opaque, 0, 0); if (one && this.lib.style.tress) s.cards(k.lods[i].cards, 0, 0); for (const d of [c, h, s]) d.commit();
  }
  get triangles(): number { return this.colour.triangles + this.cards.triangles; }
  dispose(): void { this.body.removeFromParent(); this.hair?.removeFromParent(); this.lib.styled.delete(this.mats); for (const x of [this.pool, this.tex, this.mats, this.colour, this.cards, this.shadow, this.none]) x.dispose(); }
}

/** One person under the player's control. `object3D` stands on its origin and faces +Z; it has to be in its place before `update`. Where it jumps (onto a seat, off a bicycle) the change is hidden. */
export class PlayerAvatar implements AvatarMoves {
  readonly object3D = new THREE.Group(); private body = new THREE.Group(); readonly animator: PlayerAnimator; readonly info: PersonInfo; /** The same person in what they wear now, and in what they are to wear as soon as it has been loaded; the colour of what they carry. */ private worn: PersonInfo; private wish: PersonInfo; private bag: string | undefined;
  private pose: PoseTable; private row: Float32Array; private figure: Figure; private fine = false; /** Settled when the finest version this machine can use is there. */ finest: Promise<void> = Promise.resolve();
  private tool: DrawList; private toolMesh: PeopleMesh | null = null; private toolSlot: MeshSlot | null = null; private toolBin: { dispose(): void }[] = []; /** What is drawn of the kit: 1 a phone, 2 the umbrella in his hand, 4 the one over the visitor's own eyes; and how far it is folded. */ private shown = 0; private fold = 0; private own = false;
  private p0 = new THREE.Vector3(1e9, 0, 0); private q0 = new THREE.Quaternion(); private p1 = new THREE.Vector3(); private q1 = new THREE.Quaternion(); private s1 = new THREE.Vector3(1, 1, 1); private inv = new THREE.Matrix4(); private v = new THREE.Vector3(); private place: Place;
  constructor(private renderer: THREE.WebGLRenderer, private library: AvatarLibrary, f: FigureFiles, outfit: Outfit, own = f.info) {
    this.info = own; this.worn = this.wish = f.info; this.bag = outfit.bag; this.object3D.name = `avatar-${f.info.id}`; this.pose = new PoseTable(renderer, 2); this.row = this.pose.nums; this.tool = new DrawList(renderer, 2000); this.animator = new PlayerAnimator(library.anim, f.info.gender, !!f.info.skirt); this.figure = this.show(f); this.wear(outfit); this.object3D.add(this.body); library.styled.add(this); this.restyle();
    this.place = { stand: { x: 0, y: 0, z: 0, yaw: 0, scale: 1 }, ground: null, up: [0, 1, 0], movedQ: new Float32Array([0, 0, 0, 1]), movedT: [0, 0, 0], aim: (w, o) => { const a = this.v.set(w.x, w.y, w.z).applyMatrix4(this.inv); o[0] = a.x; o[1] = a.y; o[2] = a.z; } }; this.update(0, { speed: 0, grounded: true, verticalSpeed: 0, mode: 'walk', turnRate: 0 });
  }
  update(dt: number, s: MoveState): void {
    const a = this.animator, o = this.object3D, w = this.place, { p0, q0, p1, q1, s1 } = this; o.updateWorldMatrix(true, false); o.matrixWorld.decompose(p1, q1, s1); this.inv.copy(o.matrixWorld).invert(); const k = s1.y, world = this.library.world; if (p0.x === 1e9) { p0.copy(p1); q0.copy(q1); }
    const c = w.movedQ as Float32Array, t = this.v.copy(p0).sub(p1).divideScalar(k); q0.premultiply(q1.conjugate()); c[0] = q0.x; c[1] = q0.y; c[2] = q0.z; c[3] = q0.w; t.applyQuaternion(q1); w.movedT[0] = t.x; w.movedT[1] = t.y; w.movedT[2] = t.z; t.set(0, 1, 0).applyQuaternion(q1); w.up[0] = t.x; w.up[1] = t.y; w.up[2] = t.z; q1.conjugate(); p0.copy(p1); q0.copy(q1);
    const g = w.stand; g.x = p1.x; g.y = p1.y; g.z = p1.z; g.scale = k; g.yaw = Math.atan2(2 * (q1.w * q1.y + q1.x * q1.z), 1 - 2 * (q1.x * q1.x + q1.y * q1.y)); w.ground = world ? this.library.ground : null;
    if (this.roofed !== this.under) { this.under = this.roofed; this.pose.place(0, 0, 0, 0, 0, 1, this.under); } a.update(dt, s, w); pack(a.skeleton, this.pose.shorts); this.row.set(a.mien, FACE_OFFSET); this.pose.send(0, 1); this.grab();
  }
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
  use(h: Handling | null): void { this.animator.moves.use(h); }
  frame(of: 'body' | 'chest' | 'head', out: THREE.Matrix4): THREE.Matrix4 { const P = this.animator.skeleton.P, o = of === 'chest' ? 9 : 15; this.body.updateWorldMatrix(true, false); if (of === 'body') return out.copy(this.body.matrixWorld); return out.makeTranslation(P[o], P[o + 1], P[o + 2]).premultiply(this.body.matrixWorld); }
  /** Lips and hands for as long as a line takes to say. */
  speak(seconds: number): void { this.animator.talking = seconds; }
  /** An umbrella over the head, a phone to read; null: empty hands. */
  hold(what: Held | 'umbrella'): void { this.animator.held = what === 'phone' ? what : null; this.animator.brolly.settle(what === 'umbrella' ? 2 : 0); }
  /** The umbrella: 0 none, 1 closed in the hand, 2 over the head. He takes it out and opens it as one does; in a hurry (`quick`), or he has had it for a while (`now`). Until its model has been loaded his hand stays down. */
  shelter(c: Cover, how: 'calm' | 'brisk' | 'quick' | 'now' = 'calm'): void { const u = this.animator.brolly; if (c && !this.toolSlot) { this.fetch(); return; } u.tempo = how === 'quick' ? 3.5 : how === 'brisk' ? 1.5 : 1; if (how === 'now') u.settle(c); else u.want = c; }
  /** How far it is open over his head, 0 … 1. */
  get covered(): number { const u = this.animator.brolly; return u.up > 0.5 ? u.open : 0; }
  get umbrella(): number { return this.animator.brolly.out; }
  /** The umbrella over the visitor's own eyes: the top of its shaft in the world, +Y along the shaft; null: not to be seen. */
  overhead(m: THREE.Matrix4 | null): void {
    if (!m) { if (this.own) { this.own = false; this.grab(); } return; } const r = this.animator.brolly.rod, n = this.pose.nums, o = ROW_FLOATS, t = (BONE_COUNT + BAG_SLOT) * 4, [X, Y, Z] = AXES;
    MADE.makeBasis(X.fromArray(r.rib), Y.fromArray(r.up), Z.crossVectors(X, Y)).transpose(); STANDS.copy(this.inv).multiply(m).decompose(X, TURNS, Z); TURNS.setFromRotationMatrix(STANDS.makeRotationFromQuaternion(TURNS).multiply(MADE)); Y.multiplyScalar(r.length).add(Z.fromArray(r.grip)).applyQuaternion(TURNS); X.sub(Y);   // its mesh lies in the hand of somebody else: from there to here
    TURNS.toArray(n, o); X.toArray(n, o + 4); for (let i = 0; i < 4; i++) n[o + 8 + i] = n[t + i]; this.pose.send(1, 1); this.own = true; this.grab();
  }
  private carry(): void {
    const k = this.toolSlot?.parts, g = this.info.gender, t = this.tool, w = this.shown, s = this.gone / 32, m = this.toolMesh; t.reset(); if (k && w & 1 && s < 1) t.push(k[`phone_text_${g}`][0].opaque, 0, 0, s); if (k && w & 2 && s < 1) t.push(k[`umbrella_${g}`][0].opaque, 0, 0, s, 0, 0, this.fold);
    if (k && w & 4) t.push(k[`umbrella_${g}`][0].opaque, 1, 0, 0, 1, 0, this.fold); t.commit(); if (m) { m.use(t); m.visible = t.count > 0; }
  }
  /** What the hands hold now. */
  private grab(): void { const a = this.animator, u = a.brolly, w = (a.moves.phone || a.held ? 1 : 0) | (u.seen ? 2 : 0) | (this.own ? 4 : 0), f = w & 6 ? u.fold : 0; if (w === this.shown && f === this.fold) return; this.shown = w; this.fold = f; if (w && !this.toolSlot) this.fetch(); else this.carry(); }
  private fetch(): void {
    if (this.toolBin.length) return; this.toolBin.push(this.tool);
    void this.library.kit().then((f) => {
      const r = this.renderer, tc = this.library.transcoder, p = new MeshPool(r, f.mesh.vertices, f.mesh.index.length), t = new PeopleTextures(r, tc, { color: f.color.width, normal: f.normal.width, data: f.data.width, hair: 4, layers: 1, hairLayers: 1, anisotropy: this.library.sharp }), m = makeMaterials(tc, t, p, this.pose.texture, this.library.style); t.color.set(0, f.color); t.normal.set(0, f.normal); t.data.set(0, f.data);
      this.library.styled.add(m); this.toolSlot = p.add(f.mesh); this.toolBin.push(p, t, m, { dispose: () => { this.library.styled.delete(m); } }); this.toolMesh = new PeopleMesh(p, m.opaque, m.opaqueDepth, this.tool); this.toolMesh.castShadow = this.toolMesh.receiveShadow = true; this.body.add(this.toolMesh); this.carry();
    }).catch((e) => { this.toolBin.length = 0; console.warn('kit', e); });
  }
  onFoot(cb: (left: boolean) => void): void { this.animator.onFoot = cb; }
  /** Told where each of the soles comes down, and when it leaves the ground. */
  onSole(cb: ((s: Sole, on: boolean) => void) | null): void { this.animator.onSole = cb; }
  wear(outfit: Outfit): void { dress(this.row, 0, { tints: { ...this.worn.tints, ...(outfit.bag ? this.library.bags.backpack : undefined) } }, outfit); this.pose.send(0, 1); }
  /** Force a level of detail, 0 or 1 (test pages). */
  debugLod(l: number): void { this.forced = l; this.lists(); }
  private forced = -1; /** 0 … 1 in 32 steps: how much of the figure is missing. */ private gone = 0; /** The visitor looks out of its eyes: only its shadow is drawn. */ eyes = false; /** A game has put the lens before its face on purpose, so that he sees his own hands: true or 1 keeps it whole there, false or 0 lets it dissolve as always, and between them it comes back bit by bit. */ solid: boolean | number = 0; /** It sits in a vehicle, where no snow falls on it. */ roofed = false; private under = false;
  private lists(): void { this.figure.lists(this.fine, this.forced >= 0 ? this.forced : this.library.rich ? 0 : 1, this.gone / 32); if (this.shown) this.carry(); }
  private show(f: FigureFiles): Figure { const g = new Figure(this.renderer, this.library, f, this.pose.texture, (c) => this.near(c)); this.body.add(g.body); this.fine = f.fine; this.animator.jaws = g.slot.jaw; return g; }
  /** Another way to draw people, or more power than before. */
  restyle(): void {
    this.lists(); if (this.library.rich && !this.fine && !this.waits) { this.waits = true; const now = this.worn; this.finest = this.library.files(now, '.near', this.figure.carried).then((f) => { if (!this.closed && this.worn === now) this.swap(f); }).catch((e) => console.warn(`figure ${now.id}`, e)).finally(() => { this.waits = false; if (this.worn !== now && !this.closed) this.restyle(); }); }
  }
  private swap(f: FigureFiles): void { const old = this.figure; this.figure = this.show(f); this.lists(); old.dispose(); }
  /** Other clothes of the same person, because the weather has changed: loaded first, as fine as the old ones, and then changed from one picture to the next. Everything else goes on: where they stand, and how they move. */
  async redress(info: PersonInfo): Promise<void> {
    if (this.closed || info === this.wish) return; this.wish = info; const fine = this.fine, bag = this.bag !== undefined && info.bags.includes('backpack');
    try { const f = await this.library.files(info, fine ? '.near' : '', bag); if (this.closed || this.wish !== info) return; this.worn = info; this.swap(f); this.wear({ ...info.outfits[0], bag: this.bag }); this.restyle(); } catch (e) { if (this.wish === info) this.wish = this.worn; console.warn(`figure ${info.id}`, e); }
  }
  private waits = false; private closed = false;
  /** A wall may push the camera right against the figure: it dissolves instead of filling the picture. Measured from the lens to the line from the head over the hips to the feet. */
  private near(c: THREE.Camera): void {
    const e = this.v.setFromMatrixPosition(c.matrixWorld).applyMatrix4(this.inv), P = this.animator.skeleton.P, A = this.library.anim, h = A.bone('Head') * 3, f = A.bone('L Foot') * 3, g = A.bone('R Foot') * 3, k = this.s1.y;
    const gone = this.eyes ? 32 : e.lengthSq() * k * k > 16 ? 0 : Math.round(32 * (1 - +this.solid) * melt(k * Math.min(far(e, P[0], P[1], P[2], P[h], P[h + 1] + 0.12, P[h + 2]), far(e, P[0], P[1], P[2], (P[f] + P[g]) / 2, (P[f + 1] + P[g + 1]) / 2, (P[f + 2] + P[g + 2]) / 2)))); if (gone !== this.gone) { this.gone = gone; this.lists(); }
  }
  get triangles(): number { return this.figure.triangles; }
  dispose(): void { this.closed = true; this.library.styled.delete(this); this.figure.dispose(); for (const x of this.toolBin.length ? this.toolBin : [this.tool]) x.dispose(); this.pose.dispose(); }
}
/** Metres from a point to the line a–b. */
function far(p: THREE.Vector3, ax: number, ay: number, az: number, bx: number, by: number, bz: number): number { const x = bx - ax, y = by - ay, z = bz - az, t = Math.min(1, Math.max(0, ((p.x - ax) * x + (p.y - ay) * y + (p.z - az) * z) / (x * x + y * y + z * z || 1))); return Math.hypot(p.x - ax - x * t, p.y - ay - y * t, p.z - az - z * t); }
const HAND = { at: new Float32Array(3), x: new Float32Array(3), y: new Float32Array(3), z: new Float32Array(3) };
const MADE = new THREE.Matrix4(), STANDS = new THREE.Matrix4(), TURNS = new THREE.Quaternion(), AXES = [new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3()];
