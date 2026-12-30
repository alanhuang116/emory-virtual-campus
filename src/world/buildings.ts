import * as THREE from 'three';
import type { GameContext, GameSystem, QualitySettings, QualityTier } from '../core/types.ts';
import { CAST, LAMP, LAYER_SHADOW_PROXY, LAYER_SHADOW_ROOFS } from '../render/globals.ts';
import type { PageData } from './buildings/decode.ts';
import { Echo, Planes, RangeMesh, Shade } from './buildings/draw.ts';
import { createBuildingMaterial, LONG, type BuildingMaterials, type Long, type Longs, type Veil, type Wanted } from './buildings/material.ts';

/** index.json, written by tools/buildings/pack/pack.mjs. */
interface Index {
  /** name, level (0 near, 1 mid, 2 far, 3 shadow), bytes, vertices, indices, box, 1 if there is water where others have glass */ files: [string, number, number, number, number, ...number[]][];
  /** box, then nothing or a solid box inside: centre x, z, half sizes, angle, bottom, top */ buildings: number[][];
  /** file, building, first index; number of indices with plain materials, with patterns of their own (isSpecial() in table.ts), of glass; box if the level has several pieces */ chunks: number[][];
  /** Glass one can see through: name of the file, bytes, vertices, indices, box; for every building that has some: its number, first index, number of indices, box. */ panes?: [string, number, number, number, number[], number[][]];
}
const NEAR = 0, MID = 1, FAR = 2, SHADOW = 3, PANES = 4, FADE = 0.5, SLOTS = 2;
/** No files of its own: the far level of a stand-in (a building without a model) close to the visitor, drawn by the program that gives its windows depth and rooms. */
const HOUSE = 5, own = (l: number): number => (l === HOUSE ? FAR : l);
/** The test pages show the finished look from the first picture on; the campus itself begins with the short program. */
const PATIENT = /\/dev\//.test(location.pathname);
/**
 * What a class of device gets. near, mid: metres to which the two finer levels reach at a field of view of 55°, house: to which the windows of stand-ins have depth. short: one short program draws
 * everything (buildings/simple.glsl.ts), and the houses of the town around are only fetched where they can be seen.
 */
interface Plan { near: number; mid: number; house: number; short: boolean }
const PLANS: Record<QualityTier, Plan> = { mini: { near: 12, mid: 75, house: 0, short: true }, low: { near: 28, mid: 110, house: 0, short: true }, medium: { near: 80, mid: 250, house: 70, short: false }, high: { near: 96, mid: 320, house: 130, short: false }, ultra: { near: 144, mid: 480, house: 260, short: false } };

/** What draws one file: plain materials, patterned ones if there are any, glass (or the water of a fountain). whole: the first one draws all of it. */
/** The meshes of one file. whole: `plain` draws everything. cheap: stand-ins, by the short program; house: those of them that are near. */
interface Trio { plain: RangeMesh; special: RangeMesh | null; glass: RangeMesh | null; cheap: RangeMesh | null; house: RangeMesh | null; whole: boolean }
/** A long program that takes over from the short one: how far it has come, what is laid over the picture meanwhile. */
interface Shift { k: Long; t: number; over: Echo[]; end: () => void }
/** Make box a (at o) so large that it holds box b (at q). */
const grow = (a: Float32Array | number[], o: number, b: ArrayLike<number>, q: number): void => { for (let k = 0; k < 3; k++) { a[o + k] = Math.min(a[o + k], b[q + k]); a[o + k + 3] = Math.max(a[o + k + 3], b[q + k + 3]); } };
const PARTS = ['plain', 'special', 'glass', 'cheap', 'house'] as const;
const each = (t: Trio | null, f: (m: RangeMesh, part: (typeof PARTS)[number]) => void): void => { if (t) for (const k of PARTS) { const m = t[k]; if (m) f(m, k); } };

/** One file: one set of buffers, drawn by one mesh for each program it needs, plus as many for each change of detail it takes part in. */
class Page {
  state: 'none' | 'loading' | 'ready' = 'none'; geometry: THREE.BufferGeometry | null = null; main: Trio | null = null; idle = 0; special = false; glass = false; /** Are there stand-ins in it? */ stands = false;
  /** After a failure: number of tries, time of the next one (ms). */ tried = 0; next = 0;
  /** Only for the houses around the campus: boxes of small groups of them. */ groups: Float32Array | null = null;
  /** What this file gives to the changes of detail that are running, by slot. */ fades: (Trio | null)[] = [null, null];
  constructor(readonly name: string, readonly level: number, readonly vertices: number, readonly indices: number, readonly box: number[], public c0: number, public c1: number, /** The third part is water, not glass. */ readonly water = false) {}
}

/**
 * Draws every building. Three levels of detail per building, chosen by distance and field of view. Where the level changes, the new one appears over the old one and then what is left of the old one goes:
 * both by blending, which needs no programs of its own.
 * Each file is two or three draw calls, whatever number of buildings is visible (WEBGL_multi_draw). Rear sides and buildings behind
 * others are skipped with the help of solid boxes inside the buildings. Near files are streamed as one walks. Far shadows come from simple proxies.
 */
