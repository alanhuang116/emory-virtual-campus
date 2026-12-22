import * as THREE from 'three';
import type { GameContext, GameSystem, QualitySettings } from '../core/types.ts';
import { LAYER_SHADOW_PROXY } from '../render/globals.ts';
import type { PageData } from './buildings/decode.ts';
import { Planes, RangeMesh, Shade } from './buildings/draw.ts';
import { createBuildingMaterial, type BuildingMaterials } from './buildings/material.ts';

/** index.json, written by tools/buildings/pack/pack.mjs. */
interface Index {
  /** name, level (0 near, 1 mid, 2 far, 3 shadow), bytes, vertices, indices, box */ files: [string, number, number, number, number, ...number[]][];
  /** box, then nothing or a solid box inside: centre x, z, half sizes, angle, bottom, top */ buildings: number[][];
  /** file, building, first index, opaque indices, glass indices, box for level 0 */ chunks: number[][];
}
const NEAR = 0, MID = 1, FAR = 2, SHADOW = 3, FADE = 0.45, SLOTS = 2;

/** One file: one set of buffers, drawn by up to two meshes (opaque, glass) plus a pair for each fade it takes part in. */
class Page {
  state: 'none' | 'loading' | 'ready' = 'none'; geometry: THREE.BufferGeometry | null = null; opaque: RangeMesh | null = null; glass: RangeMesh | null = null; idle = 0; tried = 0;
  /** [slot * 2 + (0 in, 1 out)] */ fades: ({ opaque: RangeMesh; glass: RangeMesh } | null)[] = [null, null, null, null];
  constructor(readonly name: string, readonly level: number, readonly vertices: number, readonly indices: number, readonly box: number[], public c0: number, public c1: number) {}
}

/**
 * Draws every building. Three levels of detail per building, chosen by distance and field of view; changes are cross-faded with a dither pattern.
 * Each file is one draw call for walls and one for glass, whatever number of buildings is visible (WEBGL_multi_draw). Rear sides and buildings behind
 * others are skipped with the help of solid boxes inside the buildings. Near files are streamed as one walks. Far shadows come from simple proxies.
 */
export class BuildingSystem implements GameSystem {
  readonly name = 'buildings'; readonly group = new THREE.Group(); materials!: BuildingMaterials; private ctx!: GameContext; private pages: Page[] = [];
  private n = 0; private box!: Float32Array; private occ: (Float32Array | null)[] = []; private chunk!: Int32Array; private cbox!: Float32Array; private cpage!: Int32Array;
  /** Per building: chunks of each level [first, end) and the level shown; slot of a running fade or -1, and the level it comes from. */
  private from!: Int32Array; private to!: Int32Array; private lod!: Uint8Array; private slot!: Int8Array; private old!: Uint8Array; private dist!: Float32Array;
  /** Groups of 24 neighbouring buildings. */ private cl!: Float32Array; private clusters = 0;
  private fade: { t: number; in: ReturnType<BuildingMaterials['fading']>; out: ReturnType<BuildingMaterials['fading']>; list: number[] }[] = []; private wish: number[] = [];
  private worker: Worker | null = null; private jobs = new Map<number, (d: PageData | null) => void>(); private job = 0; private busy = 0; private arrived: { p: Page; d: PageData }[] = [];
  private planes = new Planes(); private shades = Array.from({ length: 6 }, () => new Shade()); private shaded = 0; private seen!: Int32Array; private order!: Int32Array; private bucket = new Int32Array(257);
  private stampFrame = -1; private stampCam: THREE.Camera | null = null; private stampShadow = false; private detail = 1; private hour = -1; private eye = new THREE.Vector3(); private frame = 0;
  /** Counters of the last view, for the performance page. */ readonly stats = { buildings: 0, hidden: 0, chunks: 0, loaded: 0 };
  /** Folder of the packed files, relative to public/assets. `occlusion: false` draws hidden sides too, for tests. */
  constructor(private dir = 'buildings/', readonly options = { occlusion: true }) {}

