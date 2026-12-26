import * as THREE from 'three';
import type { GameContext } from '../core/types.ts';
import { fetchMaps, fetchPerson, type AvatarLibrary, type Maps, type PersonFiles } from './avatars.ts';
import { decodeMesh, type MeshData, type PersonInfo } from './data.ts';
import type { Agent, Sim } from './npc.ts';
import { DrawList, makeMaterials, melt, MeshPool, PeopleMesh, PeopleTextures, spaceFor, type MeshSlot, type PeopleMaterials, type Room } from './people.ts';
import type { Poses } from './poses.ts';
import type { Things } from './things.ts';

/**
 * The bodies of the crowd: which of them are on the graphics card, how they get there, and how they are drawn.
 *
 * Everybody comes as a distant body first (levels of detail 2 and 3, 50 KB).  Then there are two kinds of machine:
 *  rich: in time everybody gets a light body as well (level 1, those who are closest to the visitor first), and whoever is within a few steps their near version, with the
 *        full head and pictures twice as fine, in one of a handful of places that are handed on;
 *  else: the light body is the best there is, and it is what those few places are for.  Then all people are one draw call, and one more for each shadow map.
 */
export interface Plan {
  readonly rich: boolean; /** How many different people. */ readonly cast: number; /** Places for those who are close. */ readonly near: number;
  /** How many people before the game starts, and how many of those with their light body. */ readonly first: readonly [number, number];
}
export interface Fine { room: Room; slot: MeshSlot | null; who: Member | null; layer: number; hair: number; used: number }
export interface Member { info: PersonInfo; /** The distant body and the layer with its small picture. */ far: MeshSlot; farLayer: number; /** The light one; null until it has been loaded. */ slot: MeshSlot | null; asked: boolean; layer: number; hair: number; /** How many wear this face now. */ count: number; turn: number; fine: Fine | null; /** After a failed download: not before this second. */ wait: number }

/** Texture layers kept free for faces a part asks for. */
const SPARE = 4;
/** Texture layers of what is carried: backpack, shoulder bag with phone and umbrella, things on the lawn; people come after them. Vertices and indices of the last (p/things.bin.gz) and of the second. */
const LAYERS = [0, 1, 2] as const, OWN = LAYERS.length, ROOM = [6144 + 10500, 36864 + 40000] as const;
/** Metres within which a near version is fetched, and up to which it is used once it is there. */
const FETCH = 10, USE = 15;
/** Seconds without any download after one has failed (the loader itself tries four times), and until the same person is asked for again. */
const PAUSE = 20, LATER = 60;
/** Bytes per second that people may load after the start, and until when: new faces first, then the streets have their turn. */
const RATE = [[14, 320e3], [60, 100e3], [1e9, 240e3]];
const KIT_M = { phone_text: 'phone_text_m', phone_call: 'phone_call_m', umbrella: 'umbrella_m' } as const, KIT_F = { phone_text: 'phone_text_f', phone_call: 'phone_call_f', umbrella: 'umbrella_f' } as const;

interface Store { tex: PeopleTextures; pool: MeshPool; mats: PeopleMaterials; colour: DrawList; cards: DrawList; body: PeopleMesh; hair: PeopleMesh; /** The backpack's picture is there. */ pack: boolean; /** Shoulder bag, phone and umbrella. */ kit: MeshSlot | null }

