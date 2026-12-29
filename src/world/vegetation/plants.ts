import * as THREE from 'three';
import type { QualitySettings } from '../../core/types.ts';
import { CAST, G, LAMP, LAMP_LISTS, LAYER_SHADOW_LAMP, LAYER_SHADOW_PROXY, type LampShot } from '../../render/globals.ts';
import { dataTexture, type Kit } from './data.ts';
import { tGrain, uDay } from './day.ts';
import { crownGeometry, FAR_CUT_FRAG, FAR_FRAG, FAR_VERT, type FarPictures } from './far.ts';
import { groupGeometry, Hold, stripGeometry, tubeGeometry, type Late, type Pool } from './pool.ts';
import { SeasonTable } from './season.ts';
import { LEAF_CUT_FRAG, LEAF_FRAG, LEAF_VERT, FEW_AT, litUniforms, SMALL, TREE_W, WOOD_CUT_FRAG, WOOD_FRAG, WOOD_VERT } from './shaders.ts';

/** One plant in world units. sx scales the crown, sy the height, leaf the leaf size; crowd 0 alone … 1 closed wood; seed 0…1; base = height of the crown base / height of the tree, 0 or absent as the model was grown. */
export interface Plant { x: number; y: number; z: number; model: number; yaw: number; sx: number; sy: number; leaf: number; crowd: number; seed: number; base?: number }
export interface PlantStats { near: number; far: number; leafGroups: number; woodGroups: number; tris: number; shadowTris: number; fit: number; /** times that the lists were made */ culls: number }

const CHUNK = 40, BUCKETS = 96, COS = Float64Array.from({ length: 256 }, (_, i) => Math.cos((i * Math.PI) / 128)), int = (x: number, max: number): number => Math.min(max, Math.max(0, Math.round(x)));
/** Shrubs farther away than this many metres are not drawn. */
const SMALL_END = { mini: 70, low: 130, medium: 230, high: 330, ultra: 480 };
/** Broad and tall trees stand as models so many times farther than small ones: a flat picture has no room to bulge towards the viewer, and it is not sharp enough where a crown fills much of the view. */
const WIDE = { mini: 1.5, low: 1.6, medium: 1.45, high: 1.15, ultra: 1 };
/** The same array with room for n numbers. */
const more = <T extends Float32Array | Int32Array>(a: T, n: number): T => { if (a.length >= n) return a; const b = new (a.constructor as new (n: number) => T)(Math.max(n, Math.ceil(a.length * 1.5))); b.set(a); return b; };
/** The foot of a trunk gets its closer model within this distance, and so many steps look for the relief of its bark. */
const FOOT = { mini: [0, 0], low: [0, 0], medium: [9, 8], high: [13, 12], ultra: [18, 16] };
/** Triangles that the detailed plants may cost per tier before the detail distances shrink a little. */
const CAP = { mini: 34e3, low: 90e3, medium: 170e3, high: 420e3, ultra: 1.1e6 }, /** … and in the light make of `ultra` */ LIGHT = 0.7e6;

/** Beyond this distance a wood is drawn with fewer trees, each of them wider: as many as cover the same ground, but at least the share KEEP. A tree that is 10 m wide has shrunk to about 17 pixels there. */
const THIN: Record<QualitySettings['tier'], number> = { mini: 300, low: 420, medium: 650, high: 1100, ultra: 1e5 }, KEEP: Record<QualitySettings['tier'], number> = { mini: 0.07, low: 0.14, medium: 0.24, high: 0.24, ultra: 0.24 };
/** Room in the lists: groups of leaves, wood segments as tubes and as single strips, plants drawn as pictures. A list that is full ends there, at its far end. */
const LISTS: Record<QualitySettings['tier'], [number, number, number, number]> = { mini: [3000, 500, 5000, 24000], low: [7000, 1000, 9000, 40000], medium: [16000, 2500, 18000, 1e6], high: [32000, 4000, 24000, 1e6], ultra: [60000, 4000, 24000, 1e6] };
/** Order in which trees are left out, 0 … 255, the last ones first. The same number as chance( 0u, 91u ) in the shader, seed in 1/65536. */
function rankOf(seed: number): number { let h = (Math.imul(seed, 668265263) + Math.imul(91, 2654435761)) | 0; h = Math.imul(h ^ (h >>> 13), 1274126177); h = Math.imul(h ^ (h >>> 15), 2246822519); return ((h ^ (h >>> 16)) >>> 8) & 255; }