export class BuildingSystem implements GameSystem {
  readonly name = 'buildings'; readonly group = new THREE.Group(); materials!: BuildingMaterials; private ctx!: GameContext; private pages: Page[] = [];
  private n = 0; private box!: Float32Array; private occ: (Float32Array | null)[] = []; private chunk!: Int32Array; private cbox!: Float32Array; private cpage!: Int32Array; /** Building of each chunk, next chunk in the same file or -1. */ private cof!: Int32Array; private cnext!: Int32Array;
  /** Per building: chunks of each level [first, end) and the level shown; slot of a running fade or -1, and the level it comes from. */
  private from!: Int32Array; private to!: Int32Array; private lod!: Uint8Array; private slot!: Int8Array; private old!: Uint8Array; private dist!: Float32Array; /** 1: a stand-in. */ private stand!: Uint8Array;
  /** Panes without a room behind them: one file for the whole campus. */ private panes: Page | null = null; private sheets: number[][] = [];
  /** Groups of 24 neighbouring buildings. */ private cl!: Float32Array; private clusters = 0;
  /** Changes of detail: how far (-1 = none, below 0.5 the new level appears, then the old one goes), what is laid over the picture, the buildings. */ private fade: { t: number; veil: Veil; list: number[] }[] = []; private wish: number[] = [];
  /** The program for water: 0 not asked for, 1 being made, 2 finished; made when the first fountain is near. */ private flow = 0;
  /** Unpacks files; goes when there has been nothing to do for a while. */ private worker: Worker | null = null; private rest = 0; private jobs = new Map<number, (d: PageData | null) => void>(); private job = 0; private busy = 0; private arrived: { p: Page; d: PageData }[] = [];
  private planes = new Planes(); private shades = Array.from({ length: 6 }, () => new Shade()); private shaded = 0; private seen!: Int32Array; private order!: Int32Array; private bucket = new Int32Array(257);
  private stampFrame = -1; private stampCam: THREE.Camera | null = null; private stampShadow = false; private plan = PLANS.medium; /** Does the short program draw everything? During a change of the class of device it may differ from the plan for a moment. */ private short = false; private near = 60; private mid = 200;
  /** Long programs that are in use. The others are made one after the other once the visitor is on the campus; until then the short one stands in for them. */ private done = new Set<Long>(); private making = 0; /** There is a stand-in near by. */ private wanted = false; private shift: Shift | null = null; private cross!: Veil;
  /** Seconds in which the visitor has neither walked nor looked around; a page in front of the campus counts as well. */ private still = 0; private look = new THREE.Vector3(); private covered = true; /** Who waits for such a moment, for how long, and for how long at most. */ private gate: (() => void) | null = null; private waited = 0; private patience = 45;
  private hour = -1; private age = 0; /** The visitor walks. */ private begun = false; private fine = true; /** Counts changes of the settings: they make new programs necessary. */ private quality = 0; private eye = new THREE.Vector3(); private frame = 0;
  /** Counters of the last view, for the performance page. */ readonly stats = { buildings: 0, hidden: 0, chunks: 0, loaded: 0 };
  /** Folder of the packed files, relative to public/assets. `occlusion: false` draws hidden sides too, for tests. */
  constructor(private dir = 'buildings/', readonly options: { occlusion: boolean; /** Overrides the plan of the class of device, for tests. */ plan?: Partial<Plan> } = { occlusion: true }) {
    const s = import.meta.env.DEV && new URLSearchParams(location.search).get('bplan')?.split(',').map(Number); if (s) options.plan = { near: s[0], mid: s[1], short: s[2] === 1 };   // ?bplan=near,mid,short
  }