  async init(ctx: GameContext): Promise<void> {
    this.ctx = ctx; this.group.name = 'buildings'; this.setQuality(ctx.quality); ctx.scene.add(this.group);
    const [materials, index] = await Promise.all([createBuildingMaterial(ctx.assets, ctx.quality), ctx.assets.json<Index>(`${this.dir}index.json`)]); this.materials = materials;
    this.read(index); for (let s = 0; s < SLOTS; s++) this.fade.push({ t: -1, in: materials.fading(), out: materials.fading(), list: [] });
    this.worker = new Worker(new URL('./buildings/decode.worker.ts', import.meta.url), { type: 'module' });
    this.worker.onmessage = (e: MessageEvent<{ id: number; d?: PageData; error?: string }>) => { if (e.data.error) console.error('buildings:', e.data.error); this.jobs.get(e.data.id)?.(e.data.d ?? null); this.jobs.delete(e.data.id); };
    // first the far view and the shadows, then what stands around the visitor; everything else follows while the game runs
    const at = ctx.player.position, first = this.pages.filter((p) => p.level >= FAR || this.reach(p, at.x, at.y + 1.6, at.z) < (p.level === MID ? 220 : 70)); first.sort((a, b) => b.level - a.level); await Promise.all(first.map((p) => this.load(p)));
    while (this.arrived.length) this.build(this.arrived.shift()!); this.choose(at.x, at.y + 1.6, at.z, true);
  }
  /** The dithered materials of a change of detail are needed for the first time while somebody walks: they are made together with the others. */
  compile(): void {
    const g = this.pages.find((p) => p.geometry)?.geometry, s = new THREE.Scene(); if (!g) return;
    for (const f of this.fade) for (const m of [f.in, f.out]) for (const o of [m.opaque, m.glass]) { const r = new RangeMesh(g, o, 1, 2, () => {}); r.receiveShadow = true; s.add(r); }
    this.ctx.renderer.compile(s, this.ctx.camera, this.ctx.scene);
  }
  setQuality(q: QualitySettings): void { this.detail = { low: 0.55, medium: 1, high: 1.6, ultra: 2.4 }[q.tier]; }

  // ------------------------------------------------------------------------------------------------ index
  private read(x: Index): void {
    const n = (this.n = x.buildings.length), m = x.chunks.length; this.box = new Float32Array(n * 6); this.occ = x.buildings.map((b, i) => { this.box.set(b.slice(0, 6), i * 6); return b.length > 6 ? Float32Array.from(b.slice(6)) : null; });
    this.from = new Int32Array(n * 4); this.to = new Int32Array(n * 4); this.lod = new Uint8Array(n).fill(FAR); this.old = new Uint8Array(n); this.slot = new Int8Array(n).fill(-1); this.dist = new Float32Array(n).fill(1e9); this.seen = new Int32Array(n); this.order = new Int32Array(n);
    // chunk: first index, opaque, glass; sorted by building and level so that a building's pieces are neighbours
    const order = x.chunks.map((_, i) => i).sort((a, b) => x.chunks[a][1] - x.chunks[b][1] || x.files[x.chunks[a][0]][1] - x.files[x.chunks[b][0]][1] || a - b); this.chunk = new Int32Array(m * 3); this.cpage = new Int32Array(m); this.cbox = new Float32Array(m * 6);
    this.pages = x.files.map(([name, level, , v, i, ...box]) => new Page(name, level, v, i, box, 0, 0));
    order.forEach((q, k) => { const [f, b, start, o, g, ...box] = x.chunks[q], l = x.files[f][1]; this.chunk.set([start, o, g], k * 3); this.cpage[k] = f; this.cbox.set(box.length ? box : x.buildings[b].slice(0, 6), k * 6); if (this.to[b * 4 + l] === 0) this.from[b * 4 + l] = k; this.to[b * 4 + l] = k + 1; this.pages[f].c1++; });
    this.clusters = Math.ceil(n / 24); this.cl = new Float32Array(this.clusters * 6); for (let c = 0; c < this.clusters; c++) { const o = c * 6; this.cl.set([1e9, 1e9, 1e9, -1e9, -1e9, -1e9], o); for (let b = c * 24; b < Math.min(n, c * 24 + 24); b++) for (let k = 0; k < 3; k++) { this.cl[o + k] = Math.min(this.cl[o + k], this.box[b * 6 + k]); this.cl[o + k + 3] = Math.max(this.cl[o + k + 3], this.box[b * 6 + k + 3]); } }
  }
  private has(b: number, l: number): boolean { return this.to[b * 4 + l] > this.from[b * 4 + l]; }
  /** Can this level be shown? Doors, steps and mouldings of the stand-ins have no far level: from afar they are simply not there. */
  private ready(b: number, l: number): boolean { return this.has(b, l) ? this.pages[this.cpage[this.from[b * 4 + l]]].state === 'ready' : l === FAR; }
  private away(b: ArrayLike<number>, o: number, x: number, y: number, z: number): number { const dx = Math.max(b[o] - x, 0, x - b[o + 3]), dy = Math.max(b[o + 1] - y, 0, y - b[o + 4]), dz = Math.max(b[o + 2] - z, 0, z - b[o + 5]); return Math.sqrt(dx * dx + dy * dy + dz * dz); }
  private reach(p: Page, x: number, y: number, z: number): number { return this.away(p.box, 0, x, y, z); }