export class Wardrobe {
  readonly members: Member[] = []; readonly stats = { triangles: 0, drawn: 0 }; /** Changes whenever somebody has arrived. */ arrivals = 0;
  private main: Store; private near: Store | null = null; private shadows: [DrawList, DrawList]; private hairShadow: DrawList; private none: DrawList; private fine: Fine[] = []; private capacity: number; private spare = SPARE;
  private uploads: (() => void)[] = []; private loading = false; private urgent = false; private coming = new Set<string>(); private pending = 0; private bytes = 0; /** Downloaded in this visit: the browser keeps it, a second time costs nothing. */ private got = new Set<string>(); private turnOf = 0; private clock = 0; private next = 0.6; private pause = 0; private todo: ('backpack' | 'kit' | 'things')[]; private closed = false; private frozen = false;
  private frustum = new THREE.Frustum(); private m = new THREE.Matrix4(); private lens = new THREE.Vector3(); private sphere = new THREE.Sphere(new THREE.Vector3(), 1.25); private drawnFrame = -1; private drawnCam: THREE.Camera | null = null; /** Where the lens and the shadow maps were when their lists were made: place and direction. */ private from = new Float64Array(18); private filled = [-9, -9, -9]; /** The near store has something to show in this frame. */ private closeUp = false;
  /** Told by the crowd: people sorted by their distance, nearest first; frames; how much the lens magnifies; metres up to which light bodies are wanted; so many different people are enough now. */
  live: readonly Agent[] = []; frame = 0; zoom = 1; reach = 0; enough = 1e9; things: Things | null = null;

  constructor(private ctx: GameContext, private lib: AvatarLibrary, private sim: Sim, private poses: Poses, readonly plan: Plan, private queue: PersonInfo[]) {
    const { renderer, quality: q } = ctx, people = lib.people, cast = queue.length, room = Math.min(cast + SPARE, people.length + 1), k = q.textureScale, sharp = Math.min(8, q.anisotropy), most = (n: 0 | 1, f: 'mesh' | 'far'): number => Math.max(...people.map((p) => p[f][n])), N = plan.near;
    const spares = (f: 'mesh' | 'far'): [number, number][] => Array.from({ length: room - cast }, () => [most(0, f), most(1, f)]), light: [number, number][] = plan.rich ? [...queue.map((p) => p.mesh), ...spares('mesh')] : Array.from({ length: N }, () => [most(0, 'mesh'), most(1, 'mesh')]), [mv, mi] = spaceFor([...light, ...queue.map((p) => p.far), ...spares('far')]);
    this.todo = plan.rich ? ['backpack', 'kit', 'things'] : ['kit', 'things']; addEventListener('online', this.online); this.capacity = OWN + light.length; const list = (triangles: number): DrawList => new DrawList(renderer, triangles), big = plan.near > 6 ? 2 : plan.rich ? 1 : 0.4;
    this.main = this.store({ color: 512, normal: 256, data: 256, hair: 256, layers: this.capacity + Math.ceil(room / 4), hairLayers: light.length, anisotropy: sharp }, new MeshPool(renderer, mv + ROOM[0], mi + ROOM[1]), list(90e3 * big), list(20e3 * big), 'crowd');
    this.shadows = [list(60e3 * big), list(60e3 * big)]; this.hairShadow = list(8e3 * big); this.none = list(1);
    if (plan.rich) this.near = this.store({ color: 1024 * k, normal: 512 * k, data: 512 * k, hair: 512 * k, layers: N + OWN, hairLayers: N, anisotropy: sharp }, new MeshPool(renderer, N * (lib.near[0] + 512) + ROOM[0], N * (lib.near[1] + 1024) + ROOM[1], N, lib.near[2]), list(14e3 * N), list(5e3 * N), 'crowd-near');
    const S = this.near ?? this.main; for (let i = 0; i < N; i++) { const r = S.pool.reserve(...((plan.rich ? lib.near : [most(0, 'mesh'), most(1, 'mesh')]).slice(0, 2) as [number, number])); if (r && !i && plan.rich) S.pool.faces(r); if (r) this.fine.push({ room: r, slot: null, who: null, layer: i + OWN, hair: i, used: -1e9 }); }
    const { body, hair } = this.main, near = (c: THREE.Camera): boolean => (c as THREE.OrthographicCamera).right < 20;   // light versions cast the shadows of everybody
    body.castShadow = hair.castShadow = true; body.onBeforeShadow = (_r, _o, _c, s) => body.use(this.fillShadow(s, near(s) ? 0 : 1)); hair.onBeforeShadow = (_r, _o, _c, s) => hair.use(near(s) ? this.fillHairShadow(s) : this.none);
    for (const s of [this.main, this.near]) if (s) { s.body.onBeforeRender = (_r, _s, c) => { this.fill(c); s.body.use(s.colour); }; s.hair.onBeforeRender = (_r, _s, c) => { this.fill(c); s.hair.use(s.cards); }; }
  }
  private store(o: ConstructorParameters<typeof PeopleTextures>[2], pool: MeshPool, colour: DrawList, cards: DrawList, name: string): Store {
    const { lib } = this, tex = new PeopleTextures(this.ctx.renderer, lib.transcoder, o), mats = makeMaterials(lib.transcoder, tex, pool, this.poses.texture, lib.style), body = new PeopleMesh(pool, mats.opaque, mats.opaqueDepth, colour), hair = new PeopleMesh(pool, mats.cards, mats.cardsDepth, cards);
    body.name = name; hair.name = `${name}-hair`; hair.renderOrder = 1; for (const m of [body, hair]) { m.receiveShadow = true; m.matrixAutoUpdate = false; } lib.styled.add(mats); return { tex, pool, mats, colour, cards, body, hair, pack: false, kit: null };
  }
  private get stores(): Store[] { return this.near ? [this.main, this.near] : [this.main]; }
  /** Strands have a mesh of their own only where they are not drawn together with everything else. */
  arrange(): void { this.drawnFrame = -1; for (const s of this.stores) { this.ctx.scene.add(s.body); if (this.lib.style.merged) s.hair.removeFromParent(); else this.ctx.scene.add(s.hair); } }
  dispose(): void {
    this.closed = true; removeEventListener('online', this.online); for (const s of this.stores) { s.body.removeFromParent(); s.hair.removeFromParent(); this.lib.styled.delete(s.mats); for (const x of [s.tex, s.pool, s.mats, s.colour, s.cards]) x.dispose(); } for (const x of [...this.shadows, this.hairShadow, this.none]) x.dispose();
  }