/** All trees and shrubs: tables on the GPU, visibility and detail on the CPU, a dozen draw calls. */
export class PlantField {
  /** Sixteen bytes per plant, see shaders.ts. The CPU reads them from here too, `read` unpacks one of them into `one`: x, y, z, model, scale xz, scale y, cos and sin of the turn, height, radius, height of the crown base (as grown), stretch of the trunk and of the crown. */
  readonly table: THREE.DataTexture; private tab: Uint32Array; private one = new Float64Array(13); count = 0; readonly capacity: number; readonly season: SeasonTable; /** Pictures of distant plants, also for src/render/sunMap.ts. */ readonly impostors: FarPictures; /** Tables and pictures that every shader of the plants reads. */ readonly shared: Record<string, THREE.IUniform>; readonly group = new THREE.Group(); readonly stats: PlantStats = { near: 0, far: 0, leafGroups: 0, woodGroups: 0, tris: 0, shadowTris: 0, fit: 1, culls: 0 };
  /** Debug: force a detail level (0 twigs, 1 boughs, 2 pictures). */ force = -1;
  /** Somebody looks through a glass at a tree top so many metres away (0: nobody). As far as that every twig is drawn, on small devices and in winter too: few trees are in so narrow a picture, and what he measures is the same tree everywhere. */ glass = 0; private glassed = 0;
  private order: Uint32Array; private rank: Uint8Array; private steps = new Uint32Array(257); private uThin = { value: 1e5 }; private uKeep = { value: 0.24 }; private dirty = false; /** plants that lie in a block already */ private grouped = 0; /** the whole table has gone to the graphics card */ private sent = false;
  /** Chunks, and blocks of 4 × 4 of them: x, y, z, radius of a ball round their plants | first plant, number of plants, first chunk, number of chunks, 1 for shrubs. */
  private cb = new Float32Array(0); private ci = new Int32Array(0); private sb = new Float32Array(0); private si = new Int32Array(0); private views: Uint32Array[] = []; private ns = 0; private nc = 0;
  /** For which camera the lists were made, and for which `force`. */
  private held = new Hold(0.6); private forced = -1;
  private leafPool: Pool; private footPool: Pool | null = null; private rooted = false; private uFoot = { value: 0 }; private own: Record<string, THREE.IUniform>; private tubePool: Pool; private stickPool: Pool; private farPool: Pool; private proxyPool: Pool; private cast: { leaf: Pool; wood: Pool; half: number; at: THREE.Vector3; dir: THREE.Vector3; nLeaf: number; nWood: number }[] = [];
  private uEye = { value: new THREE.Vector4() }; private uEyeCast = { value: new THREE.Vector4() }; private uLod = { value: new THREE.Vector4() }; private uPhase = { value: 0 }; private uSmallEnd = { value: 230 }; private uWide = { value: 1 }; private uView = { value: new THREE.Vector3(0, 1, 0) };
  private key = new Uint8Array(0); private tmp = new Uint32Array(0); private casts: THREE.Mesh[] = []; /** height of the picture that is really drawn, the engine lowers it on slow devices */ private high = 0; private port = new THREE.Vector4(); private bucket = new Uint32Array(BUCKETS + 1); private vis: Int32Array; private dis: Float32Array; private seq: Uint32Array; private frame = 0; private q: QualitySettings; private focus = new THREE.Vector3(); private proxyAt = new THREE.Vector3(1e9, 0, 0); private nProxy = [0, 0]; private lightX = new THREE.Vector3(); private lightY = new THREE.Vector3(); private lights: (THREE.DirectionalLight | null)[] = [null, null]; private lit: THREE.ShaderMaterial[] = []; private fit = 1;
  /** What stands round the lamp whose picture is taken in this frame, and from where shadows are cast (w = 1: from a place). */ private lamp = { leaf: groupGeometry(6000), wood: stripGeometry(1, 5000), nLeaf: 0, nWood: 0 }; private uFrom = { value: new THREE.Vector4() }; private lampLists = { still: (l: LampShot): void => this.roundLamp(l), moving: (): void => {} };
  private redraw = false; private farLight: THREE.DirectionalLight | null = null;

