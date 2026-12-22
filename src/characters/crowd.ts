import * as THREE from 'three';
import type { GameContext, GameSystem, QualitySettings } from '../core/types.ts';
import type { CastSpec, Role, Spot3, Stage } from '../play/contracts.ts';
import { AvatarLibrary, BAG_COLOURS, dress, fetchMaps, fetchPerson, type Maps, type PersonFiles } from './avatars.ts';
import type { MeshData, Outfit, PersonInfo } from './data.ts';
import { decodeMesh } from './data.ts';
import { Dialogue } from './dialogue.ts';
import { Sim, type Agent, type Seat } from './npc.ts';
import { Outlines, type MapFile } from './outlines.ts';
import { DrawList, makeMaterials, melt, MeshPool, nextGrain, PeopleMesh, PeopleTextures, spaceFor, type MeshSlot, type PeopleMaterials, type Room } from './people.ts';
import { BONE_COUNT } from './data.ts';
import { PosePass, STATE_FLOATS, TINT_OFFSET } from './posePass.ts';
import { Part, yawOf, type PartHost } from './stage.ts';
import { busy, Town, type LifeFile } from './town.ts';
import { WalkGraph, type NavFile } from './walkGraph.ts';

/**
 * Everybody comes as a distant body first (levels of detail 2 and 3, 50 KB), then as a light one (level 1), those who are closest to the visitor before the others.
 * Whoever is within a few steps gets their near version, with the full head, in one of a handful of places that are handed on.
 * lod: metres at which each level gives way to the next; full: how many may use the best one; cast: how many different people;
 * first: how many of them before the game starts, and how many of those with their light body (3 MB in all, with the movements and the visitor's own figure); near: places for near versions.
 */
const TIER = {
  low: { lod: [2.6, 9, 24], full: 1, cast: 40, first: [13, 2], near: 2 }, medium: { lod: [4.4, 13, 36], full: 3, cast: 64, first: [17, 4], near: 6 },
  high: { lod: [8, 24, 62], full: 8, cast: 64, first: [17, 4], near: 8 }, ultra: { lod: [13, 36, 95], full: 8, cast: 64, first: [18, 5], near: 8 },
} as const;
const MAX = 352, SPARE = 4;   // rows: the largest crowd plus people with a part; texture layers kept free for faces a part asks for
/** Metres within which a near version is fetched, and up to which it is used once it is there. */
const FETCH = 10, USE = 15;
/** Bytes per second that people may load after the start, and until when: new faces first, then the streets have their turn. */
const RATE = [[14, 320e3], [60, 100e3], [1e9, 240e3]];
/** So many bodies may wear one face, as long as they are far apart. */
const TWINS = 9;
interface Fine { room: Room; slot: MeshSlot | null; who: Member | null; layer: number; hair: number; used: number }
interface Member { info: PersonInfo; /** The distant body and the layer with its small picture. */ far: MeshSlot; farLayer: number; /** The light one; null until it has been loaded. */ slot: MeshSlot | null; asked: boolean; layer: number; hair: number; count: number; turn: number; fine: Fine | null }
/** Metres within which nobody is met twice. */
const APART = 26, NOBODY: LifeFile = { spots: [], quiet: [], doors: [], stops: [], tour: [] };
export interface NearPerson { id: number; distance: number; x: number; z: number; role: Role }

export { busy };

/** The people of campus: passers-by who live on their own, and actors who do as the game asks. */
export class CrowdSystem implements GameSystem, Stage {
  readonly name = 'crowd'; library!: AvatarLibrary; sim!: Sim; readonly stats = { alive: 0, triangles: 0, drawn: 0, ms: 0, people: 0 };
  /** Ids and categories of the places around the player, for lines that belong to a place. Optional; set by the game. */
  placeTags: () => Iterable<string> = () => [];
  private ctx!: GameContext; private tex!: PeopleTextures; private pool!: MeshPool; private mats!: PeopleMaterials; private pass!: PosePass; private members: Member[] = []; private queue: PersonInfo[] = []; private capacity = 0; private loading = false; private uploads: (() => void)[] = []; private bagLayer = 0; private kitLayer = 1; private spare = SPARE; private urgent = false; private coming = new Set<string>(); private gap = new Float32Array(64); private twin = 0; private parts = new Map<string, Part>(); private roles = new Map<Agent, { spec: CastSpec; info: PersonInfo }>(); private host!: PartHost; private bagTints: Record<string, { mean: [number, number, number]; lum: number; stored?: number }> = {}; private kitTints = this.bagTints; private kitSlot: MeshSlot | null = null;
  private fine: Fine[] = []; private fineTex!: PeopleTextures; private finePool!: MeshPool; private fineMats!: PeopleMaterials; private fineKit: MeshSlot | null = null; private fineBody!: PeopleMesh; private fineHair!: PeopleMesh; private fineColour!: DrawList; private fineCards!: DrawList; private spent = 0; private turnOf = 0;
  private body!: PeopleMesh; private hair!: PeopleMesh; private colour!: DrawList; private cards!: DrawList; private shadows!: [DrawList, DrawList]; private hairShadow!: DrawList; private none!: DrawList;
  private order = new Int32Array(MAX); private cam = new THREE.Frustum(); private view = new THREE.Frustum(); private m = new THREE.Matrix4(); private v = new THREE.Vector3(); private d = new THREE.Vector3(); private sphere = new THREE.Sphere(new THREE.Vector3(), 1.25); private centre = new THREE.Vector3(1e9, 0, 0); private eye = new THREE.Vector3(); private lens = new THREE.Vector3(); private town: Town | null = null; private clock = 0; private wait = 0; private near: NearPerson = { id: 0, distance: 0, x: 0, z: 0, role: 'student' }; private heldFor = new Map<number, number>(); private talk = new Dialogue(); private zoom = 1; private target = 0; private drawnFrame = -1; private drawnCam: THREE.Camera | null = null; private frame = 0; private ready = false;