  // ------------------------------------------------------------------------------------------------ loading
  private async load(p: Page): Promise<void> {
    if (p.state !== 'none' || p.tried > 2) return; p.state = 'loading'; p.tried++; this.busy++;
    try {
      const buf = await this.ctx.assets.bytes(`${this.dir}${p.name}.bin.gz`), id = ++this.job, d = await new Promise<PageData | null>((ok) => { this.jobs.set(id, ok); this.worker!.postMessage({ id, buf }, [buf]); });
      if (d) this.arrived.push({ p, d }); else p.state = 'none';
    } catch (e) { console.error(`buildings: ${p.name}`, e); p.state = 'none'; } finally { this.busy--; }
  }
  private build({ p, d }: { p: Page; d: PageData }): void {
    const g = (p.geometry = new THREE.BufferGeometry()), free = function (this: THREE.BufferAttribute) { (this as unknown as { array: unknown }).array = null; }, add = (name: string, a: THREE.TypedArray | undefined, k: number, norm = false) => { if (a) g.setAttribute(name, new THREE.BufferAttribute(a, k, norm).onUpload(free)); };
    add('aPos', d.aPos, 4); add('aUv', d.aUv, 4); add('aNrm', d.aNrm, 2, true); add('aEm', d.aEm, 4); g.setIndex(new THREE.BufferAttribute(d.index, 1).onUpload(free));
    const b = p.box; g.boundingSphere = new THREE.Sphere(new THREE.Vector3((b[0] + b[3]) / 2, (b[1] + b[4]) / 2, (b[2] + b[5]) / 2), Math.hypot(b[3] - b[0], b[4] - b[1], b[5] - b[2]) / 2);
    if (p.level === SHADOW) { const m = (p.opaque = this.mesh(p, this.materials.opaque, 64)); m.layers.set(LAYER_SHADOW_PROXY); m.castShadow = true; }
    else { p.opaque = this.mesh(p, this.materials.opaque, p.c1); p.opaque.castShadow = true; p.glass = this.mesh(p, this.materials.glass, p.c1); p.opaque.receiveShadow = p.glass.receiveShadow = true; }
    p.state = 'ready'; p.idle = 0; this.stats.loaded++; this.stampFrame = -1;
  }
  private mesh(p: Page, m: THREE.Material, cap: number): RangeMesh {
    const o = new RangeMesh(p.geometry!, m, Math.max(4, cap), p.vertices > 65535 ? 4 : 2, (camera, shadow) => this.prepare(camera, shadow)); o.name = p.name; o.customDepthMaterial = this.materials.depth; this.group.add(o); return o;
  }
  private drop(p: Page): void {
    for (const m of [p.opaque, p.glass, ...p.fades.flatMap((f) => (f ? [f.opaque, f.glass] : []))]) if (m) this.group.remove(m); p.geometry?.dispose(); p.geometry = null; p.opaque = p.glass = null; p.fades = [null, null, null, null]; p.state = 'none'; p.tried = 0; this.stats.loaded--;
  }
  private faded(p: Page, k: number): { opaque: RangeMesh; glass: RangeMesh } {
    let f = p.fades[k]; if (!f) { const s = this.fade[k >> 1], m = k & 1 ? s.out : s.in; f = p.fades[k] = { opaque: this.mesh(p, m.opaque, 16), glass: this.mesh(p, m.glass, 16) }; f.opaque.receiveShadow = f.glass.receiveShadow = true; } return f;
  }