  constructor(private renderer: THREE.WebGLRenderer, private scene: THREE.Scene, readonly kit: Kit, q: QualitySettings, capacity: number) {
    this.q = { ...q }; const rows = Math.ceil(capacity / TREE_W); this.capacity = capacity; this.tab = new Uint32Array(rows * TREE_W * 4); this.order = new Uint32Array(capacity); this.rank = new Uint8Array(capacity); this.table = dataTexture(this.tab, TREE_W, rows); this.table.onUpdate = () => { this.sent = true; };
    this.season = new SeasonTable(kit); this.season.update(G.uEmSeason.value, true);
    const shared = (this.shared = { tGeo: { value: kit.geo }, tTree: { value: this.table }, tModel: { value: kit.model }, tSpec: { value: this.season.texture }, tTile: { value: kit.tile }, ...kit.pictures });
    this.impostors = kit.far; const own = { ...shared, uEye: this.uEye, uLod: this.uLod, uPhase: this.uPhase, uSmallEnd: this.uSmallEnd, uWide: this.uWide, uThin: this.uThin, uKeep: this.uKeep, uFoot: this.uFoot, uView: this.uView, uDay, tGrain, uFrom: this.uFrom, uTurn: { value: 1.2 }, uCast: { value: 0 }, ...kit.far.uniforms }, castU = { ...G, ...own, uEye: this.uEyeCast, uCast: { value: 1 } };
    this.own = own; const L = LISTS[q.tier]; this.vis = new Int32Array(1); this.dis = new Float32Array(1); this.seq = new Uint32Array(1);
    this.leafPool = groupGeometry(L[0]); this.tubePool = stripGeometry(4, L[1]); this.stickPool = stripGeometry(1, L[2]); this.farPool = crownGeometry(Math.min(capacity, L[3])); this.proxyPool = crownGeometry(64);

    const mat = (name: string, vertexShader: string, fragmentShader: string, o: Partial<THREE.ShaderMaterialParameters>, lit = true) => { const m = new THREE.ShaderMaterial({ name, vertexShader, fragmentShader, uniforms: lit ? litUniforms(own) : { ...G, ...own }, side: THREE.DoubleSide, lights: lit, ...o }); if (lit) this.lit.push(m); return m; };
    const mesh = (name: string, p: Pool, m: THREE.Material, order: number) => { const o = new THREE.Mesh(p.geometry, m); o.name = name; o.frustumCulled = false; o.renderOrder = order; o.matrixAutoUpdate = false; o.receiveShadow = true; this.group.add(o); return o; }, taps = this.taps();
    const wood = mat('plant-wood', WOOD_VERT({}), WOOD_FRAG, { defines: { WOOD_TAPS: taps.wood } }); mesh('plant-wood', this.tubePool, wood, -9); mesh('plant-sticks', this.stickPool, wood, -8);
    mesh('plant-leaf-depth', this.leafPool, mat('plant-leaf-cut', LEAF_VERT({ cut: true }), LEAF_CUT_FRAG, { colorWrite: false }, false), -7); mesh('plant-leaf', this.leafPool, mat('plant-leaf', LEAF_VERT({}), LEAF_FRAG, { depthWrite: false, polygonOffset: true, polygonOffsetFactor: -0.6, polygonOffsetUnits: -6, defines: { LEAF_TAPS: taps.leaf } }), -6);
    /* after houses and ground: most distant trees stand behind something, and a picture with holes cannot be left out early */ mesh('plant-far', this.farPool, mat('plant-far', FAR_VERT(), FAR_FRAG, {}, false), 0.5).onBeforeRender = (r) => { this.high = r.getCurrentViewport(this.port).w; };

    // Shadow casters. They are there only while the shadow maps are drawn, so the picture itself has no calls for them.
    const depth = (name: string, vertexShader: string, fragmentShader: string) => new THREE.ShaderMaterial({ name, vertexShader, fragmentShader, uniforms: castU, side: THREE.DoubleSide }), blank = new THREE.MeshBasicMaterial({ name: 'plant-blank', colorWrite: false, depthWrite: false, side: THREE.DoubleSide });
    const caster = (name: string, p: Pool, m: THREE.Material, n: (half: number) => number) => { const o = mesh(name, p, blank, 0); o.castShadow = true; o.receiveShadow = o.visible = false; this.casts.push(o); o.customDepthMaterial = m; o.onBeforeShadow = (_r, _o, _c, cam) => { p.geometry.instanceCount = n((cam as THREE.OrthographicCamera).right); const f = this.uFrom.value, w = LAMP.id ? 1 : 0; if (w || f.w) { f.set(LAMP.at.x, LAMP.at.y, LAMP.at.z, w); } (m as THREE.ShaderMaterial).uniformsNeedUpdate = true; }; return o; };
    const leafDepth = depth('plant-leaf-cut', LEAF_VERT({ cut: true }), LEAF_CUT_FRAG), woodDepth = depth('plant-wood-cast', WOOD_VERT({ caster: true }), WOOD_CUT_FRAG);
    for (const [i, half] of [[0, 11], [1, 42]] as const) { const c = { leaf: groupGeometry(i ? 12000 : 9000), wood: stripGeometry(1, i ? 6000 : 4500), half, at: new THREE.Vector3(1e9, 0, 0), dir: new THREE.Vector3(), nLeaf: 0, nWood: 0 }; this.cast.push(c); caster(`plant-leaf-cast-${i}`, c.leaf, leafDepth, (h) => (Math.abs(h - c.half) < 1 ? c.nLeaf : 0)); caster(`plant-wood-cast-${i}`, c.wood, woodDepth, (h) => (Math.abs(h - c.half) < 1 ? c.nWood : 0)); }
    caster('plant-leaf-lamp', this.lamp.leaf, leafDepth, () => this.lamp.nLeaf).layers.set(LAYER_SHADOW_LAMP); caster('plant-wood-lamp', this.lamp.wood, woodDepth, () => this.lamp.nWood).layers.set(LAYER_SHADOW_LAMP); LAMP_LISTS.push(this.lampLists);
    const proxy = caster('plant-proxy', this.proxyPool, depth('plant-proxy', FAR_VERT({ caster: true }), FAR_CUT_FRAG), (h) => (h < 200 ? this.nProxy[0] : this.nProxy[1])); proxy.layers.set(LAYER_SHADOW_PROXY);
    const maps = renderer.shadowMap, draw = maps.render; maps.render = (...a: Parameters<typeof draw>): void => { this.casters(a[0] as THREE.DirectionalLight[]); for (const o of this.casts) o.visible = true; try { draw.apply(maps, a); } finally { for (const o of this.casts) o.visible = false; } };
    scene.add(this.group); this.setQuality(q);
  }
  /** From now on trunks near the player get roots and relief. They stand on the ground that this map shows (turf.ts GroundWindow). */
  standOn(map: { uWin: THREE.IUniform; uHere: THREE.IUniform; maps: THREE.IUniform[] }, late: Late): void {
    if (this.footPool) return; const p = (this.footPool = tubeGeometry(24, 8, 600)), m = new THREE.ShaderMaterial({ name: 'plant-foot', vertexShader: WOOD_VERT({ rings: 8 }), fragmentShader: WOOD_FRAG, uniforms: litUniforms({ ...this.own, tMapA: map.maps[0], tMapE: map.maps[4], uWin: map.uWin, uHere: map.uHere }), lights: true, defines: { RINGS: 8, WOOD_TAPS: this.taps().wood, RELIEF: FOOT[this.q.tier][1] } }); this.lit.push(m);
    const o = new THREE.Mesh(p.geometry, m); o.name = m.name; o.frustumCulled = false; o.renderOrder = -9.5; o.matrixAutoUpdate = false; o.receiveShadow = true; late.add(o, false, () => { this.rooted = true; }, this.group);
  }
  private taps(): { leaf: number; wood: number } { const t = this.q.shadows.taps; return { leaf: t >= 9 ? 4 : 1, wood: t }; }

  setQuality(q: QualitySettings): void {
    this.q = { ...q, trees: { ...q.trees }, shadows: { ...q.shadows } }; const t = this.taps(); this.fit = 1; this.held.drop(); this.uSmallEnd.value = SMALL_END[q.tier]; this.uWide.value = WIDE[q.tier]; { const L = LISTS[q.tier]; this.leafPool.need(L[0]); this.tubePool.need(L[1]); this.stickPool.need(L[2]); this.farPool.need(Math.min(this.capacity, L[3])); if (this.key.length < this.leafPool.capacity) { this.key = new Uint8Array(this.leafPool.capacity); this.tmp = new Uint32Array(this.leafPool.capacity * 2); } } for (const m of this.lit) { const d = m.defines as Record<string, number>, want = 'WOOD_TAPS' in d ? t.wood : t.leaf, k = 'WOOD_TAPS' in d ? 'WOOD_TAPS' : 'LEAF_TAPS'; if (k in d && d[k] !== want) { d[k] = want; m.needsUpdate = true; } if ('RELIEF' in d && d.RELIEF !== FOOT[q.tier][1]) { d.RELIEF = FOOT[q.tier][1]; m.needsUpdate = true; } }
    for (const c of this.cast) c.at.x = 1e9; this.proxyAt.x = 1e9; this.farLight = null; this.lights = [null, null];
  }