  // ---- loading ------------------------------------------------------------------------------------------------------------------------------
  /** Behind the start page: the first people and the backpack. Whoever does not come is asked again later; it only fails when nobody comes. `all`: that many, whatever the plan says; `most`: not more, because the others cannot be had now. */
  async open(all = 0, most = 1e9): Promise<void> {
    const { assets } = this.ctx, tc = this.lib.transcoder, [n, l] = this.plan.first, first = this.queue.splice(0, Math.min(most, Math.max(n, all))), run = (): void => { while (this.uploads.length) this.uploads.shift()!(); };
    const bag = fetchMaps(assets, tc, 'backpack', '.far').then((b) => { this.put(this.main.tex, LAYERS[0], -1, b); this.main.pack = true; }, (e) => { if (!this.near) this.todo.unshift('backpack'); this.failed('backpack', e); });
    const light = this.plan.rich && !all ? first.slice(0, l).map((p) => fetchPerson(assets, tc, p, '').catch(() => null)) : []; await Promise.all([bag, ...first.map((p) => this.fetch(p))]); run(); if (!this.members.length) throw new Error('people: nobody could be loaded');
    for (const f of await Promise.all(light)) { const m = f && this.members.find((q) => q.info === f.info); if (m) this.lighten(m, f); } run(); this.arrange();
  }
  /** Same people in the same order: the crowd can change over in one step. */
  static async again(old: Wardrobe, plan: Plan, queue: PersonInfo[]): Promise<Wardrobe> {
    old.frozen = true; while (old.loading || old.uploads.length) await new Promise((r) => setTimeout(r, 50)); const have = old.members.map((m) => m.info), w = new Wardrobe(old.ctx, old.lib, old.sim, old.poses, plan, [...have, ...queue.filter((p) => !have.includes(p))].slice(0, Math.max(plan.cast, have.length)));
    try { w.things = old.things; await w.open(have.length); const at = new Map(w.members.map((m) => [m.info, m])), l = old.members.map((m) => { const n = at.get(m.info); if (!n) throw new Error(`${m.info.id} is missing`); n.count = m.count; n.turn = m.turn; return n; }); w.members.splice(0, 1e9, ...l); return w; } catch (e) { old.frozen = false; w.dispose(); throw e; }
  }
  private failed(what: string, e: unknown): void { this.pause = this.clock + PAUSE; console.warn(`people: ${what}`, e); }
  private online = (): void => { this.pause = 0; for (const m of this.members) m.wait = 0; };
  get left(): number { return this.queue.length; }
  /** Those who fit the weather come first. */
  sort(fits: (p: PersonInfo) => number): void { this.queue.sort((a, b) => +(fits(b) > 0) - +(fits(a) > 0)); }
  /** Make sure a face will be there, before those still waiting to be loaded. */
  want(p: PersonInfo): void { if (this.coming.has(p.id)) return; const i = this.queue.indexOf(p); if (i >= 0) this.queue.splice(i, 1); else if (this.spare > 0) this.spare--; else if (this.queue.length) this.queue.pop(); else return; this.queue.unshift(p); this.urgent = true; }
  private async fetch(info: PersonInfo): Promise<void> { this.coming.add(info.id); try { this.enrol(await fetchPerson(this.ctx.assets, this.lib.transcoder, info, '.far')); } catch (e) { this.coming.delete(info.id); this.queue.push(info); this.failed(info.id, e); } }
  /** Somebody new: there as soon as their distant body is on the graphics card. */
  private enrol(f: PersonFiles): void {
    const info = f.info, i = this.members.length + this.pending++, farLayer = this.capacity + (i >> 2), q = i & 3, T = this.main.tex; this.uploads.push(() => { T.color.set(farLayer, f.color, q); T.normal.set(farLayer, f.normal, q); T.data.set(farLayer, f.data, q); });
    this.mesh(f.mesh, q, (far) => { this.pending--; if (!far) return; this.members.push({ info, far, farLayer, slot: null, asked: !this.plan.rich, layer: i + OWN, hair: i, count: 0, turn: Math.floor(Math.random() * 8), fine: null, wait: 0 }); this.arrivals++; });
  }
  /** Room for a mesh and the mesh itself, spread over a few frames. */
  private mesh(m: MeshData, quarter: number, then: (s: MeshSlot | null) => void, pool = this.main.pool): void { this.uploads.push(() => { const r = pool.reserve(m.vertices, m.index.length), f = r && pool.fill(r, m, quarter); if (!f) { console.warn('people: mesh pool is full'); then(null); return; } this.uploads.unshift(...f.steps, () => then(f.slot)); }); }
  /** What is carried and what lies about, soon after the start: the backpack for those who stand close, then phones, umbrellas and shoulder bags, then blankets, books and bags that have been put down. */
  private async belongings(id: 'backpack' | 'kit' | 'things'): Promise<void> {
    const { near, main } = this, f = await fetchMaps(this.ctx.assets, this.lib.transcoder, id, near ? '' : '.far'), k = LAYERS[id === 'backpack' ? 0 : id === 'kit' ? 1 : 2];
    if (id === 'backpack') { for (const s of this.stores) if (!s.pack) { this.put(s.tex, k, -1, f); this.uploads.push(() => { s.pack = true; }); } return; } const m = await decodeMesh(f.file); for (const s of this.stores) this.put(s.tex, k, -1, f);
    if (near) this.mesh(m, 0, (s) => { if (id === 'kit') near.kit = s; else if (this.things) this.things.fine = s; }, near.pool); this.mesh(m, 0, (s) => { if (id === 'kit') main.kit = s; else this.things?.begin(s); });
  }
  /** The body for some metres away. */
  private lighten(m: Member, f: PersonFiles): void { m.asked = true; this.put(this.main.tex, m.layer, f.hair ? m.hair : -1, f); this.mesh(f.mesh, 0, (s) => { m.slot = s; }); }
  /** One download at a time after the start, and never faster than the budget allows: a face that a part asks for, somebody the visitor talks to or stands with, light bodies for those who are close or soon will be; then near versions, new faces and the other light bodies in turn. */
  private rest = 0;
  stream(dt: number): void {
    if (this.closed) return; this.clock += dt; if (this.uploads.length) { this.uploads.shift()!(); return; } if (this.loading || this.frozen || this.clock < this.pause || (this.clock < 0.2 && !this.urgent) || ((this.rest -= dt) > 0 && !this.urgent)) return; let may = 0; for (let i = 0, t = 0; i < RATE.length && this.clock > t; t = RATE[i++][0]) may += (Math.min(this.clock, RATE[i][0]) - t) * RATE[i][1];
    const open = may > this.bytes, c = this.close(), pale = this.pale(), soon = pale && pale.far < this.reach * 1.4 ? this.members[pale.who] : null; let n = -1;
    if (this.urgent && this.queue.length) n = 1; else if (c?.held) n = 0; else if (soon) n = 2; else if (open) for (let k = 0; k < 3 && n < 0; k++) { const j = this.turnOf++ % 3; if (j === 0 ? c !== null : j === 1 ? this.queue.length > 0 && this.members.length < this.enough : pale !== null) n = j; }
    if (this.todo.length && !c?.held && !this.urgent && this.clock > this.next) { this.loading = true; void this.belongings(this.todo[0]).then(() => { this.todo.shift(); this.next = this.clock + 0.4; }, (e) => this.failed(this.todo[0], e)).finally(() => { this.loading = false; }); return; }
    if (n < 0) { this.rest = 0.1; /* nothing to do: asking ten times a second is enough */ return; } this.loading = true; const who = n === 0 ? c!.member.info : n === 1 ? this.queue.shift()! : this.members[pale!.who].info; if (n === 1) this.urgent = false; const file = who.id + (n === 1 ? '.far' : n === 0 && this.plan.rich ? '.near' : ''); if (!this.got.has(file)) { this.got.add(file); this.bytes += n === 1 ? who.farBytes : n === 0 && this.plan.rich ? who.nearBytes : who.bytes; }
    (n === 0 ? this.refine(c!.member, c!.into) : n === 1 ? this.fetch(who) : this.light(this.members[pale!.who])).catch((e) => { const m = this.members.find((q) => q.info === who); if (m) m.wait = this.clock + LATER; this.failed(who.id, e); }).finally(() => { this.loading = false; });
  }
  /** The nearest one of whom there is only a distant body. */
  private pale(): Agent | null { if (this.plan.rich) for (const a of this.live) { if (!a.dressed) continue; const m = this.members[a.who]; if (!m.asked && this.clock >= m.wait) return a; } return null; }
  private async light(m: Member): Promise<void> { this.lighten(m, await fetchPerson(this.ctx.assets, this.lib.transcoder, m.info, '')); }
  private closest: { member: Member; into: Fine; held: boolean } | null = null;
  /** Who deserves a finer version now, and which place can be handed on: an empty one or the one nobody has needed for longest. */
  private close(): { member: Member; into: Fine; held: boolean } | null {
    let who: Member | null = null, held = false; const fetch = this.plan.rich ? FETCH : this.reach * 1.5, use = this.plan.rich ? USE : this.reach * 1.8;
    for (const a of this.live) { if (a.far > use) break; if (!a.dressed || (a.carried && a.far > 5)) continue; const m = this.members[a.who]; if (m.fine) { m.fine.used = this.clock; continue; } if (!who && this.clock >= m.wait && (a.far < fetch || a.held) && (a.unseen < 0.3 || a.far < 3)) { who = m; held = a.held || a.part !== null || (a.far < 3 && a.speed < 0.2 && a.unseen < 0.3); } }
    if (!who || !this.fine.length) return null; let into = this.fine[0]; for (const f of this.fine) if (f.used < into.used) into = f; if (into.who && this.clock - into.used < 1.5) return null; const c = (this.closest ??= { member: who, into, held }); c.member = who; c.into = into; c.held = held; return c;
  }
  private async refine(m: Member, f: Fine): Promise<void> {
    if (f.who) f.who.fine = null; f.who = m; f.used = this.clock; f.slot = null; const S = this.near ?? this.main;
    try { const p = await fetchPerson(this.ctx.assets, this.lib.transcoder, m.info, this.plan.rich ? '.near' : ''); this.put(S.tex, f.layer, p.hair ? f.hair : -1, p); const q = S.pool.fill(f.room, p.mesh); if (q) this.uploads.push(...q.steps, () => { f.slot = q.slot; if (f.who === m) m.fine = f; }); } catch (e) { f.who = null; f.used = -1e9; throw e; }
  }
  private put(t: PeopleTextures, layer: number, hair: number, m: Maps): void { this.uploads.push(() => t.color.set(layer, m.color), () => { t.normal.set(layer, m.normal); t.data.set(layer, m.data); if (hair >= 0 && m.hair) t.hair.set(hair, m.hair); }); }