  // ---- loading ------------------------------------------------------------------------------------------------------------------------------
  async init(ctx: GameContext): Promise<void> {
    this.ctx = ctx; const { renderer, assets, quality: q } = ctx, T = TIER[q.tier]; const [lib, nav, life, map] = await Promise.all([AvatarLibrary.shared(renderer, assets, q), assets.json<NavFile>('world/nav.json').catch(() => null), assets.json<LifeFile>('characters/life.json').catch(() => NOBODY), assets.json<MapFile>('world/map.json').catch(() => null), this.talk.load()]); this.library = lib; lib.world = ctx.world; this.zones = life.zones ?? {};
    const cast = this.castOrder(lib.people).slice(0, T.cast), k = q.textureScale, aniso = Math.min(8, q.anisotropy), room = Math.min(cast.length + SPARE, lib.people.length + 1); this.capacity = room + 2;
    this.pass = new PosePass(renderer, lib.anim, MAX); this.tex = new PeopleTextures(renderer, lib.transcoder, { color: 512, normal: 256, data: 256, hair: 256, layers: this.capacity + Math.ceil(room / 4), hairLayers: room, anisotropy: aniso }); const most = (k: 0 | 1, f: 'mesh' | 'far'): number => Math.max(...lib.people.map((p) => p[f][k])), [mv, mi] = spaceFor([...cast.flatMap((p) => [p.mesh, p.far]), ...Array.from({ length: room - cast.length }, (): [number, number][] => [[most(0, 'mesh'), most(1, 'mesh')], [most(0, 'far'), most(1, 'far')]]).flat()]); this.pool = new MeshPool(renderer, mv + 4000, mi + 16000); this.mats = makeMaterials(lib.transcoder, this.tex, this.pool, this.pass.texture, q.msaa > 0);
    const list = (triangles: number): DrawList => new DrawList(renderer, triangles), big = T.near > 6 ? 2 : 1; this.colour = list(90e3 * big); this.cards = list(20e3 * big); this.shadows = [list(60e3 * big), list(60e3 * big)]; this.hairShadow = list(8e3 * big); this.none = list(1); this.fineColour = list(14e3 * T.near); this.fineCards = list(5e3 * T.near);
    this.fineTex = new PeopleTextures(renderer, lib.transcoder, { color: 1024 * k, normal: 512 * k, data: 512 * k, hair: 512 * k, layers: T.near + 2, hairLayers: T.near, anisotropy: aniso }); this.finePool = new MeshPool(renderer, T.near * (lib.near[0] + 512) + 4000, T.near * (lib.near[1] + 1024) + 16000); this.fineMats = makeMaterials(lib.transcoder, this.fineTex, this.finePool, this.pass.texture, q.msaa > 0);
    this.sim = new Sim(lib.anim, MAX, { visible: (x, y, z, r) => this.inView(x, y, z, r), dress: (a, x, z, as) => this.dressUp(a, x, z, null, as), vanish: (a) => this.release(a) }); this.sim.agents.forEach((a, i) => { a.row = i; }); this.sim.world = ctx.world; const plans = new Outlines(map); this.sim.indoors = (x, z) => plans.inside(x, z, 0.8); this.host = { sim: this.sim, anim: lib.anim, route: (x0, z0, x1, z1) => this.route(x0, z0, x1, z1), handOf: (a, side, out) => this.pass.hand(a.row, a.gender, side, this.frame, () => this.sim.write(a, this.pass.state), out), headOf: (a, out) => this.pass.eyes(a.row, a.gender, this.frame, () => this.sim.write(a, this.pass.state), out), letGo: (q) => this.letGo(q) }; if (nav) { const g = (this.sim.graph = new WalkGraph(nav, life.quiet, life.doors)); this.town = new Town(this.sim, g, life, ctx, { hidden: (x, y, z) => this.hidden(x, y, z), inView: (x, y, z, r) => this.inView(x, y, z, r), release: (a) => this.release(a) }, this.v); } this.order.forEach((_, i) => { this.order[i] = i; });
    this.body = new PeopleMesh(this.pool, this.mats.opaque, this.mats.opaqueDepth, this.colour); this.hair = new PeopleMesh(this.pool, this.mats.cards, this.mats.cardsDepth, this.cards); this.body.name = 'crowd'; this.hair.name = 'crowd-hair';
    this.fineBody = new PeopleMesh(this.finePool, this.fineMats.opaque, this.fineMats.opaqueDepth, this.fineColour); this.fineHair = new PeopleMesh(this.finePool, this.fineMats.cards, this.fineMats.cardsDepth, this.fineCards); this.fineBody.name = 'crowd-near'; this.fineHair.name = 'crowd-near-hair';
    for (const m of [this.body, this.hair, this.fineBody, this.fineHair]) { m.receiveShadow = true; m.matrixAutoUpdate = false; } this.body.castShadow = this.hair.castShadow = true; this.hair.renderOrder = this.fineHair.renderOrder = 1;   // light versions cast the shadows of everybody
    const timed = <T>(f: () => T): T => { const t = performance.now(), r = f(); this.lists += performance.now() - t; return r; }; this.body.onBeforeRender = (_r, _s, c) => { timed(() => this.fill(c)); this.body.use(this.colour); }; this.hair.onBeforeRender = (_r, _s, c) => { this.fill(c); this.hair.use(this.cards); }; this.fineBody.onBeforeRender = (_r, _s, c) => { this.fill(c); this.fineBody.use(this.fineColour); }; this.fineHair.onBeforeRender = (_r, _s, c) => { this.fill(c); this.fineHair.use(this.fineCards); };
    const near = (c: THREE.Camera): boolean => (c as THREE.OrthographicCamera).right < 20; this.body.onBeforeShadow = (_r, _o, _c, s) => this.body.use(timed(() => this.fillShadow(s, near(s) ? 0 : 1))); this.hair.onBeforeShadow = (_r, _o, _c, s) => this.hair.use(near(s) ? timed(() => this.fillHairShadow(s)) : this.none);
    const bags = Promise.all([fetchMaps(assets, lib.transcoder, 'backpack'), fetchMaps(assets, lib.transcoder, 'kit')]).then(async ([b, kit]) => {
      for (const t of [this.tex, this.fineTex]) { this.put(t, this.bagLayer, -1, b); this.put(t, this.kitLayer, -1, kit); } this.bagTints = b.tints; this.kitTints = kit.tints; const m = await decodeMesh(kit.file); this.kitSlot = this.pool.add(m); this.fineKit = this.finePool.add(m);
      for (let i = 0; i < T.near; i++) { const r = this.finePool.reserve(...lib.near); if (r) this.fine.push({ room: r, slot: null, who: null, layer: i + 2, hair: i, used: -1e9 }); }
    });
    const first = cast.slice(0, T.first[0]), run = (): void => { while (this.uploads.length) this.uploads.shift()!(); }, light = Promise.all(first.slice(0, T.first[1]).map((p) => fetchPerson(assets, lib.transcoder, p, ''))); await Promise.all([bags, light, ...first.map((p) => this.fetch(p))]); this.queue = cast.slice(T.first[0]); run(); for (const f of await light) { const m = this.members.find((q) => q.info === f.info); if (m) this.lighten(m, f); } run(); ctx.scene.add(this.body, this.hair, this.fineBody, this.fineHair);
    ctx.events.on('player:teleport', () => { this.town?.renew(); }); ctx.events.on('env:changed', () => { this.season = -1; }); this.ready = true;
  }
  /** Who is loaded first: dressed for the season, women and men in turn, mostly students, in a different order on every visit. */
  private castOrder(all: PersonInfo[]): PersonInfo[] {
    const r = all.map((p) => ({ p, k: Math.random() * 0.8 + 1.4 * this.fits(p) - (p.role === 'student' ? 0 : 0.15) - (p.runner ? 0.35 : 0) })).sort((a, b) => b.k - a.k).map((x) => x.p), f = r.filter((p) => p.gender === 'f'), m = r.filter((p) => p.gender === 'm'), out: PersonInfo[] = [], first = Math.random() < 0.5 ? [f, m] : [m, f];
    while (f.length || m.length) for (const l of first) { const p = l.shift(); if (p) out.push(p); } return out;
  }
  /** How likely somebody is met here who works in a certain part of campus: white coats and scrubs belong to the hospital and the clinics. */
  private home(zone: string, x: number, z: number): number { let k = 0; for (const [a, b, r] of this.zones[zone] ?? []) k = Math.max(k, 1 - THREE.MathUtils.smoothstep(Math.hypot(a - x, b - z), r, r + 70)); return 0.05 + 2.6 * k; }
  private zones: Record<string, number[][]> = {};
  /** 0 (summer) … 1 (snow). */
  private get cold(): number { const e = this.ctx.env; return e.weather === 'snow' || e.snowCover > 0.2 ? 1 : e.season === 'winter' ? 0.85 : e.season === 'summer' ? 0 : e.rain > 0.12 ? 0.58 : 0.4; }
  /** 0 … 1: would somebody wear this today?  0: nobody would. In winter no bare arms and legs (but for the odd runner on a dry day), in summer no jackets. */
  private fits(p: PersonInfo): number {
    const cold = this.cold, W = p.wear ?? ['mild']; if (cold > 0.7 && !W.includes('cool')) return p.runner && cold < 1 ? 0.05 : 0; if (cold < 0.15 && !W.includes('warm')) return 0;
    if (cold > 0.7) return W.includes('warm') ? 0.3 : 1;   // a shirt will do, a jacket is better
    let s = 0; for (const w of W) s = Math.max(s, w === 'warm' ? 1 - cold * 1.15 : w === 'cool' ? 0.12 + cold : 1 - Math.abs(cold - 0.45) * 1.1); return THREE.MathUtils.clamp(s, 0.02, 1);
  }
  /** Another season, or snow: whoever is dressed for the old one becomes somebody else at once, as the trees do; and the right people are loaded next. */
  private season = -1; private few = false;
  private change(): void {
    const c = this.cold; if (this.season === c + this.members.length * 10) return; this.season = c + this.members.length * 10; let n = 0; for (const m of this.members) if (this.fits(m.info) > 0) n++; this.few = n < 9; this.queue.sort((a, b) => +(this.fits(b) > 0) - +(this.fits(a) > 0)); if (this.few) return;
    for (const a of this.sim.agents) if (a.alive && a.dressed && !a.part && !a.held && !this.fits(this.members[a.who].info)) this.become(a, this.members[a.who]);
  }
  private async fetch(info: PersonInfo): Promise<void> { this.coming.add(info.id); this.enrol(await fetchPerson(this.ctx.assets, this.library.transcoder, info, '.far')); }
  /** Somebody new: there as soon as their distant body is on the graphics card. */
  private enrol(f: PersonFiles): void {
    const info = f.info, i = this.members.length + this.pending++, farLayer = this.capacity + (i >> 2), q = i & 3; this.uploads.push(() => { this.tex.color.set(farLayer, f.color, q); this.tex.normal.set(farLayer, f.normal, q); this.tex.data.set(farLayer, f.data, q); });
    this.mesh(f.mesh, q, (far) => { this.pending--; if (!far) return; this.members.push({ info, far, farLayer, slot: null, asked: false, layer: i + 2, hair: i, count: 0, turn: Math.floor(Math.random() * 8), fine: null }); this.stats.people = this.members.length; for (const [a, r] of this.roles) if (r.info === info && !a.dressed) this.costume(a, r.spec, info); });
  }
  /** Room for a mesh and the mesh itself, spread over a few frames. */
  private mesh(m: MeshData, quarter: number, then: (s: MeshSlot | null) => void): void { this.uploads.push(() => { const r = this.pool.reserve(m.vertices, m.index.length), f = r && this.pool.fill(r, m, quarter); if (!f) { console.warn('people: mesh pool is full'); then(null); return; } this.uploads.unshift(...f.steps, () => then(f.slot)); }); }
  /** The body for some metres away. */
  private lighten(m: Member, f: PersonFiles): void { m.asked = true; this.put(this.tex, m.layer, f.hair ? m.hair : -1, f); this.mesh(f.mesh, 0, (s) => { m.slot = s; }); }
  /** One download at a time after the start, and never faster than the budget allows: a face that a part asks for, somebody the visitor talks to, light bodies for those who are close or soon will be; then near versions, new faces and the other light bodies in turn. */
  private stream(): void {
    if (this.uploads.length) { this.uploads.shift()!(); return; } if (this.loading || (this.clock < 0.2 && !this.urgent)) return; let may = 0; for (let i = 0, t = 0; i < RATE.length && this.clock > t; t = RATE[i++][0]) may += (Math.min(this.clock, RATE[i][0]) - t) * RATE[i][1];
    const open = may > this.spent, c = this.close(), pale = this.pale(), D = TIER[this.ctx.quality.tier].lod[1] * 1.4, soon = pale && pale.far < D ? this.members[pale.who] : null; let n = -1;
    if (this.urgent && this.queue.length) n = 1; else if (c?.held) n = 0; else if (soon) n = 2; else if (open) for (let k = 0; k < 3 && n < 0; k++) { const j = this.turnOf++ % 3; if (j === 0 ? c !== null : j === 1 ? this.queue.length > 0 : pale !== null) n = j; }
    if (n < 0) return; this.loading = true; const who = n === 0 ? c!.member.info : n === 1 ? this.queue.shift()! : this.members[pale!.who].info; if (n === 1) this.urgent = false; this.spent += n === 0 ? who.nearBytes : n === 1 ? who.farBytes : who.bytes;
    (n === 0 ? this.refine(c!.member, c!.into) : n === 1 ? this.fetch(who) : this.light(this.members[pale!.who])).catch((e) => console.warn(`person ${who.id}`, e)).finally(() => { this.loading = false; });
  }
  /** The nearest one of whom there is only a distant body. */
  private pale(): Agent | null { const L = this.sim.agents; for (let i = 0; i < MAX; i++) { const a = L[this.order[i]]; if (!a.alive) break; if (a.dressed && !this.members[a.who].asked) return a; } return null; }
  private async light(m: Member): Promise<void> { m.asked = true; this.lighten(m, await fetchPerson(this.ctx.assets, this.library.transcoder, m.info, '')); }
  private closest: { member: Member; into: Fine; held: boolean } | null = null;
  /** Who deserves a finer version now, and which place can be handed on: an empty one or the one nobody has needed for longest. */
  private close(): { member: Member; into: Fine; held: boolean } | null {
    const L = this.sim.agents, o = this.order; let who: Member | null = null, held = false;
    for (let i = 0; i < MAX; i++) { const a = L[o[i]]; if (!a.alive || a.far > USE) break; if (!a.dressed) continue; const m = this.members[a.who]; if (m.fine) { m.fine.used = this.clock; continue; } if (!who && (a.far < FETCH || a.held) && (a.unseen < 0.3 || a.far < 3)) { who = m; held = a.held || a.part !== null; } }
    if (!who || !this.fine.length) return null; let into = this.fine[0]; for (const f of this.fine) if (f.used < into.used) into = f; if (into.who && this.clock - into.used < 1.5) return null; const c = (this.closest ??= { member: who, into, held }); c.member = who; c.into = into; c.held = held; return c;
  }
  private async refine(m: Member, f: Fine): Promise<void> {
    if (f.who) f.who.fine = null; f.who = m; f.used = this.clock; f.slot = null; try { const p = await fetchPerson(this.ctx.assets, this.library.transcoder, m.info, '.near'); this.put(this.fineTex, f.layer, p.hair ? f.hair : -1, p); const q = this.finePool.fill(f.room, p.mesh); if (q) this.uploads.push(...q.steps, () => { f.slot = q.slot; if (f.who === m) m.fine = f; }); } catch (e) { f.who = null; f.used = -1e9; throw e; }
  }
  private pending = 0; /** Milliseconds spent on draw lists since the last update. */ private lists = 0;
  private put(t: PeopleTextures, layer: number, hair: number, m: Maps): void { this.uploads.push(() => t.color.set(layer, m.color), () => { t.normal.set(layer, m.normal); t.data.set(layer, m.data); if (hair >= 0 && m.hair) t.hair.set(hair, m.hair); }); }