  // ------------------------------------------------------------------------------------------------ level of detail
  /** Which level each building should have, seen from here. Cheap for everything that is far away. */
  private choose(x: number, y: number, z: number, now = false): void {
    const cam = this.ctx.camera, k = (this.detail * Math.tan((27.5 * Math.PI) / 180)) / Math.tan((cam.fov * Math.PI) / 360), near = 60 * k, mid = 200 * k; this.wish.length = 0;
    for (let c = 0; c < this.clusters; c++) {
      const far = this.away(this.cl, c * 6, x, y, z) > mid * 1.1; for (let b = c * 24, e = Math.min(this.n, b + 24); b < e; b++) {
        if (far && this.lod[b] === FAR) { this.dist[b] = 1e9; continue; } const d = (this.dist[b] = this.away(this.box, b * 6, x, y, z)), l = this.lod[b], h = 1.07; let w = d < near * (l === NEAR ? h : 1) ? NEAR : d < mid * (l <= MID ? h : 1) ? MID : FAR;
        if (w === NEAR && !this.ready(b, NEAR)) w = MID; if (w === MID && !this.ready(b, MID)) w = this.has(b, MID) || !this.ready(b, NEAR) || d > near ? FAR : NEAR; if (w === l || !this.ready(b, w)) continue;
        if (now) this.lod[b] = w; else if (this.slot[b] < 0) { this.old[b] = w; this.wish.push(b); } // `old` keeps the wish until a fade starts
      }
    }
  }
  private fades(dt: number): void {
    for (const s of this.fade) if (s.t >= 0) { s.t += dt / FADE; if (s.t >= 1) { for (const b of s.list) this.slot[b] = -1; s.list.length = 0; s.t = -1; } }
    if (this.wish.length) { const i = this.fade.findIndex((s) => s.t < 0), busy = this.fade.some((s) => s.t >= 0 && s.t < 0.5); if (i >= 0 && !busy) { const s = this.fade[i]; s.t = 0; for (const b of this.wish) { const w = this.old[b]; this.old[b] = this.lod[b]; this.lod[b] = w; this.slot[b] = i; s.list.push(b); for (const [l, o] of [[w, 0], [this.old[b], 1]]) for (let c = this.from[b * 4 + l]; c < this.to[b * 4 + l]; c++) { const p = this.pages[this.cpage[c]]; if (p.state === 'ready') this.faded(p, i * 2 + o); } } } }
    for (const s of this.fade) { const t = Math.max(s.t, 0), e = t * t * (3 - 2 * t); s.in.fade.value = e; s.out.fade.value = e - 1; }
  }

  update(dt: number): void {
    if (!this.materials) return; this.frame++; const { env, camera } = this.ctx; if (Math.abs(env.hour - this.hour) > 0.01) { this.hour = env.hour; this.materials.setHour(env.hour); }
    this.eye.setFromMatrixPosition(camera.matrixWorld); const { x, y, z } = this.eye; if (this.arrived.length) this.build(this.arrived.shift()!); this.choose(x, y, z); this.fades(dt); if (this.frame % 12 === 0) this.stream(x, y, z);
    for (const p of this.pages) { if (p.state !== 'ready') continue; const v = this.shown(p); p.opaque!.visible = p.level === SHADOW || v; if (p.glass) p.glass.visible = v; for (let k = 0; k < 4; k++) { const f = p.fades[k]; if (f) f.opaque.visible = f.glass.visible = this.fade[k >> 1].t >= 0; } }
  }
  /** Does anything of this file show up at the moment, as a picture or as a shadow caster? */
  private shown(p: Page): boolean { return p.level === FAR || this.reach(p, this.eye.x, this.eye.y, this.eye.z) < (p.level === MID ? 230 : 75) * this.detail * 1.2; }
  private stream(x: number, y: number, z: number): void {
    let best: Page | null = null, d0 = Infinity; for (const p of this.pages) {
      const d = this.reach(p, x, y, z), want = p.level === NEAR ? 100 * this.detail : p.level === MID ? 1e9 : 1e9; if (p.state === 'ready') { if (p.level === NEAR && d > want * 2 + 60) { if (++p.idle > 25) this.drop(p); } else p.idle = 0; }
      else if (p.state === 'none' && d < want) { const r = d + (p.level === MID ? 60 : 0); if (r < d0) { d0 = r; best = p; } }
    } if (best && this.busy < 3 && this.arrived.length < 2) void this.load(best);
  }