  /** Append plants. Returns the id of the first. They stand there from the next frame on, or after `settle` and `show` when more are to come. */
  add(list: Iterable<Plant>, wait = false): number {
    const first = this.count, t = this.tab; for (const p of list) {
      if (this.count >= this.capacity) break; const i = this.count++, o = i * 4, seed = Math.min(65535, Math.floor(p.seed * 65536)); this.rank[i] = rankOf(seed);
      t[o] = int((p.x + 1700) * 16, 65535) | (int((p.z + 2300) * 16, 65535) << 16); t[o + 1] = int((p.y + 120) * 128, 65535) | ((Math.round((p.yaw * 128) / Math.PI) & 255) << 16) | (p.model << 24);
      t[o + 2] = int((p.sx * 4095) / 8, 4095) | (int((p.sy * 4095) / 8, 4095) << 12) | ((p.base ? Math.max(1, int(Math.min(0.9, p.base) * 255, 255)) : 0) << 24); t[o + 3] = seed | (int(p.leaf * 128, 255) << 16) | (int(p.crowd * 255, 255) << 24);
    }
    if (!wait) this.dirty = true; return first;
  }
  /** Unpacks plant i into `one`, where its numbers begin at 0. */
  private read(i: number): 0 {
    const t = this.tab, o = i * 4, a = t[o], b = t[o + 1], s = t[o + 2], c = this.one, m = this.kit.models[b >>> 24], sx = (s & 4095) * (8 / 4095), sy = ((s >>> 12) & 4095) * (8 / 4095), yb = m.b8 * m.H, low = s >>> 24, yt = low ? (low / 255) * m.H : yb, k1 = (m.H - yt) / Math.max(m.H - yb, 0.01), H = (yt + (m.hb - yb) * k1) * sy, r = m.rb * sx, yaw = (b >>> 16) & 255;
    c[0] = (a & 65535) / 16 - 1700; c[1] = (b & 65535) / 128 - 120; c[2] = (a >>> 16) / 16 - 2300; c[3] = m.index; c[4] = sx; c[5] = sy; c[6] = COS[yaw]; c[7] = COS[(yaw + 192) & 255]; c[8] = H; c[9] = Math.max(r, H * 0.5) * 1.02 + (H > r * 2 ? 0 : 0.3); c[10] = yt; c[11] = yt / Math.max(yb, 0.01); c[12] = k1; return 0;
  }
  /** Numbers of the trees in a box, without the shrubs. */
  within(x0: number, z0: number, x1: number, z1: number): Uint32Array { const t = this.tab, M = this.kit.models, out: number[] = [], a = (x0 + 1700) * 16, b = (x1 + 1700) * 16, c = (z0 + 2300) * 16, d = (z1 + 2300) * 16; for (let i = 0, o = 0; i < this.count; i++, o += 4) { const x = t[o] & 65535, z = t[o] >>> 16; if (x >= a && x <= b && z >= c && z <= d && M[t[o + 1] >>> 24].kind === 'tree') out.push(i); } return Uint32Array.from(out); }
  /** The shrubs in a box, without what only covers the ground: x, y, z, height and radius of each. */
  bushes(x0: number, z0: number, x1: number, z1: number): number[] { const t = this.tab, M = this.kit.models, out: number[] = [], a = (x0 + 1700) * 16, b = (x1 + 1700) * 16, c = (z0 + 2300) * 16, d = (z1 + 2300) * 16; for (let i = 0, o = 0; i < this.count; i++, o += 4) { const x = t[o] & 65535, z = t[o] >>> 16; if (x < a || x > b || z < c || z > d) continue; const m = M[t[o + 1] >>> 24]; if (m.kind !== 'shrub') continue; const n = this.one, k = this.read(i); out.push(n[k], n[k + 1], n[k + 2], n[k + 8], m.rc * n[k + 4]); } return out; }
  /** The same plants in the order of their rank. */
  private ranked(ids: Uint32Array): Uint32Array { const at = this.steps.fill(0), k = this.rank, out = new Uint32Array(ids.length); for (let i = 0; i < ids.length; i++) at[k[ids[i]] + 1]++; for (let i = 1; i < 257; i++) at[i] += at[i - 1]; for (let i = 0; i < ids.length; i++) out[at[k[ids[i]]]++] = ids[i]; return out; }
  /** Where a list in the order of rank ends, when only this share of it is wanted. */
  private upTo(ids: Uint32Array, a: number, b: number, share: number): number { if (share >= 1) return b; const k = this.rank, lim = share * 256; while (a < b) { const m = (a + b) >> 1; if (k[ids[m]] < lim) a = m + 1; else b = m; } return a; }
  /** Make new lists of what is drawn. */
  show(): void { this.held.drop(); for (const k of this.cast) k.at.x = 1e9; this.proxyAt.x = 1e9; CAST.still++; }
  /** Put the plants that were added since the last time into chunks and blocks, and send them to the graphics card. */
  settle(): void {
    this.dirty = false; const from = this.grouped, n = (this.grouped = this.count), t = this.tab, c = this.one, M = this.kit.models, keys = new Map<number, number[]>(); if (n === from) return;
    for (const i of this.ranked(Uint32Array.from({ length: n - from }, (_, i) => from + i))) { const a = t[i * 4], cx = Math.floor(((a & 65535) / 16 - 1700) / CHUNK) + 512, cz = Math.floor(((a >>> 16) / 16 - 2300) / CHUNK) + 512, k = (M[t[i * 4 + 1] >>> 24].kind === 'tree' ? 0 : 1 << 20) + ((cx >> 2) * 256 + (cz >> 2)) * 16 + (cx & 3) * 4 + (cz & 3), l = keys.get(k); if (l) l.push(i); else keys.set(k, [i]); }
    const all = [...keys.keys()].sort((a, b) => a - b), c0 = this.nc, nc = (this.nc = c0 + all.length), ns = this.ns + new Set(all.map((k) => k >> 4)).size, cb = (this.cb = more(this.cb, nc * 4)), ci = (this.ci = more(this.ci, nc * 2)), sb = (this.sb = more(this.sb, ns * 4)), si = (this.si = more(this.si, ns * 5)); let o = from, s = this.ns - 1, last = -1; const B = new Float64Array(6); this.ns = ns;
    const ball = (out: Float32Array, i: number, b: Float64Array | number[]): void => { out[i] = (b[0] + b[3]) / 2; out[i + 1] = (b[1] + b[4]) / 2; out[i + 2] = (b[2] + b[5]) / 2; out[i + 3] = Math.hypot(b[3] - b[0], b[4] - b[1], b[5] - b[2]) / 2; }, close = (): void => { if (last < 0) return; ball(sb, s * 4, B); si[s * 5 + 1] = o - si[s * 5]; this.views.push(this.ranked(this.order.subarray(si[s * 5], o))); };
    all.forEach((k, i) => {
      const q = c0 + i;
      if (k >> 4 !== last) { close(); last = k >> 4; s++; si.set([o, 0, q, 0, k >> 20], s * 5); B.set([1e9, 1e9, 1e9, -1e9, -1e9, -1e9]); } si[s * 5 + 3]++;
      const l = keys.get(k)!, b = [1e9, 1e9, 1e9, -1e9, -1e9, -1e9]; ci[q * 2] = o; ci[q * 2 + 1] = l.length; for (const i of l) { this.order[o++] = i; const a = this.read(i), r = M[c[a + 3]].rb * c[a + 4]; b[0] = Math.min(b[0], c[a] - r); b[3] = Math.max(b[3], c[a] + r); b[2] = Math.min(b[2], c[a + 2] - r); b[5] = Math.max(b[5], c[a + 2] + r); b[1] = Math.min(b[1], c[a + 1]); b[4] = Math.max(b[4], c[a + 1] + c[a + 8]); }
      ball(cb, q * 4, b); for (let i = 0; i < 3; i++) { B[i] = Math.min(B[i], b[i]); B[i + 3] = Math.max(B[i + 3], b[i + 3]); }
    }); close();
    const T = this.table; if (this.sent) for (let i = from; i < n; ) { const e = Math.min(n, (Math.floor(i / TREE_W) + 1) * TREE_W); T.addUpdateRange(i * 4, (e - i) * 4); i = e; } T.needsUpdate = true; if (this.vis.length < nc + ns) { const k = Math.ceil((nc + ns) * 1.3); this.vis = new Int32Array(k); this.dis = new Float32Array(k); this.seq = new Uint32Array(k); }
  }