  // ---- who is it, and what do they wear -----------------------------------------------------------------------------------------------------
  /** Pick somebody for a place in the world: rarely seen, right for the weather, and never within sight of their own twin or of the visitor's figure. */
  private dressUp(a: Agent, x: number, z: number, not: Member | null = null, as?: 'visitor' | 'guide'): boolean {
    let best: Member | null = null, top = -1; const night = this.ctx.env.night > 0.6, near = this.gap, p = this.ctx.player, close = (this.eye.x - x) ** 2 + (this.eye.z - z) ** 2 < 16 * 16; near.fill(1e9); for (const q of this.sim.agents) if (q.alive && q.dressed && q !== a) { const d = (q.x - x) ** 2 + (q.z - z) ** 2; if (d < near[q.who]) near[q.who] = d; }
    this.members.forEach((m, i) => {
      if (m === not || near[i] < APART * APART || (m.info.id === p.avatar && (p.position.x - x) ** 2 + (p.position.z - z) ** 2 < 70 * 70)) return; const role = m.info.role === 'student' ? (as === 'visitor' ? 0.5 : 1) : as === 'guide' ? 0 : as === 'visitor' ? 1.6 : night ? 0.15 : 0.5; if (m.info.runner && (m.count > 0 || this.ctx.env.rain > 0.3)) return;
      const fit = this.few ? Math.max(0.02, this.fits(m.info)) : this.fits(m.info); if (!fit) return;
      const w = (fit * (close && !m.slot ? 0.05 : 1) * role * (m.info.runner ? 0.25 : 1) * (m.info.zone ? this.home(m.info.zone, x, z) : 1)) / (1 + m.count) ** 2.2, s = Math.pow(this.sim.rnd(), 0.02 / Math.max(1e-4, w)); if (s > top) { top = s; best = m; }
    });
    if (!best) return false; this.wear(a, best, this.sim.rnd); return true;
  }
  /** Turn an agent into a certain person; `r` decides size, outfit and bag, so the same numbers give the same look. */
  private wear(a: Agent, m: Member, r: () => number, bag?: boolean): void {
    if (a.dressed) this.members[a.who].count--; a.dressed = true; a.who = this.members.indexOf(m); m.count++; const p = m.info; a.gender = p.gender; a.runner = !!p.runner; a.scale = p.height[0] + (p.height[1] - p.height[0]) * r(); a.layer = m.layer;
    const O = p.outfits, any = (): Outfit => O[Math.floor(r() * O.length)], outfit: Outfit = { ...O[(a.part ? Math.floor(r() * 64) : m.turn++) % O.length] }; if (p.role !== 'staff') { outfit.bottom = any().bottom; outfit.shoes = any().shoes; outfit.hair = any().hair; } const b = r(), some = p.role === 'student' ? (b < 0.62 && p.bags.includes('backpack') ? 'backpack' : b < 0.76 && p.bags.includes('messenger') ? 'messenger' : b < 0.4 && p.bags.length ? p.bags[0] : '') : b < 0.5 ? p.bags[0] ?? '' : ''; a.bag = bag === undefined ? some : bag ? p.bags[0] ?? '' : ''; outfit.bag = BAG_COLOURS[Math.floor(r() * BAG_COLOURS.length)];
    dress(this.pass.state, a.row * STATE_FLOATS + TINT_OFFSET - BONE_COUNT * 12, { tints: { ...p.tints, ...(a.bag === 'backpack' ? this.bagTints : this.kitTints) } }, outfit, r);
  }
  private release(a: Agent): void { if (a.part) return; if (a.dressed) { this.members[a.who].count--; a.dressed = false; } this.sim.remove(a); this.heldFor.delete(a.row); }