  async init(ctx: GameContext): Promise<void> {
    this.ctx = ctx; this.group.name = 'buildings'; this.setQuality(ctx.quality); this.short = this.plan.short; this.done = this.early(ctx.quality, false); ctx.scene.add(this.group); const multi = ctx.renderer.extensions.has('WEBGL_multi_draw'); RangeMesh.most = multi ? 1e9 : 6; RangeMesh.gap = multi ? 300 : 3000;
    ctx.events.on('ui:mode', (e) => { if (e.mode === 'play') this.begun = true; this.covered = e.mode !== 'play' && e.mode !== 'photo'; });
    const list = () => ctx.assets.json<Index>(`${this.dir}index.json`), [materials, index] = await Promise.all([createBuildingMaterial(ctx.assets, this.first(ctx.quality), ctx.renderer), list().catch((e) => { console.error('buildings:', e); return null; })]);
    this.materials = materials; this.cross = materials.veil(); for (let s = 0; s < SLOTS; s++) this.fade.push({ t: -1, veil: materials.veil(), list: [] });
    if (index) await this.open(index); else void (async () => { for (const s of [5, 15, 45, 90]) { await new Promise((r) => setTimeout(r, s * 1000)); try { await this.open(await list()); return; } catch { /* no connection: once more */ } } })();
  }
  private first(q: QualitySettings): Wanted { return { anisotropy: q.anisotropy, tier: q.tier, lean: !this.plan.short && !this.done.size }; }
  /** Firefox makes programs one at a time, and everything waits for them, a second and more for each of the long ones. */
  private get single(): boolean { return !this.ctx.renderer.extensions.has('KHR_parallel_shader_compile'); }
  /** The long programs that are there before the first picture. Firefox gets them with the finer qualities, and with any other that the visitor chooses while he is on the campus: he waits for that anyway. */
  private early(q: QualitySettings, chosen: boolean): Set<Long> { return new Set(this.plan.short ? [] : PATIENT ? LONG : this.single && (chosen || q.tier === 'high' || q.tier === 'ultra') ? LONG.slice(0, 4) : []); }
  /** First the campus from afar and the shadows, then what stands around the visitor. The town around, everything else and the full-size textures follow while the game runs. */
  private async open(index: Index): Promise<void> {
    this.read(index); const at = this.ctx.player.position, first = this.pages.filter((p) => (p.level === SHADOW || p.level === PANES ? true : p.level === FAR ? !p.groups && !(import.meta.env.PROD && p.name === 'far_rim' && Math.hypot(at.x, at.z - 30) < 200) : this.reach(p, at.x, at.y + 1.6, at.z) < (p.level === MID ? Math.min(200, this.plan.mid) : Math.min(60, this.plan.near)))); first.sort((a, b) => b.level - a.level); await Promise.all(first.map((p) => this.load(p)));
    while (this.arrived.length) this.build(this.arrived.shift()!); this.choose(at.x, at.y + 1.6, at.z, true);
  }
  /** Behind the start page, side by side with all others: on a phone every program made later stops the picture for a moment. What fades runs the programs of the rest, but three.js wants to meet it. */
  compile(): void {
    const g = this.pages.find((p) => p.geometry)?.geometry; if (!g) return; const { renderer, camera, scene } = this.ctx, s = new THREE.Scene(), at = this.ctx.player.position;
    const add = (m: THREE.Material) => { const r = new RangeMesh(g, m, 1, 2, () => {}); r.receiveShadow = true; s.add(r); }; if (this.panes) add(this.materials.clear); for (const veil of this.short ? this.fade.map((f) => f.veil) : [...this.fade.map((f) => f.veil), this.cross]) { add(veil.simple); if (!this.short) for (const k of this.done) add(veil[k]); }
    if (!this.short && !this.flow && this.pages.some((p) => p.water && this.reach(p, at.x, at.y, at.z) < 250)) { add(this.materials.water); this.flow = 2; } renderer.compile(s, camera, scene);
  }
  private async makeWater(g: THREE.BufferGeometry): Promise<void> { this.flow = 1; const at = this.quality; try { await this.prepareAll(g, [this.materials.water]); } catch (e) { console.warn('buildings: water', e); } this.flow = at === this.quality ? 2 : 0; }
  /** Make programs without holding up the game. */
  private async prepareAll(g: THREE.BufferGeometry, materials: THREE.Material[]): Promise<void> {
    const { renderer, camera, scene } = this.ctx, s = new THREE.Scene(), rt = new THREE.WebGLRenderTarget(4, 4), was = renderer.getRenderTarget(); for (const m of materials) { m.needsUpdate = true; const r = new RangeMesh(g, m, 1, 2, () => {}); r.receiveShadow = true; s.add(r); }
    renderer.setRenderTarget(rt); const done = renderer.compileAsync(s, camera, scene); renderer.setRenderTarget(was); rt.dispose(); await done;   // for a picture in linear light, as the game's
  }
  setQuality(q: QualitySettings): void {
    this.plan = { ...PLANS[q.tier], ...this.options.plan }; this.fine = q.textureScale >= 1 && !this.plan.short; this.quality++; this.gate?.(); this.gate = null; if (this.flow === 2) this.flow = 0; if (this.materials) void this.change(q);
  }
  /** Another class of device was chosen while the game runs. First the textures and programs it needs, then all files change to them at once. */
  private async change(q: QualitySettings): Promise<void> {
    const at = this.quality, short = this.plan.short, m = this.materials; this.shift?.end(); m.sharpen(this.ctx.renderer, q.anisotropy); if (short === this.short) { await m.fetch(this.first(q)); return; }
    this.wanted = false; if (!short) this.done = this.early(q, this.handed); await m.fetch(this.first(q)); if (at !== this.quality) return;
    const g = this.pages.find((p) => p.geometry)?.geometry; if (g) try { await this.prepareAll(g, [m.simple, ...(short ? [] : [...this.done].map((k) => m[k]))]); } catch (e) { console.warn('buildings:', e); } if (at !== this.quality) return;
    this.short = short; for (const s of this.fade) s.t = s.t < 0 ? -1 : 1; this.fades(0); for (let b = 0; b < this.n; b++) this.lod[b] = own(this.lod[b]); for (const p of this.pages) if (p.geometry) { for (const t of [p.main, ...p.fades]) each(t, (o) => this.group.remove(o)); p.fades = [null, null]; this.dress(p); } this.stampFrame = -1; CAST.still++; if (short) void m.trim(q);
  }