  update(camera: THREE.PerspectiveCamera, focus: THREE.Vector3): void {
    if (this.dirty) { this.settle(); this.show(); } this.frame++; this.uPhase.value = (this.frame * 0.61803399) % 1; if (this.season.update(G.uEmSeason.value)) { this.impostors.season(); this.redraw = true; this.held.drop(); CAST.still++; for (const k of this.cast) k.at.x = 1e9; }
    camera.updateMatrixWorld(); const e = camera.matrixWorld.elements, ex = e[12], ey = e[13], ez = e[14], pix = (2 * Math.tan((camera.fov * Math.PI) / 360)) / Math.max(1, this.high || this.renderer.domElement.height); this.uEye.value.set(ex, ey, ez, pix); this.uEyeCast.value.set(ex, ey, ez, 0); this.uView.value.copy(G.uEmSunDir.value);
    { const u = this.uFoot, r = this.rooted ? FOOT[this.q.tier][0] : 0; if (u.value !== r) { u.value = Math.min(r, u.value + 0.15); this.held.drop(); } } if (this.force !== this.forced) { this.forced = this.force; this.held.drop(); } if (this.glass !== this.glassed) { this.glassed = this.glass; this.held.drop(); }
    if (this.held.stale(camera)) {
      let l0 = this.q.trees.lod0 * this.fit, l1 = this.q.trees.lod1 * (0.5 + 0.5 * this.fit); const zoom = Math.min(3, Math.max(1, 0.9 / (camera.fov * 0.01745))); l0 *= zoom * (1 - 0.5 * Math.min(1, G.uEmSeason.value.w)); l1 *= zoom; /* bare twigs one by one are too fine to be seen from as far as leaves are: whole boughs take over earlier */ if (this.force === 0) l0 = l1 = 1e6; else if (this.force === 1) { l0 = 0.01; l1 = 1e6; } else if (this.force === 2) { l0 = 0.01; l1 = 0.02; } else if (this.glass) { l0 = Math.max(l0, this.glass / 0.86); l1 = Math.max(l1, l0 * 1.1); }
      const b0 = l0 * 0.14, b1 = l1 * 0.07; this.uLod.value.set(l0, b0, l1, b1); this.uThin.value = this.force === 2 ? 1e5 : THIN[this.q.tier] * zoom; this.uKeep.value = KEEP[this.q.tier] * (1 + 1.5 * Math.min(1, Math.max(0, (ey - focus.y - 12) / 30))); this.cull(ex, ey, ez, l0, b0, l1, b1, pix);
    }
    this.focus.copy(focus); if (this.redraw && !this.impostors.pending) this.refreshFar();
  }