  // ---- how many, and where --------------------------------------------------------------------------------------------------------------------
  private inView(x: number, y: number, z: number, r: number): boolean { this.sphere.center.set(x, y + 0.9, z); this.sphere.radius = r; return this.view.intersectsSphere(this.sphere); }
  private hidden(x: number, y: number, z: number): boolean {
    if (!this.inView(x, y, z, 1.5)) return true; const c = this.ctx.camera.position; this.d.set(x - c.x, y + 1.3 - c.y, z - c.z); const l = this.d.length(); if (l < 12) return false; const h = this.ctx.world.raycast(c, this.d.multiplyScalar(1 / l), l); return !!h && h.distance < l - 1.5;
  }
  private crowdSize(): number {
    const e = this.ctx.env, w = e.weather === 'storm' ? 0.35 : e.weather === 'rain' ? 0.6 : e.weather === 'snow' ? 0.55 : 1; return this.ctx.quality.crowd.total * busy(e.hour) * w * (e.season === 'summer' ? 0.7 : 1);
  }
  private populate(dt: number): void {
    const { camera, player, world } = this.ctx, cp = camera.position, far = cp.distanceTo(player.position) > 25, town = this.town; if (!town) return;
    if (far) { camera.getWorldDirection(this.d); const h = cp.y - world.groundHeight(cp.x, cp.z), k = Math.min(110, 8 + Math.max(0, h) * 1.6) / (Math.hypot(this.d.x, this.d.z) || 1); this.v.set(cp.x + this.d.x * k, 0, cp.z + this.d.z * k); this.eye.copy(cp); } else { this.v.copy(player.position).setY(0); this.eye.copy(player.position); this.eye.y += 1.65; }   // a camera away from the player: people belong where it looks
    if (this.v.distanceTo(this.centre) > 60) town.renew(); this.centre.copy(this.v); this.change(); this.target = Math.round(Math.min(this.crowdSize(), this.members.length * TWINS + this.parts.size)); town.update(dt, this.eye, this.v.x, this.v.z, this.target); if ((this.wait -= dt) < 0) { this.wait = 0.1; this.mingle(); }
  }
  /** People wander, so two copies of one person can come within sight of each other: the one nobody is looking at (or who is far away) becomes somebody else. New faces are handed out the same way. */
  private mingle(): void {
    const L = this.sim.agents;
    const free = (a: Agent): number => (a.held || a.part || a.tour || a.gone || a.runner ? -1 : a.unseen > 0.3 ? 1000 : a.far > 48 ? a.far : -1), who = (a: Agent): boolean => { const p = this.ctx.player; return this.members[a.who].info.id === p.avatar && (p.position.x - a.x) ** 2 + (p.position.z - a.z) ** 2 < 55 * 55; };
    for (let n = 0; n < 6; n++) {
      const a = L[(this.twin = (this.twin + 1) % MAX)]; if (!a.alive || !a.dressed) continue; if (who(a) && free(a) > 0) { this.become(a, this.members[a.who]); continue; }
      for (const b of L) if (b !== a && b.alive && b.dressed && b.who === a.who && (a.x - b.x) ** 2 + (a.z - b.z) ** 2 < (APART + 4) ** 2) { const x = free(a) > free(b) ? a : b; if (free(x) > 0) this.become(x, this.members[x.who]); break; }
    }
    if (this.members.length < 2) return; let m = this.members[0]; for (const q of this.members) if (q.count > m.count) m = q; if (m.count < 2 || m.count <= this.sim.alive / this.members.length + 1) return; const i = this.members.indexOf(m);
    for (const a of L) if (a.alive && a.dressed && a.who === i && a.unseen > 1.5 && free(a) > 0 && a.over === null) { this.become(a, m); return; }
  }
  /** Somebody else, but not `not`, takes over where they are. */
  private become(a: Agent, not: Member): boolean { const g = a.gender, sc = a.scale, was = a.runner; if (!this.dressUp(a, a.x, a.z, not)) return false; if (a.gender !== g) this.sim.regender(a); a.pace *= a.scale / sc; if (a.runner !== was) a.runner = false; return true; }