  // ------------------------------------------------------------------------------------------------ the long programs
  /** Has the visitor got the campus? What is made before that keeps him waiting. */
  private get handed(): boolean { return this.begun || performance.getEntriesByName('campus: ready').length > 0; }
  /** Makes the long programs one after the other and lets each take over from the short one. */
  private async ripen(): Promise<void> {
    const at = this.quality, m = this.materials; this.making = 1;
    try {
      await m.fetch(this.ctx.quality);
      for (const k of LONG) {
        if (this.done.has(k) || (k === 'house' && !this.wanted)) continue; const g = this.pages.find((p) => p.geometry)?.geometry; if (at !== this.quality || !g) break;
        await this.prepareAll(g, [m[k], this.cross[k], ...this.fade.map((f) => f.veil[k])]); if (at !== this.quality) break; await this.calm(); if (at !== this.quality) break; await this.take(k); if (at !== this.quality) break;
      } this.making = 0;
    } catch (e) { console.warn('buildings:', e); setTimeout(() => { this.making = 0; }, 20e3); }
  }
  /**
   * The first picture drawn with a program takes the graphics card 50 to 250 ms, and nobody can cut that in pieces. So it waits until the visitor stands and looks: then nothing moves that could stop.
   * Whoever never stands gets one program after 45 seconds and then one every ten.
   */
  private calm(): Promise<void> { this.gate?.(); this.waited = 0; return new Promise((ok) => { this.gate = ok; }); }
  private feel(dt: number): void {
    const e = this.ctx.camera.matrixWorld.elements, l = this.look, turned = Math.abs(e[8] - l.x) + Math.abs(e[9] - l.y) + Math.abs(e[10] - l.z); l.set(e[8], e[9], e[10]); this.still = this.covered || (turned < 0.08 * dt && this.ctx.player.velocity.lengthSq() < 0.01) ? this.still + dt : 0;
    if (!this.gate) return; const late = (this.waited += dt) > this.patience; if (this.still < 0.3 && !late) return; this.patience = late ? 10 : 45; this.still = 0; const go = this.gate; this.gate = null; go();
  }
  /** Which program draws this part of a file, once all are made? */
  private kind(p: Page, part: (typeof PARTS)[number]): Long | null { return p.level >= SHADOW ? null : part === 'plain' ? (p.level === NEAR ? 'near' : 'far') : part === 'glass' ? (p.water ? null : 'glass') : part === 'cheap' ? null : part; }
  /** The new program appears over the old one within a second; then it draws alone. */
  private take(k: Long): Promise<void> {
    return new Promise((ok) => {
      const v = this.cross, over: Echo[] = [], end = (): void => {
        if (this.shift !== s) return; this.shift = null; for (const e of over) this.group.remove(e); this.done.add(k);
        if (!this.short) for (const p of this.pages) if (p.main) { if (k === 'house' && p.stands) for (const [t, m] of [[p.main, this.materials], ...p.fades.map((f, i) => [f, this.fade[i].veil])] as [Trio | null, Longs][]) { if (t && !t.house) { t.house = this.mesh(p, m.house, 16); t.house.receiveShadow = true; t.house.renderOrder = t.plain.renderOrder; } } each(p.main, (o, part) => { if (this.kind(p, part) === k) o.material = this.materials[k]; }); p.fades.forEach((f, i) => each(f, (o, part) => { if (this.kind(p, part) === k) o.material = this.fade[i].veil[k]; })); }
        this.stampFrame = -1; ok();
      }, s: Shift = { k, t: 0, over, end }; this.shift = s; v.share = 0; if (k === 'house') { end(); return; }   // stand-ins change one by one, as others change their level of detail
      for (const p of this.pages) if (p.main && p.geometry?.index?.array === null) each(p.main, (o, part) => { if (this.kind(p, part) === k) { const e = new Echo(o, v[k]); e.name = p.name; over.push(e); this.group.add(e); } });
    });
  }

  // ------------------------------------------------------------------------------------------------ index
  private read(x: Index): void {
    const n = (this.n = x.buildings.length), m = x.chunks.length; this.box = new Float32Array(n * 6); this.occ = x.buildings.map((b, i) => { this.box.set(b.slice(0, 6), i * 6); return b.length > 6 ? Float32Array.from(b.slice(6)) : null; });
    this.from = new Int32Array(n * 4); this.to = new Int32Array(n * 4); this.lod = new Uint8Array(n).fill(FAR); this.old = new Uint8Array(n); this.stand = new Uint8Array(n); this.slot = new Int8Array(n).fill(-1); this.dist = new Float32Array(n).fill(1e9); this.seen = new Int32Array(n); this.order = new Int32Array(n);
    // chunk: first index, plain, special, glass; sorted by building and level so that a building's pieces are neighbours
    const order = x.chunks.map((_, i) => i).sort((a, b) => x.chunks[a][1] - x.chunks[b][1] || x.files[x.chunks[a][0]][1] - x.files[x.chunks[b][0]][1] || a - b); this.chunk = new Int32Array(m * 4); this.cpage = new Int32Array(m); this.cof = new Int32Array(m); this.cnext = new Int32Array(m).fill(-1); this.cbox = new Float32Array(m * 6);
    this.pages = x.files.map(([name, level, , v, i, ...box]) => new Page(name, level, v, i, box.slice(0, 6), 0, 0, box[6] === 1));
    order.forEach((q, k) => { const [f, b, start, o, s, g, ...box] = x.chunks[q], l = x.files[f][1]; this.chunk.set([start, o, s, g], k * 4); this.pages[f].special ||= s > 0; this.pages[f].glass ||= g > 0; this.cpage[k] = f; this.cof[k] = b; this.cbox.set(box.length ? box : x.buildings[b].slice(0, 6), k * 6); if (this.to[b * 4 + l] === 0) this.from[b * 4 + l] = k; this.to[b * 4 + l] = k + 1; this.pages[f].c1++; });
    for (let b = 0; b < n; b++) if (this.has(b, FAR) && !this.has(b, MID) && !this.has(b, NEAR)) { this.stand[b] = 1; for (let k = this.from[b * 4 + FAR]; k < this.to[b * 4 + FAR]; k++) this.pages[this.cpage[k]].stands = true; }
    if (x.panes) { const [name, , v, i, box, list] = x.panes; this.pages.push((this.panes = new Page(name, PANES, v, i, box, 0, list.length))); this.sheets = list; }
    const last = new Int32Array(x.files.length).fill(-1); for (let k = m - 1; k >= 0; k--) { this.cnext[k] = last[this.cpage[k]]; last[this.cpage[k]] = k; }
    const around = this.pages.find((p) => p.name === 'far_outer'); if (around) {
      const g: number[] = [], cell = new Map<string, number>(); for (let b = 0; b < n; b++) if (this.has(b, FAR) && this.pages[this.cpage[this.from[b * 4 + FAR]]] === around) { const k = `${Math.floor(this.box[b * 6] / 200)} ${Math.floor(this.box[b * 6 + 2] / 200)}`, o = cell.get(k); if (o === undefined) { cell.set(k, g.length); g.push(...this.box.subarray(b * 6, b * 6 + 6)); } else grow(g, o, this.box, b * 6); } around.groups = Float32Array.from(g);
    }
    this.clusters = Math.ceil(n / 24); this.cl = new Float32Array(this.clusters * 6); for (let c = 0; c < this.clusters; c++) { this.cl.set(this.box.subarray(c * 144, c * 144 + 6), c * 6); for (let b = c * 24 + 1; b < Math.min(n, c * 24 + 24); b++) grow(this.cl, c * 6, this.box, b * 6); }
  }
  private has(b: number, l: number): boolean { const k = b * 4 + own(l); return this.to[k] > this.from[k]; }
  /** Can this level be shown? Doors, steps and mouldings of the stand-ins have no far level: from afar they are simply not there. */
  private ready(b: number, l: number): boolean { return this.has(b, l) ? this.pages[this.cpage[this.from[b * 4 + own(l)]]].state === 'ready' : l === FAR; }
  private away(b: ArrayLike<number>, o: number, x: number, y: number, z: number): number { const dx = Math.max(b[o] - x, 0, x - b[o + 3]), dy = Math.max(b[o + 1] - y, 0, y - b[o + 4]), dz = Math.max(b[o + 2] - z, 0, z - b[o + 5]); return Math.sqrt(dx * dx + dy * dy + dz * dz); }
  private reach(p: Page, x: number, y: number, z: number): number { return this.away(p.box, 0, x, y, z); }
  /** The houses around the campus: from the middle of it small devices never see them, except from above. */
  private around(p: Page, x: number, y: number, z: number): boolean {
    if (!this.plan.short || y - this.ctx.world.groundHeight(x, z) > 25) return true; const g = p.groups!; for (let o = 0; o < g.length; o += 6) if (this.away(g, o, x, y, z) < 150) return true; return false;
  }