  /** Lists of everything that the picture can show until the camera has moved or turned a little, see Hold. */
  private cull(ex: number, ey: number, ez: number, l0: number, b0: number, l1: number, b1: number, pix: number): void {
    const held = this.held, R = held.room, T = held.turn, { cb, ci, sb, si, order, one: c, vis, dis, seq, key, tmp, bucket } = this, room = this.farPool.capacity, keep = this.uKeep.value, models = this.kit.models, far = this.farPool.data, kScale = BUCKETS / Math.sqrt(l1 * 1.05 + 1), end = this.uSmallEnd.value + R, wide = 1 / this.uWide.value, near1 = l1 / wide + 1 + R, split = Math.max(240, near1), thin = this.uThin.value ** 2, many = (d: number): number => Math.max(keep, thin / Math.max(1, d - R) ** 2); let nv = 0, nf = 0, nl = 0, nt = 0, ns = 0, near = 0, dMax = 1;
    // distant blocks that lie wholly in the picture are taken as they are, all others chunk by chunk
    for (let s = 0, o = 0, i = 0; s < this.ns; s++, o += 4, i += 5) {
      const x = sb[o], y = sb[o + 1], z = sb[o + 2], r = sb[o + 3], dx = x - ex, dy = y - ey, dz = z - ez, d = Math.sqrt(dx * dx + dy * dy + dz * dz), small = si[i + 4]; if (small && d - r > end) continue; const t = held.side(x, y, z, r + 2 + R + d * T); if (t < 0) continue;
      if (t > 0 && d - r > split && !small) { if (d > dMax) dMax = d; dis[nv] = d; vis[nv++] = -s - 1; continue; }
      for (let q = si[i + 2], z1 = q + si[i + 3], a = q * 4; q < z1; q++, a += 4) { const kx = cb[a], ky = cb[a + 1], kz = cb[a + 2], kr = cb[a + 3], ax = kx - ex, ay = ky - ey, az = kz - ez, k = Math.sqrt(ax * ax + ay * ay + az * az); if ((small && k - kr > end) || (t === 0 && held.side(kx, ky, kz, kr + 2 + R + k * T) < 0)) continue; if (k > dMax) dMax = k; dis[nv] = k; vis[nv++] = q; }
    }
    // front to back, by counting sort
    bucket.fill(0); const cs = (BUCKETS - 1) / Math.sqrt(dMax); for (let i = 0; i < nv; i++) bucket[((Math.sqrt(dis[i]) * cs) | 0) + 1]++; for (let i = 1; i <= BUCKETS; i++) bucket[i] += bucket[i - 1]; for (let i = 0; i < nv; i++) seq[bucket[(Math.sqrt(dis[i]) * cs) | 0]++] = i;
    const foot = this.footPool, footEnd = this.uFoot.value > 0 ? this.uFoot.value + R + 0.5 : 0; let nk = 0; const tubes = this.tubePool, sticks = this.stickPool, cap = this.leafPool.capacity - 8, from = l1 - b1;
    for (let v = 0; v < nv; v++) {
      const at = seq[v], k = vis[at]; if (k < 0) { const w = this.views[-k - 1], m = Math.min(room - nf, this.upTo(w, 0, w.length, many(dis[at] - sb[(-k - 1) * 4 + 3]))); if (m === w.length) { far.set(w, nf); nf += m; } else for (let i = 0; i < m; i++) far[nf++] = w[i]; continue; }
      const start = ci[k * 2], stop = start + ci[k * 2 + 1]; if (dis[at] - cb[k * 4 + 3] > near1) { for (let i = start, m = Math.min(start + room - nf, this.upTo(order, start, stop, many(dis[at] - cb[k * 4 + 3]))); i < m; i++) far[nf++] = order[i]; continue; }
      for (let i = start; i < stop; i++) {
        const id = order[i], a = this.read(id), m = models[c[a + 3]], H = c[a + 8], x = c[a], y = c[a + 1], w = c[a + 2], r = c[a + 9], my = y + H * 0.5, ax = x - ex, ay = my - ey, az = w - ez, d3 = Math.sqrt(ax * ax + ay * ay + az * az), tree = m.kind === 'tree', sm = tree ? Math.min(1, Math.max(wide, 8 / Math.max(m.R * c[a + 4], m.H * c[a + 5] * 0.36))) : SMALL; if ((d3 + R) * sm > from && nf < room) far[nf++] = id; if ((d3 - R) * sm >= l1) continue; const t = held.side(x, my, w, r + R + d3 * T); if (t < 0) continue; near++;
        const sx = c[a + 4], sy = c[a + 5], cs2 = c[a + 6], sn = c[a + 7], whole = t > 0 || (d3 > r + 6 && d3 > 45), yb = m.b8 * m.H, yt = c[a + 10], k0 = c[a + 11], k1 = c[a + 12], hi = Math.max(sx, sy * k1), lo = Math.max(hi, sy * k0), nTwig = m.nt;
        // shrubs: all their cards near by, fewer and larger ones farther away
        const f0 = l0 * FEW_AT, f1 = f0 - 1.6 * b0 * FEW_AT, p1 = tree || d3 + r + R > f1 ? 1 : 0;
        for (let pass = tree || d3 - r - R >= f0 ? 1 : 0; pass <= p1; pass++) for (let j = 0, q = 0, g = tree || !pass ? m.groups : m.few; q < g.length; j++, q += 4) {
          if (nl > cap) break; const gx = g[q] * sx, gz = g[q + 2] * sx, gy = g[q + 1], px = x + cs2 * gx + sn * gz, py = y + (gy < yb ? gy * k0 : yt + (gy - yb) * k1) * sy, pz = w + cs2 * gz - sn * gx, gr = g[q + 3] * (gy - g[q + 3] < yb ? lo : hi) * 1.1 + 0.3, ux = px - ex, uy = py - ey, uz = pz - ez, d = Math.sqrt(ux * ux + uy * uy + uz * uz); if (!whole && held.side(px, py, pz, gr + R + d * T) < 0) continue; const bk = Math.min(BUCKETS - 1, (Math.sqrt(d) * kScale) | 0);
          if (tree) {
            if (d - gr - R < l0) { for (let t = 0; t < nTwig; t++) { tmp[nl * 2] = id; tmp[nl * 2 + 1] = m.twig0 + (j * nTwig + t) * 16; key[nl++] = bk; } if (ns < sticks.capacity) sticks.put(ns++, id, m.stick0 + j * 16); }
            if (d + gr + R > l0 - b0) { tmp[nl * 2] = id; tmp[nl * 2 + 1] = m.card0 + j * 16; key[nl++] = bk; }
          } else if (pass ? d + gr + R > f1 : d - gr - R < f0) { tmp[nl * 2] = id; tmp[nl * 2 + 1] = (pass ? m.few0 : m.card0) + j * 16; key[nl++] = bk; }
        }
        const up = Math.max(0, y - ey, ey - y - H), dw = Math.max(0.1, Math.sqrt(ax * ax + az * az + up * up) - R), rs = Math.sqrt(sx * sy), G2 = m.tubes + m.ribbons, close = dw < l0 * 1.4, thin = (pix * dw * 0.22) / rs, rad = m.rad; if (foot && tree && dw < footEnd) for (let j = 0; j < m.feet.length && nk < foot.capacity; j++) foot.put(nk++, id, m.feet[j]); for (let j = 0; j < G2; j++) { if (rad[j] < thin) break; if (j < m.tubes && close && nt < tubes.capacity) tubes.put(nt++, id, m.wood0 + j * 16); else if (ns < sticks.capacity) sticks.put(ns++, id, m.wood0 + j * 16); }
      }
    }
    // leaves front to back: whatever is hidden fails the depth test before its texture is read
    bucket.fill(0); for (let i = 0; i < nl; i++) bucket[key[i] + 1]++; for (let i = 1; i <= BUCKETS; i++) bucket[i] += bucket[i - 1]; const out = this.leafPool.data; for (let i = 0; i < nl; i++) { const o = bucket[key[i]]++; out[o * 2] = tmp[i * 2]; out[o * 2 + 1] = tmp[i * 2 + 1]; }
    this.leafPool.flush(nl); foot?.flush(nk); tubes.flush(nt); sticks.flush(ns); this.farPool.flush(nf); const u = this.stats; u.near = near; u.far = nf; u.leafGroups = nl; u.woodGroups = nt + ns; u.tris = nl * 64 + nk * 384 + nt * 256 + ns * 64 + nf * 4; u.fit = this.fit; u.culls++;
    const load = (nl * 32 + nt * 256 + ns * 64) / (this.q.light && this.q.tier === 'ultra' ? LIGHT : CAP[this.q.tier]); if (this.force < 0) this.fit = Math.min(1, Math.max(0.35, this.fit * Math.pow(load > 1 ? 0.985 : load < 0.9 ? 1.006 : 1, Math.min(8, held.frames))));
  }