  // ------------------------------------------------------------------------------------------------ lists for one camera
  private prepare(camera: THREE.Camera, shadow: boolean): void {
    if (this.stampFrame === this.frame && this.stampCam === camera && this.stampShadow === shadow) return; this.stampFrame = this.frame; this.stampCam = camera; this.stampShadow = shadow;
    for (const p of this.pages) { p.opaque?.reset(); p.glass?.reset(); for (const f of p.fades) if (f) { f.opaque.reset(); f.glass.reset(); } } const P = this.planes.set(camera), { box, cl, seen, chunk, cpage } = this; let n = 0;
    if (shadow) { this.casters(camera as THREE.OrthographicCamera); return; }
    const x = camera.matrixWorld.elements[12], y = camera.matrixWorld.elements[13], z = camera.matrixWorld.elements[14]; let chunks = 0, hidden = 0;
    for (let c = 0; c < this.clusters; c++) if (P.box(cl, c * 6)) for (let b = c * 24, e = Math.min(this.n, b + 24); b < e; b++) if (P.box(box, b * 6)) seen[n++] = b;
    if (this.options.occlusion) this.occluders(n, x, y, z); else this.shaded = 0;
    // near things first, sorted into rings; far ones stay in file order so that neighbours join into one range
    const { bucket, order, dist, lod, slot } = this; bucket.fill(0); const ring = (b: number) => (lod[b] === FAR && slot[b] < 0 ? 256 : Math.min(255, (dist[b] * 1.2) | 0)); for (let i = 0; i < n; i++) bucket[ring(seen[i])]++;
    for (let i = 0, s = 0; i < 257; i++) { const c = bucket[i]; bucket[i] = s; s += c; } for (let i = 0; i < n; i++) order[bucket[ring(seen[i])]++] = seen[i];
    for (let i = 0; i < n; i++) {
      const b = order[i]; if (this.isHidden(box, b * 6)) { hidden++; continue; } const l = lod[b], s = slot[b], k = b * 4 + l;
      for (let c = this.from[k], e = this.to[k]; c < e; c++) { if (l === NEAR && (!P.box(this.cbox, c * 6) || this.isHidden(this.cbox, c * 6))) { hidden++; continue; } const p = this.pages[cpage[c]], o = c * 3, f = s < 0 ? null : p.fades[s * 2]; (f ? f.opaque : p.opaque)?.push(chunk[o], chunk[o + 1]); (f ? f.glass : p.glass)?.push(chunk[o] + chunk[o + 1], chunk[o + 2]); chunks++; }
      if (s >= 0) { const q = b * 4 + this.old[b]; for (let c = this.from[q], e = this.to[q]; c < e; c++) { if (this.old[b] === NEAR && !P.box(this.cbox, c * 6)) continue; const p = this.pages[cpage[c]], o = c * 3; const f = p.fades[s * 2 + 1]; if (!f) continue; f.opaque.push(chunk[o], chunk[o + 1]); f.glass.push(chunk[o] + chunk[o + 1], chunk[o + 2]); chunks++; } }
    }
    this.stats.buildings = n; this.stats.hidden = hidden; this.stats.chunks = chunks;
  }
  private isHidden(b: Float32Array, o: number): boolean { for (let i = 0; i < this.shaded; i++) if (this.shades[i].hides(b, o)) return true; return false; }
  /** The six visible buildings that cover most of the view. */
  private occluders(n: number, x: number, y: number, z: number): void {
    const best = [-1, -1, -1, -1, -1, -1], score = [0, 0, 0, 0, 0, 0]; this.shaded = 0;
    for (let i = 0; i < n; i++) { const b = this.seen[i], o = this.occ[b], d = this.dist[b]; if (!o || d > 250 * this.detail) continue; const s = ((o[2] + o[3]) * (o[6] - Math.max(o[5], y - 2))) / (25 + d * d); let k = 6; while (k > 0 && s > score[k - 1]) k--; if (k === 6) continue; for (let j = 5; j > k; j--) { best[j] = best[j - 1]; score[j] = score[j - 1]; } best[k] = b; score[k] = s; }
    for (const b of best) if (b >= 0 && this.shades[this.shaded].set(this.occ[b]!, 0, x, y, z)) this.shaded++;
  }
  /** Shadow casters: full detail right around the visitor, up to 42 m the middle level or, for the stand-ins, their only one; simple proxies beyond (their own layer). */
  private casters(camera: THREE.OrthographicCamera): void {
    const far = !camera.layers.isEnabled(0), fine = camera.right < 20, { box, chunk, cpage } = this, P = this.planes;
    for (let c = 0; c < this.clusters; c++) if (P.box(this.cl, c * 6)) for (let b = c * 24, e = Math.min(this.n, b + 24); b < e; b++) {
      if (!P.box(box, b * 6)) continue; const l = far ? SHADOW : fine && this.lod[b] === NEAR ? NEAR : this.ready(b, MID) ? MID : this.lod[b], k = b * 4 + l;
      for (let q = this.from[k], z = this.to[k]; q < z; q++) { if (l === NEAR && !P.box(this.cbox, q * 6)) continue; const o = q * 3; this.pages[cpage[q]].opaque?.push(chunk[o], chunk[o + 1] + chunk[o + 2]); }
    }
  }
}