  // ------------------------------------------------------------------------------------------------ loading
  private async load(p: Page): Promise<void> {
    if (p.state !== 'none') return; p.state = 'loading'; this.busy++; const again = (e: unknown) => { console.error(`buildings: ${p.name}`, e); p.state = 'none'; p.next = performance.now() + 4000 * 3 ** Math.min(p.tried++, 3); };
    try {
      const buf = await this.ctx.assets.bytes(`${this.dir}${p.name}.bin.gz`), id = ++this.job, d = await new Promise<PageData | null>((ok) => { this.jobs.set(id, ok); this.unpacker().postMessage({ id, buf }, [buf]); });
      if (d) this.arrived.push({ p, d }); else again('cannot be read');
    } catch (e) { again(e); } finally { this.busy--; }
  }
  private unpacker(): Worker {
    clearTimeout(this.rest); if (this.worker) return this.worker; const w = (this.worker = new Worker(new URL('./buildings/decode.worker.ts', import.meta.url), { type: 'module' }));
    w.onmessage = (e: MessageEvent<{ id: number; d?: PageData; error?: string }>) => {
      if (e.data.error) console.error('buildings:', e.data.error); this.jobs.get(e.data.id)?.(e.data.d ?? null); this.jobs.delete(e.data.id); clearTimeout(this.rest); if (!this.jobs.size) this.rest = window.setTimeout(() => { if (this.jobs.size) return; w.terminate(); this.worker = null; }, 8000);
    }; return w;
  }
  private build({ p, d }: { p: Page; d: PageData }): void {
    const g = (p.geometry = new THREE.BufferGeometry()), free = function (this: THREE.BufferAttribute) { (this as unknown as { array: unknown }).array = null; }, add = (name: string, a: THREE.TypedArray | undefined, k: number, norm = false) => { if (!a) return; const q = new THREE.BufferAttribute(a, k, norm).onUpload(free); if (!norm) q.gpuType = THREE.IntType; g.setAttribute(name, q); };
    add('aPos', d.aPos, 4); add('aUv', d.aUv, 4); add('aNrm', d.aNrm, 2, true); add('aEm', d.aEm, 4); g.setIndex(new THREE.BufferAttribute(d.index, 1).onUpload(free));
    const b = p.box; g.boundingSphere = new THREE.Sphere(new THREE.Vector3((b[0] + b[3]) / 2, (b[1] + b[4]) / 2, (b[2] + b[5]) / 2), Math.hypot(b[3] - b[0], b[4] - b[1], b[5] - b[2]) / 2);
    this.dress(p); p.state = 'ready'; p.idle = 0; this.stats.loaded++; this.stampFrame = -1; CAST.still++;
  }
  private dress(p: Page): void {
    if (p.level === SHADOW) { p.main = { plain: this.mesh(p, this.materials.simple, 64), special: null, glass: null, cheap: null, house: null, whole: false }; p.main.plain.layers.set(LAYER_SHADOW_PROXY); }
    else if (p.level === PANES) { p.main = { plain: this.mesh(p, this.materials.clear, p.c1), special: null, glass: null, cheap: null, house: null, whole: false }; p.main.plain.renderOrder = 1; return; } else p.main = this.trio(p, this.materials, p.c1);
    p.main.plain.castShadow = true;   // for the whole file
    p.main.plain.layers.enable(LAYER_SHADOW_ROOFS);
  }
  private trio(p: Page, m: Longs & { simple: THREE.Material }, cap: number): Trio {
    const is = (k: Long): THREE.Material => (this.done.has(k) ? m[k] : m.simple), t: Trio = this.short ? { plain: this.mesh(p, m.simple, cap), special: null, glass: p.water ? this.mesh(p, this.materials.water, cap) : null, cheap: null, house: null, whole: true }
      : { plain: this.mesh(p, is(p.level === NEAR ? 'near' : 'far'), cap), special: p.special ? this.mesh(p, is('special'), cap) : null, glass: p.glass ? this.mesh(p, p.water ? this.materials.water : is('glass'), cap) : null, cheap: p.stands ? this.mesh(p, m.simple, cap) : null, house: p.stands && this.done.has('house') ? this.mesh(p, m.house, 16) : null, whole: false };
    each(t, (o) => { o.receiveShadow = true; }); return t;
  }
  private mesh(p: Page, m: THREE.Material, cap: number): RangeMesh {
    const o = new RangeMesh(p.geometry!, m, Math.max(4, cap), p.vertices > 65535 ? 4 : 2, (camera, shadow) => this.prepare(camera, shadow)); o.name = p.name; o.customDepthMaterial = p.level === MID ? this.materials.depthMid : this.materials.depth; this.group.add(o); return o;
  }
  private drop(p: Page): void {
    for (const t of [p.main, ...p.fades]) each(t, (m) => this.group.remove(m)); p.geometry?.dispose(); p.geometry = null; p.main = null; p.fades = [null, null]; p.state = 'none'; p.tried = 0; this.stats.loaded--;
  }
  private faded(p: Page, k: number): void { if (p.fades[k]) return; each((p.fades[k] = this.trio(p, this.fade[k].veil, 16)), (m) => { m.renderOrder = -1; }); }   // before panes and rain