  /** Lists for the shadow maps, made just before the maps are drawn: then the lights stand where they will be, also after a jump. They change only when a map has moved or the sun has turned. */
  private casters(due: THREE.DirectionalLight[]): void {
    let near = false, wide = false, focus = this.focus; for (const l of due) if (l.shadow && (l.shadow.needsUpdate || l.shadow.autoUpdate)) { if (l.shadow.camera.layers.isEnabled(LAYER_SHADOW_PROXY)) wide = true; else near = true; } if (!near && !wide) return;
    const dir = G.uEmSunDir.value, X = this.lightX, Y = this.lightY, { one: c, order, cb, ci: span, sb, si } = this, models = this.kit.models; X.set(dir.z, 0, -dir.x); if (X.lengthSq() < 1e-6) X.set(1, 0, 0); X.normalize(); Y.crossVectors(dir, X); const run = Math.min(170, 40 / Math.max(Math.tan(Math.asin(Math.min(0.999, Math.max(0.05, dir.y)))), 0.05)); let tris = 0; const leafy = 1 - Math.min(1, G.uEmSeason.value.w * 1.5); // under leaves nobody sees the shadow of a branch thinner than a dot of the map
    if (near) this.cast.forEach((k, ci) => {
      if (ci >= this.q.shadows.cascades) { k.nLeaf = k.nWood = 0; return; } const L = (this.lights[ci] ??= (this.scene.getObjectByName(`sun-cascade-${ci}`) as THREE.DirectionalLight | undefined) ?? null), slack = ci ? 4.5 : 1.8, at = L ? L.target.position : focus; if (L) { k.half = L.shadow.camera.right; if (!L.shadow.needsUpdate && !L.shadow.autoUpdate) return; } tris += k.nLeaf * 32 + k.nWood * 64;
      if (Math.hypot(at.x - k.at.x, at.z - k.at.z) < slack * 0.7 && k.dir.dot(dir) > 0.99999) return; k.at.copy(at); k.dir.copy(dir); const h = k.half + slack; let nl = 0, nw = 0; const thin = ci ? 0.02 + 0.016 * leafy : 0.006 + 0.005 * leafy, reach = h * 1.5 + run;
      for (let s = 0; s < this.ns; s++) if (Math.abs(sb[s * 4] - at.x) <= reach + sb[s * 4 + 3] && Math.abs(sb[s * 4 + 2] - at.z) <= reach + sb[s * 4 + 3]) for (let q = si[s * 5 + 2], q1 = q + si[s * 5 + 3]; q < q1; q++) {
        if (Math.abs(cb[q * 4] - at.x) > reach + cb[q * 4 + 3] || Math.abs(cb[q * 4 + 2] - at.z) > reach + cb[q * 4 + 3]) continue;
        for (let i = span[q * 2], z = i + span[q * 2 + 1]; i < z; i++) {
          const id = order[i], a = this.read(id), m = models[c[a + 3]], H = c[a + 8], x = c[a] - at.x, y = c[a + 1] + H * 0.5 - at.y, w = c[a + 2] - at.z, r = c[a + 9]; if (Math.abs(x * X.x + y * X.y + w * X.z) > h + r || Math.abs(x * Y.x + y * Y.y + w * Y.z) > h + r) continue;
          const sx = c[a + 4], sy = c[a + 5], cs = c[a + 6], sn = c[a + 7], tree = m.kind === 'tree', g = tree ? m.groups : m.few, card0 = tree ? m.card0 : m.few0, yb = m.b8 * m.H, yt = c[a + 10], k0 = c[a + 11], k1 = c[a + 12], hi = Math.max(sx, sy * k1), lo = Math.max(hi, sy * k0), sm = Math.max(sx, sy); for (let j = 0, o = 0; o < g.length && nl < k.leaf.capacity; j++, o += 4) { const gx = g[o] * sx, gz = g[o + 2] * sx, gy = g[o + 1], px = x + cs * gx + sn * gz, py = c[a + 1] - at.y + (gy < yb ? gy * k0 : yt + (gy - yb) * k1) * sy, pz = w + cs * gz - sn * gx, gr = g[o + 3] * (gy - g[o + 3] < yb ? lo : hi) + 0.3; if (Math.abs(px * X.x + py * X.y + pz * X.z) > h + gr || Math.abs(px * Y.x + py * Y.y + pz * Y.z) > h + gr) continue; k.leaf.put(nl++, id, card0 + j * 16); }
          for (let j = 0; j < m.tubes + m.ribbons && nw < k.wood.capacity; j++) { if (m.rad[j] * sm < thin) break; k.wood.put(nw++, id, m.wood0 + j * 16); }
        }
      }
      k.leaf.flush(nl); k.wood.flush(nw); k.nLeaf = nl; k.nWood = nw;
    });
    if (near) this.stats.shadowTris = tris; if (!wide) return; if (this.q.shadows.cascades < 3) { this.nProxy[0] = this.nProxy[1] = 0; return; } // the map of the sun does the rest, see src/render/sunMap.ts
    const far = this.farLight ??= (this.scene.getObjectByName('sun-cascade-2') as THREE.DirectionalLight | undefined) ?? null; if (far) focus = far.target.position;
    if (Math.hypot(focus.x - this.proxyAt.x, focus.z - this.proxyAt.z) > 8) { // far cascades: one picture per plant, facing the light
      this.proxyAt.copy(focus); const M = this.kit.models, t = this.tab, max = this.q.shadows.cascades > 3 ? 1 : 0, out: number[] = []; this.nProxy[0] = this.nProxy[1] = 0;
      for (let pass = 0; pass <= max; pass++) { const R0 = pass ? 150 * 1.42 + 15 + run : 0, R1 = (pass ? 560 : 150) * 1.42 + 15 + run; for (let s = 0; s < this.ns; s++) { const small = si[s * 5 + 4], x = sb[s * 4] - focus.x, y = sb[s * 4 + 2] - focus.z; if ((small && pass) || Math.sqrt(x * x + y * y) - sb[s * 4 + 3] > (small ? 160 : R1 + 40)) continue; for (let q = si[s * 5 + 2], q1 = q + si[s * 5 + 3]; q < q1; q++) { const u = cb[q * 4] - focus.x, w = cb[q * 4 + 2] - focus.z, d = Math.sqrt(u * u + w * w); if (d >= R1 || (pass && d < R0) || (small && d > 120)) continue; for (let i = span[q * 2], z = i + span[q * 2 + 1]; i < z; i++) { const o = order[i] * 4; if (!pass || M[t[o + 1] >>> 24].H * ((t[o + 2] >>> 12) & 4095) > 1536) out.push(order[i]); } } } this.nProxy[pass] = out.length; }
      if (!max) this.nProxy[1] = out.length; this.proxyPool.need(Math.ceil(out.length * 1.3)); this.proxyPool.data.set(out); this.proxyPool.flush(out.length); this.redraw = true;
    }
  }
  /** Trunks, boughs and leaves round a lamp and below it, for its picture straight down (src/render/lamps.ts). */
  private roundLamp({ at, reach, tan }: LampShot): void {
    const { one: c, order, cb, ci: span, sb, si, lamp: L } = this, models = this.kit.models, leafy = 1 - Math.min(1, G.uEmSeason.value.w * 1.5), thin = 0.012 + 0.008 * leafy, wide = tan * 1.42; let nl = 0, nw = 0;
    for (let s = 0; s < this.ns; s++) if (Math.hypot(sb[s * 4] - at.x, sb[s * 4 + 2] - at.z) <= reach + sb[s * 4 + 3]) for (let q = si[s * 5 + 2], q1 = q + si[s * 5 + 3]; q < q1; q++) {
      if (Math.hypot(cb[q * 4] - at.x, cb[q * 4 + 2] - at.z) > reach + cb[q * 4 + 3]) continue;
      for (let i = span[q * 2], z = i + span[q * 2 + 1]; i < z; i++) {
        const id = order[i], a = this.read(id), m = models[c[a + 3]], H = c[a + 8], x = c[a] - at.x, y = c[a + 1] - at.y, w = c[a + 2] - at.z, r = Math.max(m.rb, m.rc) * c[a + 4], d = Math.hypot(x, w); if (H < 0.3 || y > -0.35 || d - r > reach || d - r > -y * wide) continue;
        const sx = c[a + 4], sy = c[a + 5], cs = c[a + 6], sn = c[a + 7], tree = m.kind === 'tree', g = tree ? m.groups : m.few, card0 = tree ? m.card0 : m.few0, yb = m.b8 * m.H, yt = c[a + 10], k0 = c[a + 11], k1 = c[a + 12], hi = Math.max(sx, sy * k1), lo = Math.max(hi, sy * k0), sm = Math.max(sx, sy);
        for (let j = 0, o = 0; o < g.length && nl < L.leaf.capacity; j++, o += 4) { const gx = g[o] * sx, gz = g[o + 2] * sx, gy = g[o + 1], gr = g[o + 3] * (gy - g[o + 3] < yb ? lo : hi) + 0.3, below = gr - y - (gy < yb ? gy * k0 : yt + (gy - yb) * k1) * sy; if (below < 0.35) continue; const e = Math.hypot(x + cs * gx + sn * gz, w + cs * gz - sn * gx) - gr; if (e < reach && e < below * wide) L.leaf.put(nl++, id, card0 + j * 16); }
        if (d < reach) for (let j = 0; j < m.tubes + m.ribbons && nw < L.wood.capacity; j++) { if (m.rad[j] * sm < thin) break; L.wood.put(nw++, id, m.wood0 + j * 16); }
      }
    } L.leaf.flush(nl); L.wood.flush(nw); L.nLeaf = nl; L.nWood = nw;
  }
  /** The far shadow maps are drawn rarely; ask for a new one when what they show has changed. */
  private refreshFar(): void { this.redraw = false; for (const i of [2, 3]) { const l = this.scene.getObjectByName(`sun-cascade-${i}`) as THREE.DirectionalLight | undefined; if (l) l.shadow.needsUpdate = true; } }
  dispose(): void { LAMP_LISTS.splice(LAMP_LISTS.indexOf(this.lampLists), 1); this.scene.remove(this.group); }
}