  // ---- one frame ------------------------------------------------------------------------------------------------------------------------------
  update(dt: number): void {
    if (!this.ready) return; const { camera, env, player, quality } = this.ctx, s = this.sim; this.frame++; nextGrain(); this.clock += dt; this.stream();
    const t0 = performance.now(); camera.updateMatrixWorld(); this.m.multiplyMatrices(camera.projectionMatrix, this.m.copy(camera.matrixWorld).invert()); this.view.setFromProjectionMatrix(this.m); this.zoom = Math.tan((camera.fov * Math.PI) / 360) / 0.6; s.world = this.ctx.world; this.populate(dt); s.step(dt, player, env);
    for (const [id, t] of this.heldFor) { const a = s.agents[id]; if (t + dt > 40 || a.dist > 5.5) this.endTalk(id); else this.heldFor.set(id, a.talking > 0 ? 0 : t + dt); }
    const T = TIER[quality.tier], L = s.agents, c = camera.position, o = this.order; let top = 0; for (const a of L) if (a.alive) { top = a.row + 1; if (a.moved) { a.moved = false; s.write(a, this.pass.state); } a.far = Math.hypot(a.x - c.x, a.y + 1 - c.y, a.z - c.z) * this.zoom; } else a.far = 1e9;
    for (let i = 1; i < MAX; i++) { const x = o[i], d = L[x].far; let j = i - 1; while (j >= 0 && L[o[j]].far > d) { o[j + 1] = o[j]; j--; } o[j + 1] = x; }
    let full = T.full, near = quality.crowd.near; for (let i = 0; i < MAX; i++) { const a = L[o[i]]; if (!a.alive) break; const seen = this.inView(a.x, a.y, a.z, 1.3); let l = a.far < T.lod[0] ? 0 : a.far < T.lod[1] ? 1 : a.far < T.lod[2] ? 2 : 3; if (l === a.lod + 1 && a.far < T.lod[a.lod] * 1.07) l = a.lod; const m = this.members[a.who]; if (l === 0 && (full <= 0 || !m?.fine)) l = 1; if (l < 2 && (near <= 0 || !(m?.slot || m?.fine))) l = 2; if (seen) { if (l === 0) full--; if (l <= 1) near--; } a.lod = l; }
    const E = this.pass.exact; E.length = 0; if (this.parts.size) for (const p of this.parts.values()) if (p.exact) E.push(p);
    this.pass.run(top); this.stats.alive = s.alive; this.stats.ms += (performance.now() - t0 + this.lists - this.stats.ms) * 0.05; this.lists = 0;
  }
  private frustum(c: THREE.Camera): void { this.m.multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse); this.cam.setFromProjectionMatrix(this.m); }
  private sees(a: Agent): boolean { this.sphere.center.set(a.x, a.y + 0.95 * a.scale, a.z); this.sphere.radius = 1.25; return this.cam.intersectsSphere(this.sphere); }
  /** Body, bag and whatever is in the hand; `f`: from the near buffers, which hold levels 0 and 1; the light body is level 1, the distant one 2 and 3. */
  private push(l: DrawList, a: Agent, lod: number, f: Fine | null = null, gone = 1 - a.shade): void {
    const m = this.members[a.who], light = !f && lod < 2 ? m.slot : null, s = f ? f.slot! : light ?? m.far, i = f ? lod : light ? 0 : Math.max(0, lod - 2); l.push(s.lods[i].opaque, a.row, f ? f.layer : light ? m.layer : m.farLayer, gone); if (a.bag && a.far < 90 && a.mode !== 'sit' && a.mode !== 'lawn') { const b = s.parts[a.bag]; if (b) l.push(b[i].opaque, a.row, a.bag === 'backpack' ? this.bagLayer : this.kitLayer, gone); }
    const p = this.sim.prop(a), kit = f ? this.fineKit : this.kitSlot; if (p && kit) { const k = kit.parts[a.gender === 'm' ? KIT_M[p] : KIT_F[p]]; if (k) l.push(k[lod].opaque, a.row, this.kitLayer, gone); }
  }
  /** 0 … 1: how much of somebody is missing, because they come or go, or because they stand right at the lens and would fill the picture. */
  private gone(a: Agent, eye: THREE.Vector3): number { if (a.far > 3) return 1 - a.shade; const top = a.y + (a.mode === 'sit' ? 1.35 : a.mode === 'lawn' ? 0.8 : 1.75) * a.scale; return Math.max(1 - a.shade, melt(Math.hypot(a.x - eye.x, a.z - eye.z, Math.max(0, eye.y - top, a.y - eye.y)))); }
  private fill(c: THREE.Camera): void {
    if (this.drawnFrame === this.frame && this.drawnCam === c) return; this.drawnFrame = this.frame; this.drawnCam = c; this.frustum(c); const L = this.sim.agents, o = this.order, O = this.colour, H = this.cards, FO = this.fineColour, FH = this.fineCards; let n = 0; O.reset(); H.reset(); FO.reset(); FH.reset(); const eye = this.lens.setFromMatrixPosition(c.matrixWorld);
    for (let i = 0; i < MAX; i++) {
      const a = L[o[i]]; if (!a.alive) break; if (!a.dressed || a.far > 420 || !this.sees(a)) continue; const gone = this.gone(a, eye); if (gone > 0.98) continue; n++; const m = this.members[a.who], f = a.lod < 2 && m.fine?.slot ? m.fine : null; this.push(f ? FO : O, a, a.lod, f, gone); if (!m.info.hair) continue;
      if (f) FH.push(f.slot!.lods[a.lod].cards, a.row, f.hair, gone); else if (a.lod < 2 && m.slot) H.push(m.slot.lods[0].cards, a.row, m.hair, gone);
    }
    O.commit(); H.commit(); FO.commit(); FH.commit(); this.stats.drawn = n; this.stats.triangles = O.triangles + H.triangles + FO.triangles + FH.triangles;
  }
  /** Shadows need far less detail than faces, and the cheapest bodies do for shadows that the finer cascade already covers. */
  private fillShadow(c: THREE.Camera, cascade: 0 | 1): DrawList {
    const l = this.shadows[cascade], rich = this.ctx.quality.shadows.mapSize > 1024; this.frustum(c); l.reset(); for (const a of this.sim.agents) if (a.alive && a.dressed && a.shade > 0.5 && this.sees(a)) this.push(l, a, cascade === 0 ? (a.dist < (rich ? 12 : 4.5) ? 1 : 2) : a.dist > 8 && a.dist < (rich ? 40 : 18) ? 2 : 3); l.commit(); return l;
  }
  private fillHairShadow(c: THREE.Camera): DrawList {
    const l = this.hairShadow; this.frustum(c); l.reset(); for (const a of this.sim.agents) { if (!a.alive || !a.dressed || a.dist > 4.5) continue; const m = this.members[a.who]; if (m.info.hair && m.slot && this.sees(a)) l.push(m.slot.lods[0].cards, a.row, m.hair); } l.commit(); return l;
  }
  setQuality(q: QualitySettings): void { if (!this.ready) return; const a = q.msaa > 0; for (const m of [this.mats.cards, this.fineMats.cards]) if (m.alphaToCoverage !== a) { m.alphaToCoverage = a; m.needsUpdate = true; } }

  // ---- for the game ---------------------------------------------------------------------------------------------------------------------------
  /** Places to sit. Heading in degrees, like everywhere: 0 looks north. */
  addSeats(l: readonly Seat[]): void { this.sim?.addSeats(l); this.town?.addSeats(l); }
  /** A round place where somebody plays: nobody settles down there, and those who stand or sit there leave. r = 0 gives it back. */
  keepFree(x: number, z: number, r: number): void { this.sim?.keepFree(x, z, r); }
  seatTaken(s: Seat): boolean { return !!this.sim && this.sim.seatTaken(s); }
  /** Somebody of the crowd to talk to; people with a part belong to whoever cast them. The result is reused between calls. */
  nearest(pos: THREE.Vector3, radius: number): NearPerson | null {
    if (!this.ready) return null; this.found = null; this.foundAt = radius * radius; this.foundX = pos.x; this.foundY = pos.y; this.foundZ = pos.z; this.sim.within(pos.x, pos.z, radius, this.closer); const best = this.found as Agent | null; if (!best) return null; const n = this.near; n.id = best.row; n.distance = Math.sqrt(this.foundAt); n.x = best.x; n.z = best.z; n.role = this.members[best.who].info.role; return n;
  }
  private found: Agent | null = null; private foundAt = 0; private foundY = 0; private foundX = 0; private foundZ = 0;
  /** People who sit or lie are spoken to from the front half only: they cannot turn round. */
  private closer = (a: Agent, d2: number): void => {
    if (!a.dressed || a.runner || a.part || a.tour || a.gone || d2 >= this.foundAt || Math.abs(a.y - this.foundY) >= 1.6) return; if ((a.mode === 'sit' || a.mode === 'lawn') && (this.foundX - a.x) * Math.sin(a.yaw) + (this.foundZ - a.z) * Math.cos(a.yaw) < 0) return; this.foundAt = d2; this.found = a;
  };
  /**
   * Who is within r metres of a point. With a list: their ids. With a height and a Float32Array: x, z and velocity in metres per second, four numbers each,
   * for people within 2.5 m of that height (those with a part included). Returns how many; nothing is allocated. Good for r up to about 120.
   */
  around(x: number, z: number, r: number, out: number[]): number; around(x: number, y: number, z: number, r: number, out: Float32Array): number;
  around(x: number, a: number, b: number, c: number | number[], out?: Float32Array): number {
    if (!this.ready) return 0; if (out) return this.sim.around(x, a, b, c as number, out); this.ids = c as number[]; this.idN = 0; this.sim.within(x, a, b, this.list); return this.idN;
  }
  private ids: number[] = []; private idN = 0; private list = (a: Agent): void => { this.ids[this.idN++] = a.row; };
  /** What somebody is doing and who is with them, themselves first. */
  about(id: number): { doing: 'walk' | 'run' | 'stand' | 'sit' | 'lawn'; phone: boolean; with: readonly number[] } | null {
    const a = this.sim?.agents[id]; if (!a?.alive || !a.dressed) return null; const l = [id]; if (a.group) for (const m of a.group.members) if (m !== a) l.push(m.row); return { doing: a.mode === 'walk' ? (a.runner || a.hurry ? 'run' : 'walk') : a.mode, phone: this.sim.prop(a).startsWith('phone'), with: l };
  }
  /** They stop, turn to the player and say something (`npc:talk`). Calling it again makes them say the next thing. */
  startTalk(id: number): string {
    const a = this.sim?.agents[id]; if (!a?.alive) return ''; for (const other of [...this.heldFor.keys()]) if (other !== id) this.endTalk(other); const again = a.held; a.held = true; if (a.ow > 0 && this.sim.prop(a) !== 'umbrella') a.overOn = false; const line = this.line(a); a.talking = 0.8 + Math.min(7, line.length * (/[\u4e00-\u9fff]/.test(line) ? 0.17 : 0.052)); a.greet = !again; this.heldFor.set(id, 0); if (line) this.ctx.events.emit('npc:talk', { id, line }); return line;
  }
  endTalk(id: number): void { const a = this.sim?.agents[id]; this.heldFor.delete(id); if (!a?.held) return; a.held = false; a.talking = 0; a.glance = 0.8; if (a.mode === 'stand' && !a.group) a.goal = Math.max(a.goal, 6); }
  private line(a: Agent): string {
    const e = this.ctx.env, h = e.hour, p = this.members[a.who].info, now = new Set<string>([p.role, e.season, e.weather, h < 5 || h >= 20.5 ? 'night' : h < 11 ? 'morning' : h < 13.5 ? 'noon' : h < 17.5 ? 'afternoon' : 'evening', a.mode === 'sit' ? 'sit' : a.mode === 'lawn' ? 'lawn' : 'walk']); if (a.mode === 'sit') now.add('sitting'); if (a.mode === 'walk') now.add('walking'); if (e.season === 'autumn') now.add('fall'); if (e.weather === 'storm') now.add('rain'); if (e.night < 0.5) now.add('day'); if (a.group) now.add('group'); const o = this.sim.prop(a); if (o === 'phone_text' || o === 'phone_call') now.add('phone');
    return this.talk.pick(now, new Set(this.placeTags()), this.sim.rnd, document.documentElement.lang.startsWith('zh') ? 'zh' : 'en');
  }
  /** Moves a point (the player's feet) out of people standing there; returns true if it touched somebody. */
  pushOut(pos: THREE.Vector3, radius = 0.3): boolean { if (!this.ready) return false; this.shoved = pos; this.shoveR = radius + 0.24; this.hit = false; this.sim.within(pos.x, pos.z, this.shoveR, this.shove); return this.hit; }
  private shoved!: THREE.Vector3; private shoveR = 0; private hit = false; private shove = (a: Agent): void => { const p = this.shoved, dx = p.x - a.x, dz = p.z - a.z, d = Math.hypot(dx, dz); if (Math.abs(a.y - p.y) > 1.5 || d >= this.shoveR) return; const k = d > 1e-3 ? (this.shoveR - d) / d : 0; p.x += dx * k; p.z += dz * k; this.hit = true; };
  // ---- people with a part ---------------------------------------------------------------------------------------------------------------------
  /** Asking twice for the same id gives the same person. They stand there at once; their body appears as soon as it has been loaded. */
  cast(spec: CastSpec): Part {
    const old = this.parts.get(spec.id); if (old?.alive) return old; const s = this.sim; let a = s.free(); if (!a) { a = s.agents.reduce((p, q) => (!q.part && !q.held && (p.part || q.dist > p.dist) ? q : p)); this.release(a); }
    const info = this.somebody(spec); s.blank(a); a.dressed = false; a.gender = info.gender; const part = new Part(spec.id, a, this.host, spec.role ?? info.role); a.part = part; this.parts.set(spec.id, part); a.umbrella = true; a.yaw = yawOf(spec.heading ?? 180 - this.ctx.player.heading); s.put(a, spec.x, spec.z); a.floor = a.y; a.mode = spec.pose ?? 'stand'; a.pace = 1.4 * info.pace; const c = s.clips[a.gender]; a.gait = c.walk; s.snap(a, a.mode === 'sit' ? c.sit : a.mode === 'lawn' ? c.lawn : c.idle);
    part.face(null); part.position.set(a.x, a.y, a.z); this.roles.set(a, { spec, info }); this.want(info); this.costume(a, spec, info); return part;
  }
  hire(id: number): Part | null {
    const s = this.sim, a = s?.agents[id]; if (!a?.alive || !a.dressed) return null; if (a.part) return a.part; a.held = false; this.heldFor.delete(id); if (s.prop(a).startsWith('phone')) a.overOn = false; a.rising = false; if (a.mode === 'walk') a.speed = Math.min(a.speed, 1.4); a.runner = false; a.gait = s.clips[a.gender].walk;
    const part = new Part(`crowd-${id}-${this.frame}`, a, this.host, this.members[a.who].info.role); a.part = part; this.parts.set(part.id, part); return part;
  }
  noticed(what: 'wave' | 'cheer' | 'bell' | 'frisbee' | 'fall', at: Spot3): void { if (this.ready) this.sim.noticed(what, at.x, at.y, at.z); }
  /** They carry on where they were: in their group, on their seat, or on their way. */
  private letGo(p: Part): void {
    const a = p.a, g = a.group, s = this.sim, off = a.carried || p.rode; a.carried = false; a.part = null; a.unseen = 0; this.parts.delete(p.id); this.roles.delete(a); if (off) { this.release(a); return; } if (a.mode === 'sit' || a.mode === 'lawn') { if (g?.kind !== a.mode) { if (g) s.leave(a); a.goal = 60; } return; }
    if (g && g.kind === 'stand') { a.mode = 'stand'; return; } if (g && g.kind !== 'walk') s.leave(a); a.mode = 'stand'; s.setOff(a, a.group ? a.group.members[0] : a);
  }
  /** The person a part is played by: the one asked for, otherwise always the same one for the same id, dressed for the weather. */
  private somebody(spec: CastSpec): PersonInfo {
    const all = this.library.people, named = spec.person ? all.find((p) => p.id === spec.person) : undefined; if (named) return named; const role = spec.role ?? 'student', l = all.filter((p) => p.role === role && !p.runner && !p.zone), ok = l.filter((p) => this.fits(p) > 0.35), k = ok.length ? ok : l.length ? l : all; return k[hash(spec.id) % k.length];
  }
  private costume(a: Agent, spec: CastSpec, info: PersonInfo): void { const m = this.members.find((q) => q.info === info); if (!m) return; let h = hash(spec.id + info.id); this.wear(a, m, () => { h = Math.imul(h ^ (h >>> 15), 2246822519) >>> 0; h = (h ^ (h >>> 13)) >>> 0; return h / 4294967296; }, spec.bag); a.pace = 1.4 * info.pace * (0.4 + 0.6 * a.scale); }
  /** Make sure a face will be there, before those still waiting to be loaded. */
  private want(p: PersonInfo): void { if (this.coming.has(p.id)) return; const i = this.queue.indexOf(p); if (i >= 0) this.queue.splice(i, 1); else if (this.spare > 0) this.spare--; else if (this.queue.length) this.queue.pop(); else return; this.queue.unshift(p); this.urgent = true; }
  private route(x0: number, z0: number, x1: number, z1: number): Float32Array {
    const d = Math.hypot(x1 - x0, z1 - z0), line = Float32Array.of(x0, z0, x1, z1); if (d < 1 || (d < 40 && this.open(x0, z0, x1, z1, d))) return line; return this.sim.graph?.route(x0, z0, x1, z1) ?? line;
  }
  /** Nothing in the way, and no bank to climb: they can walk straight over. */
  private open(x0: number, z0: number, x1: number, z1: number, d: number): boolean {
    const w = this.ctx.world, y0 = w.floorHeight(x0, z0, w.groundHeight(x0, z0) + 2.2), y1 = w.floorHeight(x1, z1, w.groundHeight(x1, z1) + 2.2); if (Math.abs(y1 - y0) > 0.6 + d * 0.16) return false;
    for (const h of [0.45, 1.2]) { this.v.set(x0, y0 + h, z0); this.d.set((x1 - x0) / d, (y1 - y0) / d, (z1 - z0) / d).normalize(); if (w.raycast(this.v, this.d, d)) return false; } const t = w.surfaceAt((x0 + x1) / 2, (z0 + z1) / 2); return t !== 'water' && !(t === 'mulch' && d > 6);
  }
  /** Behind the start page: the one pass of ours that is not in the scene. */
  compile(): void { this.pass?.compile(); }
  dispose(): void { this.ready = false; this.ctx.scene.remove(this.body, this.hair, this.fineBody, this.fineHair); for (const x of [this.pool, this.tex, this.mats, this.finePool, this.fineTex, this.fineMats, this.pass, this.colour, this.cards, ...this.shadows, this.hairShadow, this.none, this.fineColour, this.fineCards]) x.dispose(); }
}
const KIT_M = { phone_text: 'phone_text_m', phone_call: 'phone_call_m', umbrella: 'umbrella_m' } as const, KIT_F = { phone_text: 'phone_text_f', phone_call: 'phone_call_f', umbrella: 'umbrella_f' } as const;
const hash = (s: string): number => { let h = 2166136261; for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619); return h >>> 0; };