  // ------------------------------------------------------------------------------------------------ level of detail
  /** Which level each building should have, seen from here. Cheap for everything that is far away. */
  private choose(x: number, y: number, z: number, now = false): void {
    const cam = this.ctx.camera, k = Math.tan((27.5 * Math.PI) / 180) / Math.tan((cam.fov * Math.PI) / 360), near = (this.near = this.plan.near * k), mid = (this.mid = this.plan.mid * k), house = this.short ? 0 : this.plan.house * k; this.wish.length = 0; this.materials.reach.value = mid;
    for (let c = 0; c < this.clusters; c++) {
      const far = this.away(this.cl, c * 6, x, y, z) > mid * 1.1; for (let b = c * 24, e = Math.min(this.n, b + 24); b < e; b++) {
        if (far && this.lod[b] === FAR) { this.dist[b] = 1e9; continue; } const d = (this.dist[b] = this.away(this.box, b * 6, x, y, z)), l = this.lod[b], h = 1.07; let w = this.stand[b] ? (d < house * (l === HOUSE ? h : 1) ? HOUSE : FAR) : d < near * (l === NEAR ? h : 1) ? NEAR : d < mid * (l <= MID ? h : 1) ? MID : FAR; if (w === HOUSE && !this.done.has('house')) { this.wanted = true; w = FAR; }
        if (w === NEAR && !this.ready(b, NEAR)) w = MID; if (w === MID && !this.ready(b, MID)) w = this.has(b, MID) || !this.ready(b, NEAR) || d > near ? FAR : NEAR; if (w === l || !this.ready(b, w)) continue;
        if (now) this.lod[b] = w; else if (this.slot[b] < 0) { this.old[b] = w; this.wish.push(b); } // `old` keeps the wish until a fade starts
      }
    }
  }
  private fades(dt: number): void {
    for (const s of this.fade) if (s.t >= 0) { s.t += dt / FADE; if (s.t >= 1) { for (const b of s.list) this.slot[b] = -1; s.list.length = 0; s.t = -1; } }
    if (this.wish.length) { const i = this.fade.findIndex((s) => s.t < 0), busy = this.fade.some((s) => s.t >= 0 && s.t < 0.5); if (i >= 0 && !busy) { const s = this.fade[i]; s.t = 0; for (const b of this.wish) { const w = this.old[b]; this.old[b] = this.lod[b]; this.lod[b] = w; this.slot[b] = i; s.list.push(b); if (this.dist[b] < 45) CAST.still++; for (const l of [own(w), own(this.old[b])]) for (let c = this.from[b * 4 + l]; c < this.to[b * 4 + l]; c++) { const p = this.pages[this.cpage[c]]; if (p.state === 'ready') this.faded(p, i); } } this.wish.length = 0; } }
    for (const s of this.fade) if (s.t >= 0) { const t = s.t < 0.5 ? s.t * 2 : 2 - s.t * 2; s.veil.share = t * t * (3 - 2 * t); }
  }