  // ---- drawing ------------------------------------------------------------------------------------------------------------------------------
  /** The best level somebody has. */
  best(m: Member): number { return m.fine?.slot ? (this.plan.rich ? 0 : 1) : m.slot ? 1 : 2; }
  /** Once a frame, when it is known who stands where: draw calls that would be empty are left out. */
  ready(): void {
    const near = this.near, one = this.lib.style.merged; let close = this.things?.near ?? false, hair = false, closeHair = false, tress = false; for (const a of this.live) { if (a.far > USE + 5 && a.lod > 1) break; if (!a.dressed) continue; const m = this.members[a.who]; if (a.lod < 2 && a.unseen <= 0) { if (near && m.fine?.slot) { close = true; closeHair ||= m.info.hair; } else hair ||= m.info.hair; } if (a.dist < 4.5 && m.info.hair) tress = true; }
    if (this.closeUp !== close) { this.closeUp = close; this.drawnFrame = -1; } if (near) { near.body.visible = close; near.hair.visible = closeHair && !one; } this.main.hair.visible = (hair || tress) && !one; this.main.hair.castShadow = tress; this.main.body.visible = this.live.length > 0;
  }
  /** Lists are good for two frames, those for the picture and those for the shadows in turn, unless the lens has jumped. `i`: 0 the picture, 1 and 2 the shadow maps. */
  private keeps(c: THREE.Camera, i: number): boolean {
    const e = c.matrixWorld.elements, q = this.from, o = i * 6, age = this.frame - this.filled[i]; if (age < 2 && (age < 1 || ((this.frame + i) & 1) === 1) && this.drawnFrame >= 0 && (e[12] - q[o]) ** 2 + (e[13] - q[o + 1]) ** 2 + (e[14] - q[o + 2]) ** 2 < 0.25 && e[8] * q[o + 3] + e[9] * q[o + 4] + e[10] * q[o + 5] > 0.985) return true;
    this.filled[i] = this.frame; for (let k = 0; k < 3; k++) { q[o + k] = e[12 + k]; q[o + 3 + k] = e[8 + k]; } return false;
  }
  private look(c: THREE.Camera): void { this.m.multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse); this.frustum.setFromProjectionMatrix(this.m); }
  private sees(a: Agent): boolean { this.sphere.center.set(a.x, a.y + 0.95 * a.scale, a.z); return this.frustum.intersectsSphere(this.sphere); }
  /** Body, bag and whatever is in the hand; `f`: from their near version, which holds levels 0 and 1; the light body is level 1, the distant one 2 and 3. */
  private push(l: DrawList, a: Agent, lod: number, f: Fine | null = null, gone = 1 - a.shade): void {
    const m = this.members[a.who], light = !f && lod < 2 ? m.slot : null, s = f ? f.slot! : light ?? m.far, i = Math.min(s.lods.length - 1, f && this.plan.rich ? lod : f || light ? 0 : Math.max(0, lod - 2)), S = f && this.near ? this.near : this.main; l.push(s.lods[i].opaque, a.row, f ? f.layer : light ? m.layer : m.farLayer, gone);
    if (a.bag && a.far < 90 && a.mode !== 'sit' && a.mode !== 'lawn' && !a.chair && (a.bag === 'backpack' ? S.pack : S.kit)) { const b = s.parts[a.bag]; if (b) l.push(b[Math.min(i, b.length - 1)].opaque, a.row, a.bag === 'backpack' ? LAYERS[0] : LAYERS[1], gone); }
    const p = this.sim.prop(a); if (p && S.kit) { const k = S.kit.parts[a.gender === 'm' ? KIT_M[p] : KIT_F[p]]; if (k) l.push(k[lod].opaque, a.row, LAYERS[1], gone); }
  }
  /** 0 … 1: how much of somebody is missing, because they come or go, or because they stand right at the lens and would fill the picture; those on the seats around the visitor only when he would look out of their heads. */
  private gone(a: Agent, eye: THREE.Vector3): number { if (a.far > 3) return 1 - a.shade; const top = a.y + (a.mode === 'sit' || a.chair ? 1.35 : a.mode === 'lawn' ? 0.8 : 1.75) * a.scale; return Math.max(1 - a.shade, melt(Math.hypot(a.x - eye.x, a.z - eye.z, Math.max(0, eye.y - top, a.y - eye.y)) + (a.carried ? 0.42 : 0))); }
  private fill(c: THREE.Camera): void {
    if (this.drawnCam === c && (this.drawnFrame === this.frame || this.keeps(c, 0))) return; this.drawnFrame = this.frame; this.drawnCam = c; this.look(c); const one = this.lib.style.merged, A = this.main, B = this.near ?? A, eye = this.lens.setFromMatrixPosition(c.matrixWorld), far = Math.min(420, 0.56 * this.ctx.renderer.domElement.height); let n = 0; for (const s of this.stores) { s.colour.reset(); s.cards.reset(); }
    for (const a of this.sim.here) {   // always in the same order
      if (!a.alive || !a.dressed || a.far > far || !this.sees(a)) continue; const gone = this.gone(a, eye); if (gone > 0.98) continue; n++; const m = this.members[a.who], f = a.lod < 2 && m.fine?.slot && (this.closeUp || !this.near) ? m.fine : null, S = f ? B : A; this.push(S.colour, a, a.lod, f, gone); if (!m.info.hair || a.lod > 1) continue;
      const s = f ? f.slot! : m.slot; if (!s) continue; const r = s.lods[f && this.plan.rich ? a.lod : 0].cards, layer = f ? f.hair : m.hair; if (one) S.colour.cards(r, a.row, layer, gone); else S.cards.push(r, a.row, layer, gone);
    }
    this.things?.draw(A.colour, this.closeUp && this.near ? B.colour : null, this.frustum, eye, this.zoom, LAYERS); let t = 0; for (const s of this.stores) { s.colour.commit(); if (!one) s.cards.commit(); t += s.colour.triangles + s.cards.triangles; } this.stats.drawn = n; this.stats.triangles = t;
  }
  /** Shadows need far less detail than faces, and the cheapest bodies do for shadows that the finer cascade already covers. */
  private fillShadow(c: THREE.Camera, cascade: 0 | 1): DrawList {
    const l = this.shadows[cascade], q = this.ctx.quality.shadows, rich = q.mapSize > 1024, poor = !this.plan.rich, { style } = this.lib; if (this.keeps(c, cascade + 1)) return l; this.look(c); l.reset();
    for (const a of this.sim.here) {
      if (!a.alive || !a.dressed || a.shade <= 0.5 || (a.carried && (cascade || a.dist > 6)) || !this.sees(a)) continue; this.push(l, a, cascade === 0 ? (poor ? (a.dist < 4 ? 2 : 3) : a.dist < (rich ? 12 : 4.5) ? 1 : 2) : !poor && a.dist > 8 && a.dist < (rich ? 40 : 18) ? 2 : 3);
      if (style.merged && style.tress && cascade === 0 && a.dist < 4.5) { const m = this.members[a.who]; if (m.info.hair && m.slot) l.cards(m.slot.lods[0].cards, a.row, m.hair); }
    }
    const p = this.ctx.player.position; this.things?.cast(l, this.frustum, p.x, p.z, cascade === 0 ? 26 : 45, cascade === 0 && !poor ? 2 : 3, LAYERS); l.commit(); return l;
  }
  private fillHairShadow(c: THREE.Camera): DrawList {
    const l = this.hairShadow; this.look(c); l.reset(); for (const a of this.sim.here) { if (!a.alive || !a.dressed || a.dist > 4.5) continue; const m = this.members[a.who]; if (m.info.hair && m.slot && this.sees(a)) l.push(m.slot.lods[0].cards, a.row, m.hair); } l.commit(); return l;
  }
}