  update(dt: number): void {
    if (!this.materials) return; this.frame++; this.age += dt; if (this.age > 3 && this.fine && (this.done.size > 3 || (this.single && this.handed))) void this.materials.refine(); const { env, camera } = this.ctx; if (Math.abs(env.hour - this.hour) > 0.01) { this.hour = env.hour; this.materials.setHour(env.hour); }
    this.eye.setFromMatrixPosition(camera.matrixWorld); const { x, y, z } = this.eye; if (this.arrived.length) this.build(this.arrived.shift()!); if (!this.short || this.frame % 4 === 0) this.choose(x, y, z); this.fades(dt); if (this.frame % 12 === 0 && !this.shift) this.stream(x, y, z);
    this.feel(dt); if (this.shift) { const s = this.shift, t = Math.min(1, (s.t += dt / 0.9)); this.cross.share = t * t * (3 - 2 * t); if (s.t > 1) s.end(); } else if (!this.short && !this.making && this.frame % 12 === 0 && this.done.size < (this.wanted ? 5 : 4) && !this.single && this.handed) void this.ripen();
    // a new file is shown once in any case, even behind the visitor: then the card has it and its copy in memory can go
    for (const p of this.pages) {
      if (p.state !== 'ready') continue; const t = p.main!, sent = p.geometry!.index!.array === null; let busy = false; for (let k = 0; k < SLOTS; k++) { const f = p.fades[k]; if (f) { const on = this.fade[k].t >= 0; busy ||= on; each(f, (m, part) => { m.visible = on && (part !== 'glass' || this.runs(p, on)); }); } }
      const v = busy || this.shown(p) || !sent; if (t.plain.frustumCulled !== sent) each(t, (m) => { m.frustumCulled = sent; }); t.plain.visible = p.level === SHADOW || v; if (t.special) t.special.visible = v; if (t.cheap) t.cheap.visible = v; if (t.house) t.house.visible = v; if (t.glass) t.glass.visible = v && this.runs(p, v);
    }
    if (this.shift) for (const e of this.shift.over) e.visible = e.of.visible;
  }
  /** Glass is always there; water once its program is made. */
  private runs(p: Page, wanted: boolean): boolean { if (!p.water) return true; if (wanted && !this.flow) void this.makeWater(p.geometry!); return this.flow === 2; }
  /** Does anything of this file show up at the moment, as a picture or as a shadow caster? */
  private shown(p: Page): boolean { return p.level === FAR || p.level === PANES || this.reach(p, this.eye.x, this.eye.y, this.eye.z) < (p.level === MID ? this.mid : this.near) * 1.4; }
  private stream(x: number, y: number, z: number): void {
    const now = performance.now(), { short } = this.plan; let best: Page | null = null, d0 = Infinity; for (const p of this.pages) {
      const d = this.reach(p, x, y, z), want = p.level === NEAR ? (short ? this.near && this.near + 8 : this.near * 1.7) : p.level === MID ? (short ? this.mid * 1.1 + 20 : this.mid * 1.5 + 40) : p.level === SHADOW || p.state !== 'none' || ((this.begun || this.age > (import.meta.env.PROD ? 8 : 0)) && (!p.groups || this.around(p, x, y, z))) ? 1e9 : -1; if (p.state === 'ready') { if ((p.level === NEAR || (p.level === MID && short)) && d > (short ? want + 15 + want * 0.15 : want * 2 + 60)) { if (++p.idle > (short ? 10 : 25)) this.drop(p); } else p.idle = 0; }
      else if (p.state === 'none' && d < want && now > p.next) { const r = d + (p.level === MID ? 60 : 0); if (r < d0) { d0 = r; best = p; } }
    } if (best && this.busy < 3 && this.arrived.length < 2) void this.load(best);
  }

  // ------------------------------------------------------------------------------------------------ lists for one camera
  private prepare(camera: THREE.Camera, shadow: boolean): void {
    if (this.stampFrame === this.frame && this.stampCam === camera && this.stampShadow === shadow) return; this.stampFrame = this.frame; this.stampCam = camera; this.stampShadow = shadow;
    for (const p of this.pages) { this.clear(p.main); for (const f of p.fades) this.clear(f); } const P = this.planes.set(camera), { box, cl, seen, cpage } = this; let n = 0;
    if (shadow) { this.casters(camera as THREE.OrthographicCamera); return; }
    const x = camera.matrixWorld.elements[12], y = camera.matrixWorld.elements[13], z = camera.matrixWorld.elements[14]; let chunks = 0, hidden = 0;
    for (let c = 0; c < this.clusters; c++) if (P.box(cl, c * 6)) for (let b = c * 24, e = Math.min(this.n, b + 24); b < e; b++) if (P.box(box, b * 6)) seen[n++] = b;
    if (this.options.occlusion) this.occluders(n, x, y, z); else this.shaded = 0;
    // near things first, sorted into rings; far ones stay in file order so that neighbours join into one range
    const { bucket, order, dist, lod, slot, short } = this; bucket.fill(0); const ring = (b: number) => (short || (lod[b] === FAR && slot[b] < 0) ? 256 : Math.min(255, (dist[b] * 1.2) | 0)); for (let i = 0; i < n; i++) bucket[ring(seen[i])]++;
    for (let i = 0, s = 0; i < 257; i++) { const c = bucket[i]; bucket[i] = s; s += c; } for (let i = 0; i < n; i++) order[bucket[ring(seen[i])]++] = seen[i];
    for (let i = 0; i < n; i++) {
      const b = order[i]; if (this.isHidden(box, b * 6)) { hidden++; continue; } const s = slot[b], fresh = s >= 0 && this.fade[s].t < 0.5, l = fresh ? this.old[b] : lod[b], k = b * 4 + own(l);   // while the new level appears, the old one is the solid one
      for (let c = this.from[k], e = this.to[k]; c < e; c++) { if (e - this.from[k] > 1 && (!P.box(this.cbox, c * 6) || this.isHidden(this.cbox, c * 6))) { hidden++; continue; } const p = this.pages[cpage[c]]; this.put(p.main, c, l, dist[b] > this.mid); chunks++; }
      if (s >= 0) { const o = fresh ? lod[b] : this.old[b], q = b * 4 + own(o); for (let c = this.from[q], e = this.to[q]; c < e; c++) { if (o === NEAR && !P.box(this.cbox, c * 6)) continue; const f = this.pages[cpage[c]].fades[s]; if (!f) continue; this.put(f, c, o, dist[b] > this.mid); chunks++; } }
    }
    const free = this.panes?.main?.plain; if (free) for (const s of this.sheets) if (this.away(s, 3, x, y, z) < this.mid && P.box(s, 3) && !this.isHidden(s, 3)) free.push(s[1], s[2]);
    for (const p of this.pages) if (p.state === 'ready' && p.geometry!.index!.array !== null) p.main!.plain.touch(); this.stats.buildings = n; this.stats.hidden = hidden; this.stats.chunks = chunks;
  }
  private clear(t: Trio | null): void { if (!t) return; t.plain.reset(); t.special?.reset(); t.glass?.reset(); t.cheap?.reset(); t.house?.reset(); }
  /** One chunk of a building at level l; beyond the middle distance patterns are drawn by their average. */
  private put(t: Trio | null, q: number, l: number, beyond: boolean): void {
    if (!t) return; const c = this.chunk, o = q * 4, i = c[o], n = c[o + 1], s = c[o + 2], far = l === FAR && beyond;
    if (t.cheap && this.stand[this.cof[q]]) { if (l === HOUSE && t.house) { if (t.special) { t.house.push(i, n); t.special.push(i + n, s); } else t.house.push(i, n + s); } else { const m = t.cheap; if (m.spans(i) && this.shownBetween(m.tail, q, true)) m.extend(i + n + s); else m.push(i, n + s); m.tail = q; } return; }
    if (t.whole) { const m = t.plain, k = n + s + (t.glass ? 0 : c[o + 3]); if (!t.glass && m.spans(i) && this.shownBetween(m.tail, q)) m.extend(i + k); else m.push(i, k); m.tail = q; t.glass?.push(i + n + s, c[o + 3]); return; } if (far || !t.special) t.plain.push(i, n + s); else { t.plain.push(i, n); t.special.push(i + n, s); } t.glass?.push(i + n + s, c[o + 3]);
  }
  /** Drawing along a gap is cheaper than a new range, and harmless if all buildings in it have their turn at this level (they are hidden or outside the picture). */
  private shownBetween(a: number, z: number, stands = false): boolean { const l = this.pages[this.cpage[z]].level; for (let q = this.cnext[a]; q !== z; q = this.cnext[q]) if (q < 0 || this.lod[this.cof[q]] !== l || (stands && !this.stand[this.cof[q]])) return false; return true; }
  private isHidden(b: ArrayLike<number>, o: number): boolean { for (let i = 0; i < this.shaded; i++) if (this.shades[i].hides(b, o)) return true; return false; }
  /** The six visible buildings that cover most of the view. */
  private occluders(n: number, x: number, y: number, z: number): void {
    const best = [-1, -1, -1, -1, -1, -1], score = [0, 0, 0, 0, 0, 0]; this.shaded = 0;
    for (let i = 0; i < n; i++) { const b = this.seen[i], o = this.occ[b], d = this.dist[b]; if (!o || d > Math.max(this.mid * 1.25, 180)) continue; const s = ((o[2] + o[3]) * (o[6] - Math.max(o[5], y - 2))) / (25 + d * d); let k = 6; while (k > 0 && s > score[k - 1]) k--; if (k === 6) continue; for (let j = 5; j > k; j--) { best[j] = best[j - 1]; score[j] = score[j - 1]; } best[k] = b; score[k] = s; }
    for (const b of best) if (b >= 0 && this.shades[this.shaded].set(this.occ[b]!, 0, x, y, z)) this.shaded++;
  }
  /** Shadow casters: every house in the level in which it is seen, simple proxies beyond 42 m (their own layer), but from the air the houses themselves. The middle level has flat walls where the finest one has windows, panels and louvres set back in them: as the caster for a house seen in the finest one it would put all of them into a shade that is not there. */
  private casters(camera: THREE.OrthographicCamera): void {
    const far = !camera.layers.isEnabled(0), whole = camera.layers.isEnabled(LAYER_SHADOW_ROOFS), lamp = LAMP.id > 0, { box, chunk, cpage } = this, P = this.planes, { x, y, z: w } = LAMP.at; // of a lamp's surroundings what its light reaches, as it is drawn
    for (let c = 0; c < this.clusters; c++) if (P.box(this.cl, c * 6)) for (let b = c * 24, e = Math.min(this.n, b + 24); b < e; b++) {
      if (!P.box(box, b * 6) || (lamp && this.away(box, b * 6, x, y, w) > LAMP.reach)) continue; const l = far && !whole ? SHADOW : this.lod[b] === NEAR ? NEAR : this.ready(b, MID) ? MID : own(this.lod[b]), k = b * 4 + l;
      for (let q = this.from[k], z = this.to[k]; q < z; q++) { if (z - this.from[k] > 1 && (!P.box(this.cbox, q * 6) || (lamp && this.away(this.cbox, q * 6, x, y, w) > LAMP.reach))) continue; const o = q * 4; const p = this.pages[cpage[q]], m = p.main?.plain, n = chunk[o + 1] + chunk[o + 2] + (p.water ? 0 : chunk[o + 3]); if (m) { if (!p.water && m.spans(chunk[o])) m.extend(chunk[o] + n); else m.push(chunk[o], n); } }
    }
  }
}
