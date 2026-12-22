import * as THREE from 'three';
import type { QualitySettings } from '../../core/types.ts';
import { G, LAYER_SHADOW_PROXY } from '../../render/globals.ts';
import { dataTexture, type Kit } from './data.ts';
import { Impostors } from './impostor.ts';
import { groupGeometry, quadGeometry, stripGeometry, type Pool } from './pool.ts';
import { SeasonTable } from './season.ts';
import { IMP_CUT_FRAG, IMP_FRAG, IMP_VERT, LEAF_CUT_FRAG, LEAF_FRAG, LEAF_VERT, litUniforms, SMALL, TREE_W, WOOD_CUT_FRAG, WOOD_FRAG, WOOD_VERT } from './shaders.ts';
import { sway } from './sway.ts';

/** One plant in world units. sx scales the crown, sy the height, leaf the leaf size; crowd 0 alone … 1 closed wood; seed 0…1; base = height of the crown base / height of the tree, 0 or absent as the model was grown. */
export interface Plant { x: number; y: number; z: number; model: number; yaw: number; sx: number; sy: number; leaf: number; crowd: number; seed: number; base?: number }
export interface PlantStats { near: number; far: number; leafGroups: number; woodGroups: number; tris: number; shadowTris: number; fit: number; /** times that the lists were made */ culls: number }

const CHUNK = 40, BUCKETS = 96, F = 13; // floats per plant in the table on the CPU
/** The lists of what is drawn stay as they are until the camera has moved this far (metres) or turned this far (sine, cosine of the angle); every test leaves that much room. */
const ROOM = 0.6, TURN = [Math.sin(0.044), Math.cos(0.040)], NO_TURN = [Math.sin(0.006), Math.cos(0.004)];
/** Shrubs farther away than this many metres are not drawn. */
const SMALL_END = { low: 130, medium: 230, high: 330, ultra: 480 };
/** Broad crowns stand as models so many times farther than others: a flat picture has no room to bulge towards the viewer. */
const WIDE = { low: 1.5, medium: 1.15, high: 1, ultra: 1 };
/** Triangles that the detailed plants may cost per tier before the detail distances shrink a little. */
const CAP = { low: 90e3, medium: 170e3, high: 420e3, ultra: 1.1e6 };

/** All trees and shrubs: tables on the GPU, visibility and detail on the CPU, a dozen draw calls. */
export class PlantField {
  readonly table: THREE.DataTexture; private tab: Float32Array; private cpu: Float32Array; count = 0; readonly capacity: number; readonly season: SeasonTable; readonly impostors: Impostors; /** Tables and pictures that every shader of the plants reads. */ readonly shared: Record<string, THREE.IUniform>; readonly group = new THREE.Group(); readonly stats: PlantStats = { near: 0, far: 0, leafGroups: 0, woodGroups: 0, tris: 0, shadowTris: 0, fit: 1, culls: 0 };
  /** Debug: force a detail level (0 twigs, 1 boughs, 2 pictures). */ force = -1;
  private order!: Uint32Array; private dirty = true;
  /** Chunks, and blocks of 4 × 4 of them: x, y, z, radius of a ball round their plants | first plant, number of plants, first chunk, number of chunks, 1 for shrubs. */
  private cb = new Float32Array(0); private ci = new Int32Array(0); private sb = new Float32Array(0); private si = new Int32Array(0); private views: Uint32Array[] = []; private ns = 0;
  private held = { x: 1e9, y: 0, z: 0, m: new Float64Array(11), room: 0, cos: 2, frame: 0, force: -1 };
  private leafPool: Pool; private tubePool: Pool; private stickPool: Pool; private farPool: Pool; private proxyPool: Pool; private cast: { leaf: Pool; wood: Pool; half: number; at: THREE.Vector3; dir: THREE.Vector3; nLeaf: number; nWood: number }[] = [];
  private uEye = { value: new THREE.Vector4() }; private uEyeCast = { value: new THREE.Vector4() }; private uLod = { value: new THREE.Vector4() }; private uPhase = { value: 0 }; private uStep = { value: 0.016 }; private uMotion = { value: 0 }; private uSmallEnd = { value: 230 }; private uWide = { value: 1 }; private last = 0; private uView = { value: new THREE.Vector3(0, 1, 0) };
  private key: Uint8Array; private tmp: Uint32Array; private bucket = new Uint32Array(BUCKETS + 1); private vis: Int32Array; private dis: Float32Array; private seq: Uint32Array; private frustum = new THREE.Frustum(); private pv = new THREE.Matrix4(); private frame = 0; private q: QualitySettings; private proxyAt = new THREE.Vector3(1e9, 0, 0); private nProxy = [0, 0]; private lightX = new THREE.Vector3(); private lightY = new THREE.Vector3(); private lights: (THREE.DirectionalLight | null)[] = [null, null]; private lit: THREE.ShaderMaterial[] = []; private fit = 1;
  private planes = new Float32Array(24); private redraw = false; private farLight: THREE.DirectionalLight | null = null;

  constructor(private renderer: THREE.WebGLRenderer, private scene: THREE.Scene, readonly kit: Kit, q: QualitySettings, capacity: number) {
    this.q = { ...q }; const M = kit.models.length, rows = Math.ceil((capacity + M) / TREE_W); this.capacity = capacity; this.tab = new Float32Array(rows * TREE_W * 8); this.cpu = new Float32Array(capacity * F); this.table = dataTexture(this.tab, TREE_W * 2, rows);
    kit.models.forEach((_, i) => this.tab.set([0, 0, 0, i, 1, 1, 1, 0.5], (capacity + i) * 8)); this.season = new SeasonTable(kit); this.season.update(G.uEmSeason.value, true);
    const shared = (this.shared = { tGeo: { value: kit.geo }, tTree: { value: this.table }, tModel: { value: kit.model }, tSpec: { value: this.season.texture }, tTile: { value: kit.tile }, tLeaf: { value: kit.leaf }, tLeafN: { value: kit.leafN }, tBark: { value: kit.barkTex }, tBarkN: { value: kit.barkN } });
    this.impostors = new Impostors(renderer, kit, this.pictureSize(), shared, capacity); const own = { ...shared, uEye: this.uEye, uLod: this.uLod, uPhase: this.uPhase, uStep: this.uStep, uMotion: this.uMotion, uSmallEnd: this.uSmallEnd, uWide: this.uWide, uView: this.uView, uTurn: { value: 1.2 }, tImpA: this.impostors.uA, tImpB: this.impostors.uB }, castU = { ...G, ...own, uEye: this.uEyeCast };
    const big = 60000; this.key = new Uint8Array(big); this.tmp = new Uint32Array(big * 2); this.vis = new Int32Array(1); this.dis = new Float32Array(1); this.seq = new Uint32Array(1);
    this.leafPool = groupGeometry(big); this.tubePool = stripGeometry(4, 4000); this.stickPool = stripGeometry(1, 24000); this.farPool = quadGeometry(capacity); this.proxyPool = quadGeometry(capacity);

    const mat = (name: string, vertexShader: string, fragmentShader: string, o: Partial<THREE.ShaderMaterialParameters>, lit = true) => { const m = new THREE.ShaderMaterial({ name, vertexShader, fragmentShader, uniforms: lit ? litUniforms(own) : { ...G, ...own }, side: THREE.DoubleSide, lights: lit, ...o }); if (lit) this.lit.push(m); return m; };
    const mesh = (name: string, p: Pool, m: THREE.Material, order: number) => { const o = new THREE.Mesh(p.geometry, m); o.name = name; o.frustumCulled = false; o.renderOrder = order; o.matrixAutoUpdate = false; o.receiveShadow = true; this.group.add(o); return o; }, taps = this.taps();
    mesh('plant-wood', this.tubePool, mat('plant-wood', WOOD_VERT({ strips: 4 }), WOOD_FRAG, { defines: { WOOD_TAPS: taps.wood } }), -9); mesh('plant-sticks', this.stickPool, mat('plant-sticks', WOOD_VERT({ strips: 1 }), WOOD_FRAG, { defines: { WOOD_TAPS: taps.leaf } }), -8);
    mesh('plant-leaf-depth', this.leafPool, mat('plant-leaf-depth', LEAF_VERT({ pre: true }), LEAF_CUT_FRAG, { colorWrite: false }, false), -7); mesh('plant-leaf', this.leafPool, mat('plant-leaf', LEAF_VERT({}), LEAF_FRAG, { depthWrite: false, polygonOffset: true, polygonOffsetFactor: -0.6, polygonOffsetUnits: -6, defines: { LEAF_TAPS: taps.leaf } }), -6);
    mesh('plant-far', this.farPool, mat('plant-far', IMP_VERT({}), IMP_FRAG, {}), -5);

    // Shadow casters. They exist only for the shadow maps: the camera pass draws them with zero instances.
    const depth = (name: string, vertexShader: string, fragmentShader: string, defines = {}) => { const m = new THREE.ShaderMaterial({ name, vertexShader, fragmentShader, uniforms: castU, side: THREE.DoubleSide, defines }); return m; }, blank = new THREE.MeshBasicMaterial({ name: 'plant-blank', colorWrite: false, depthWrite: false, side: THREE.DoubleSide });
    const caster = (name: string, p: Pool, m: THREE.Material, n: (half: number) => number) => { const o = mesh(name, p, blank, 0); o.castShadow = true; o.receiveShadow = false; o.customDepthMaterial = m; o.onBeforeRender = () => { p.geometry.instanceCount = 0; }; o.onBeforeShadow = (_r, _o, _c, cam) => { p.geometry.instanceCount = n((cam as THREE.OrthographicCamera).right); }; return o; };
    const leafDepth = depth('plant-leaf-cast', LEAF_VERT({ caster: true }), LEAF_CUT_FRAG, { SOLID: 1 }), woodDepth = depth('plant-wood-cast', WOOD_VERT({ strips: 1, caster: true }), WOOD_CUT_FRAG);
    for (const [i, half] of [[0, 11], [1, 42]] as const) { const c = { leaf: groupGeometry(i ? 12000 : 3000), wood: stripGeometry(1, i ? 6000 : 1500), half, at: new THREE.Vector3(1e9, 0, 0), dir: new THREE.Vector3(), nLeaf: 0, nWood: 0 }; this.cast.push(c); caster(`plant-leaf-cast-${i}`, c.leaf, leafDepth, (h) => (Math.abs(h - half) < 1 ? c.nLeaf : 0)); caster(`plant-wood-cast-${i}`, c.wood, woodDepth, (h) => (Math.abs(h - half) < 1 ? c.nWood : 0)); }
    const proxy = caster('plant-proxy', this.proxyPool, depth('plant-proxy', IMP_VERT({ caster: true }), IMP_CUT_FRAG), (h) => (h < 200 ? this.nProxy[0] : this.nProxy[1])); proxy.layers.set(LAYER_SHADOW_PROXY);
    scene.add(this.group); this.setQuality(q);
  }
  private taps(): { leaf: number; wood: number } { const t = this.q.shadows.taps; return { leaf: t >= 9 ? 4 : 1, wood: t }; }
  /** Pixels per metre of the pictures: what the screen shows of a tree where the pictures begin. */
  private pictureSize(): number { return { low: 7, medium: 9, high: 10, ultra: 11 }[this.q.tier]; }

  setQuality(q: QualitySettings): void {
    this.q = { ...q, trees: { ...q.trees }, shadows: { ...q.shadows } }; const t = this.taps(); this.fit = 1; this.held.cos = 2; this.uSmallEnd.value = SMALL_END[q.tier]; this.uWide.value = WIDE[q.tier]; for (const m of this.lit) { const d = m.defines as Record<string, number>, want = 'WOOD_TAPS' in d ? (m.name === 'plant-wood' ? t.wood : t.leaf) : t.leaf, k = 'WOOD_TAPS' in d ? 'WOOD_TAPS' : 'LEAF_TAPS'; if (k in d && d[k] !== want) { d[k] = want; m.needsUpdate = true; } }
    this.impostors.refresh(this.pictureSize()); for (const c of this.cast) c.at.x = 1e9; this.proxyAt.x = 1e9; this.farLight = null; this.lights = [null, null];
  }

  /** Append plants. Returns the id of the first. */
  add(list: Iterable<Plant>): number {
    const first = this.count; for (const p of list) {
      if (this.count >= this.capacity) break; const i = this.count++, m = this.kit.models[p.model], yb = m.b8 * m.H, low = p.base ? Math.max(1, Math.round(Math.min(0.9, p.base) * 255)) : 0, yt = low ? (low / 255) * m.H : yb, k0 = yt / Math.max(yb, 0.01), k1 = (m.H - yt) / Math.max(m.H - yb, 0.01); this.tab.set([p.x, p.y, p.z, p.model + ((p.yaw / (2 * Math.PI)) % 1 + 1) % 1 * 0.9999, p.sx, p.sy, Math.min(1.99, p.leaf) + 2 * low, Math.round(Math.min(1, Math.max(0, p.crowd)) * 255) + Math.min(0.999, Math.max(0.001, p.seed))], i * 8);
      const H = (yt + (m.hb - yb) * k1) * p.sy, r = m.rb * p.sx; this.cpu.set([p.x, p.y, p.z, p.model, p.sx, p.sy, Math.cos(p.yaw), Math.sin(p.yaw), H, Math.max(r, H * 0.5) * 1.02 + (H > r * 2 ? 0 : 0.3), yt, k0, k1], i * F);
    }
    this.dirty = true; return first;
  }
  private arrange(): void {
    this.dirty = false; this.held.cos = 2; const n = this.count, c = this.cpu, M = this.kit.models, keys = new Map<number, number[]>();
    for (let i = 0; i < n; i++) { const cx = Math.floor(c[i * F] / CHUNK) + 512, cz = Math.floor(c[i * F + 2] / CHUNK) + 512, k = (M[c[i * F + 3]].kind === 'tree' ? 0 : 1 << 20) + ((cx >> 2) * 256 + (cz >> 2)) * 16 + (cx & 3) * 4 + (cz & 3), l = keys.get(k); if (l) l.push(i); else keys.set(k, [i]); }
    const all = [...keys.keys()].sort((a, b) => a - b), ns = new Set(all.map((k) => k >> 4)).size, cb = (this.cb = new Float32Array(all.length * 4)), ci = (this.ci = new Int32Array(all.length * 2)), sb = (this.sb = new Float32Array(ns * 4)), si = (this.si = new Int32Array(ns * 5)); this.order = new Uint32Array(n); this.views = []; this.ns = ns; let o = 0, s = -1, last = -1; const B = new Float64Array(6);
    const ball = (out: Float32Array, i: number, b: Float64Array | number[]): void => { out[i] = (b[0] + b[3]) / 2; out[i + 1] = (b[1] + b[4]) / 2; out[i + 2] = (b[2] + b[5]) / 2; out[i + 3] = Math.hypot(b[3] - b[0], b[4] - b[1], b[5] - b[2]) / 2; }, close = (): void => { if (s < 0) return; ball(sb, s * 4, B); si[s * 5 + 1] = o - si[s * 5]; this.views.push(this.order.subarray(si[s * 5], o)); };
    all.forEach((k, q) => {
      if (k >> 4 !== last) { close(); last = k >> 4; s++; si.set([o, 0, q, 0, k >> 20], s * 5); B.set([1e9, 1e9, 1e9, -1e9, -1e9, -1e9]); } si[s * 5 + 3]++;
      const l = keys.get(k)!, b = [1e9, 1e9, 1e9, -1e9, -1e9, -1e9]; ci[q * 2] = o; ci[q * 2 + 1] = l.length; for (const i of l) { this.order[o++] = i; const a = i * F, r = M[c[a + 3]].rb * c[a + 4]; b[0] = Math.min(b[0], c[a] - r); b[3] = Math.max(b[3], c[a] + r); b[2] = Math.min(b[2], c[a + 2] - r); b[5] = Math.max(b[5], c[a + 2] + r); b[1] = Math.min(b[1], c[a + 1]); b[4] = Math.max(b[4], c[a + 1] + c[a + 8]); }
      ball(cb, q * 4, b); for (let i = 0; i < 3; i++) { B[i] = Math.min(B[i], b[i]); B[i + 3] = Math.max(B[i + 3], b[i + 3]); }
    }); close();
    this.table.needsUpdate = true; if (this.vis.length < all.length + ns) { this.vis = new Int32Array(all.length + ns); this.dis = new Float32Array(all.length + ns); this.seq = new Uint32Array(all.length + ns); } for (const k of this.cast) k.at.x = 1e9; this.proxyAt.x = 1e9;
  }
  /** Where a ball lies: -1 outside the picture, 0 partly inside, 1 inside. */
  private side(x: number, y: number, z: number, r: number): number { const p = this.planes; let m = 1e9; for (let i = 0; i < 20; i += 4) { const d = p[i] * x + p[i + 1] * y + p[i + 2] * z + p[i + 3]; if (d < -r) return -1; if (d < m) m = d; } return m > r ? 1 : 0; }

  update(camera: THREE.PerspectiveCamera, focus: THREE.Vector3): void {
    if (this.dirty) this.arrange(); this.frame++; this.uPhase.value = (this.frame * 0.61803399) % 1; { const t = performance.now(); this.uStep.value = Math.min(0.1, (t - this.last) / 1000); this.last = t; this.uMotion.value = sway.motionVectors ? 1 : 0; } if (this.season.update(G.uEmSeason.value)) { this.impostors.refresh(); this.redraw = true; } this.impostors.step(this.frame < 4 ? 99 : 1);
    camera.updateMatrixWorld(); const e = camera.matrixWorld.elements, ex = e[12], ey = e[13], ez = e[14], pix = (2 * Math.tan((camera.fov * Math.PI) / 360)) / Math.max(1, this.renderer.domElement.height), P = camera.projectionMatrix.elements, h = this.held, m = h.m; this.uEye.value.set(ex, ey, ez, pix); this.uEyeCast.value.set(ex, ey, ez, 0); this.uView.value.copy(G.uEmSunDir.value);
    // the angle between two directions of view, from the trace of the rotation that leads from one to the other
    const cos = (e[0] * m[0] + e[1] * m[1] + e[2] * m[2] + e[4] * m[3] + e[5] * m[4] + e[6] * m[5] + e[8] * m[6] + e[9] * m[7] + e[10] * m[8] - 1) / 2, dx = ex - h.x, dy = ey - h.y, dz = ez - h.z;
    if (cos < h.cos || dx * dx + dy * dy + dz * dz > h.room * h.room || Math.abs(P[0] - m[9]) + Math.abs(P[5] - m[10]) > 1e-3 || h.force !== this.force) {
      // whoever turns faster than the room allows gets a new list with every frame, and then a tight one
      const frames = Math.max(1, this.frame - h.frame), T = Math.acos(Math.min(1, Math.max(-1, cos))) / frames > 0.05 ? NO_TURN : TURN; h.x = ex; h.y = ey; h.z = ez; h.room = ROOM; h.cos = T[1]; h.frame = this.frame; h.force = this.force; m[0] = e[0]; m[1] = e[1]; m[2] = e[2]; m[3] = e[4]; m[4] = e[5]; m[5] = e[6]; m[6] = e[8]; m[7] = e[9]; m[8] = e[10]; m[9] = P[0]; m[10] = P[5];
      this.pv.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse); this.frustum.setFromProjectionMatrix(this.pv); const f = this.frustum.planes; for (let i = 0; i < 6; i++) { const k = (i === 4 ? 5 : i === 5 ? 4 : i) * 4, p = f[i]; this.planes[k] = p.normal.x; this.planes[k + 1] = p.normal.y; this.planes[k + 2] = p.normal.z; this.planes[k + 3] = p.constant; } // the far plane comes last and is not used
      let l0 = this.q.trees.lod0 * this.fit, l1 = this.q.trees.lod1 * (0.5 + 0.5 * this.fit); const zoom = Math.min(3, Math.max(1, 0.9 / (camera.fov * 0.01745))); l0 *= zoom; l1 *= zoom; if (this.force === 0) l0 = l1 = 1e6; else if (this.force === 1) { l0 = 0.01; l1 = 1e6; } else if (this.force === 2) { l0 = 0.01; l1 = 0.02; }
      const b0 = l0 * 0.14, b1 = l1 * 0.07; this.uLod.value.set(l0, b0, l1, b1); this.cull(ex, ey, ez, l0, b0, l1, b1, pix, ROOM, T[0], frames);
    }
    this.casters(focus); if (this.redraw && !this.impostors.pending) this.refreshFar();
  }

  /** Lists of everything that the picture can show until the camera has moved by R metres or turned by an angle with the sine T. */
  private cull(ex: number, ey: number, ez: number, l0: number, b0: number, l1: number, b1: number, pix: number, R: number, T: number, frames: number): void {
    const { cb, ci, sb, si, order, cpu: c, vis, dis, seq, key, tmp, bucket } = this, models = this.kit.models, far = this.farPool.data, kScale = BUCKETS / Math.sqrt(l1 * 1.05 + 1), end = this.uSmallEnd.value + R, wide = 1 / this.uWide.value, near1 = l1 / wide + 1 + R, split = Math.max(240, near1); let nv = 0, nf = 0, nl = 0, nt = 0, ns = 0, near = 0, dMax = 1;
    // distant blocks that lie wholly in the picture are taken as they are, all others chunk by chunk
    for (let s = 0, o = 0, i = 0; s < this.ns; s++, o += 4, i += 5) {
      const x = sb[o], y = sb[o + 1], z = sb[o + 2], r = sb[o + 3], dx = x - ex, dy = y - ey, dz = z - ez, d = Math.sqrt(dx * dx + dy * dy + dz * dz), small = si[i + 4]; if (small && d - r > end) continue; const t = this.side(x, y, z, r + 2 + R + d * T); if (t < 0) continue;
      if (t > 0 && d - r > split && !small) { if (d > dMax) dMax = d; dis[nv] = d; vis[nv++] = -s - 1; continue; }
      for (let q = si[i + 2], z1 = q + si[i + 3], a = q * 4; q < z1; q++, a += 4) { const kx = cb[a], ky = cb[a + 1], kz = cb[a + 2], kr = cb[a + 3], ax = kx - ex, ay = ky - ey, az = kz - ez, k = Math.sqrt(ax * ax + ay * ay + az * az); if ((small && k - kr > end) || (t === 0 && this.side(kx, ky, kz, kr + 2 + R + k * T) < 0)) continue; if (k > dMax) dMax = k; dis[nv] = k; vis[nv++] = q; }
    }
    // front to back, by counting sort
    bucket.fill(0); const cs = (BUCKETS - 1) / Math.sqrt(dMax); for (let i = 0; i < nv; i++) bucket[((Math.sqrt(dis[i]) * cs) | 0) + 1]++; for (let i = 1; i <= BUCKETS; i++) bucket[i] += bucket[i - 1]; for (let i = 0; i < nv; i++) seq[bucket[(Math.sqrt(dis[i]) * cs) | 0]++] = i;
    const tubes = this.tubePool, sticks = this.stickPool, cap = this.leafPool.capacity - 8, from = l1 - b1;
    for (let v = 0; v < nv; v++) {
      const at = seq[v], k = vis[at]; if (k < 0) { const w = this.views[-k - 1]; this.farPool.data.set(w, nf); nf += w.length; continue; }
      const start = ci[k * 2], stop = start + ci[k * 2 + 1]; if (dis[at] - cb[k * 4 + 3] > near1) { for (let i = start; i < stop; i++) far[nf++] = order[i]; continue; }
      for (let i = start; i < stop; i++) {
        const id = order[i], a = id * F, m = models[c[a + 3]], H = c[a + 8], x = c[a], y = c[a + 1], w = c[a + 2], r = c[a + 9], my = y + H * 0.5, ax = x - ex, ay = my - ey, az = w - ez, d3 = Math.sqrt(ax * ax + ay * ay + az * az), tree = m.kind === 'tree', sm = tree ? Math.min(1, Math.max(wide, 8 / (m.rc * c[a + 4]))) : SMALL; if ((d3 + R) * sm > from) far[nf++] = id; if ((d3 - R) * sm >= l1) continue; const t = this.side(x, my, w, r + R + d3 * T); if (t < 0) continue; near++;
        const sx = c[a + 4], sy = c[a + 5], cs2 = c[a + 6], sn = c[a + 7], g = m.groups, whole = t > 0 || (d3 > r + 6 && d3 > 45), yb = m.b8 * m.H, yt = c[a + 10], k0 = c[a + 11], k1 = c[a + 12], hi = Math.max(sx, sy * k1), lo = Math.max(hi, sy * k0), nTwig = m.nt;
        for (let j = 0, q = 0; q < g.length; j++, q += 4) {
          if (nl > cap) break; const gx = g[q] * sx, gz = g[q + 2] * sx, gy = g[q + 1], px = x + cs2 * gx + sn * gz, py = y + (gy < yb ? gy * k0 : yt + (gy - yb) * k1) * sy, pz = w + cs2 * gz - sn * gx, gr = g[q + 3] * (gy - g[q + 3] < yb ? lo : hi) * 1.1 + 0.3, ux = px - ex, uy = py - ey, uz = pz - ez, d = Math.sqrt(ux * ux + uy * uy + uz * uz); if (!whole && this.side(px, py, pz, gr + R + d * T) < 0) continue; const bk = Math.min(BUCKETS - 1, (Math.sqrt(d) * kScale) | 0);
          if (tree) {
            if (d - gr - R < l0) { for (let t = 0; t < nTwig; t++) { tmp[nl * 2] = id; tmp[nl * 2 + 1] = m.twig0 + (j * nTwig + t) * 16; key[nl++] = bk; } if (ns < sticks.capacity) sticks.put(ns++, id, m.stick0 + j * 16); }
            if (d + gr + R > l0 - b0) { tmp[nl * 2] = id; tmp[nl * 2 + 1] = m.card0 + j * 16; key[nl++] = bk; }
          } else { tmp[nl * 2] = id; tmp[nl * 2 + 1] = m.card0 + j * 16; key[nl++] = bk; }
        }
        const up = Math.max(0, y - ey, ey - y - H), dw = Math.max(0.1, Math.sqrt(ax * ax + az * az + up * up) - R), rs = Math.sqrt(sx * sy), G2 = m.tubes + m.ribbons, close = dw < l0 * 1.4, thin = (pix * dw * 0.22) / rs, rad = m.rad; for (let j = 0; j < G2; j++) { if (rad[j] < thin) break; if (j < m.tubes && close && nt < tubes.capacity) tubes.put(nt++, id, m.wood0 + j * 16); else if (ns < sticks.capacity) sticks.put(ns++, id, m.wood0 + j * 16); }
      }
    }
    // leaves front to back: whatever is hidden fails the depth test before its texture is read
    bucket.fill(0); for (let i = 0; i < nl; i++) bucket[key[i] + 1]++; for (let i = 1; i <= BUCKETS; i++) bucket[i] += bucket[i - 1]; const out = this.leafPool.data; for (let i = 0; i < nl; i++) { const o = bucket[key[i]]++; out[o * 2] = tmp[i * 2]; out[o * 2 + 1] = tmp[i * 2 + 1]; }
    this.leafPool.flush(nl); tubes.flush(nt); sticks.flush(ns); this.farPool.flush(nf); const u = this.stats; u.near = near; u.far = nf; u.leafGroups = nl; u.woodGroups = nt + ns; u.tris = nl * 64 + nt * 256 + ns * 64 + nf * 2; u.fit = this.fit; u.culls++;
    const load = (nl * 32 + nt * 256 + ns * 64) / CAP[this.q.tier]; if (this.force < 0) this.fit = Math.min(1, Math.max(0.35, this.fit * Math.pow(load > 1 ? 0.985 : load < 0.9 ? 1.006 : 1, Math.min(8, frames))));
  }

  /** Lists for the shadow maps. They change only when a cascade has moved or the sun has turned. */
  private casters(focus: THREE.Vector3): void {
    const dir = G.uEmSunDir.value, X = this.lightX, Y = this.lightY, { cpu: c, order, cb, ci: span, sb, si } = this, models = this.kit.models; X.set(dir.z, 0, -dir.x); if (X.lengthSq() < 1e-6) X.set(1, 0, 0); X.normalize(); Y.crossVectors(dir, X); const run = Math.min(170, 40 / Math.max(Math.tan(Math.asin(Math.min(0.999, Math.max(0.05, dir.y)))), 0.05)); let tris = 0;
    this.cast.forEach((k, ci) => {
      const L = (this.lights[ci] ??= (this.scene.getObjectByName(`sun-cascade-${ci}`) as THREE.DirectionalLight | undefined) ?? null), slack = ci ? 6 : 2.5, at = L ? L.target.position : focus; tris += k.nLeaf * 32 + k.nWood * 64;
      if (Math.hypot(at.x - k.at.x, at.z - k.at.z) < slack * 0.7 && k.dir.dot(dir) > 0.99999) return; k.at.copy(at); k.dir.copy(dir); const h = k.half + slack; let nl = 0, nw = 0; const thin = ci ? 0.02 : 0.006, reach = h * 1.5 + run;
      for (let s = 0; s < this.ns; s++) if (Math.abs(sb[s * 4] - at.x) <= reach + sb[s * 4 + 3] && Math.abs(sb[s * 4 + 2] - at.z) <= reach + sb[s * 4 + 3]) for (let q = si[s * 5 + 2], q1 = q + si[s * 5 + 3]; q < q1; q++) {
        if (Math.abs(cb[q * 4] - at.x) > reach + cb[q * 4 + 3] || Math.abs(cb[q * 4 + 2] - at.z) > reach + cb[q * 4 + 3]) continue;
        for (let i = span[q * 2], z = i + span[q * 2 + 1]; i < z; i++) {
          const id = order[i], a = id * F, m = models[c[a + 3]], H = c[a + 8], x = c[a] - at.x, y = c[a + 1] + H * 0.5 - at.y, w = c[a + 2] - at.z, r = c[a + 9]; if (Math.abs(x * X.x + y * X.y + w * X.z) > h + r || Math.abs(x * Y.x + y * Y.y + w * Y.z) > h + r) continue;
          const sx = c[a + 4], sy = c[a + 5], cs = c[a + 6], sn = c[a + 7], g = m.groups, yb = m.b8 * m.H, yt = c[a + 10], k0 = c[a + 11], k1 = c[a + 12], hi = Math.max(sx, sy * k1), lo = Math.max(hi, sy * k0), sm = Math.max(sx, sy); for (let j = 0, o = 0; o < g.length && nl < k.leaf.capacity; j++, o += 4) { const gx = g[o] * sx, gz = g[o + 2] * sx, gy = g[o + 1], px = x + cs * gx + sn * gz, py = c[a + 1] - at.y + (gy < yb ? gy * k0 : yt + (gy - yb) * k1) * sy, pz = w + cs * gz - sn * gx, gr = g[o + 3] * (gy - g[o + 3] < yb ? lo : hi) + 0.3; if (Math.abs(px * X.x + py * X.y + pz * X.z) > h + gr || Math.abs(px * Y.x + py * Y.y + pz * Y.z) > h + gr) continue; k.leaf.put(nl++, id, m.card0 + j * 16); }
          for (let j = 0; j < m.tubes + m.ribbons && nw < k.wood.capacity; j++) { if (m.rad[j] * sm < thin) break; k.wood.put(nw++, id, m.wood0 + j * 16); }
        }
      }
      k.leaf.flush(nl); k.wood.flush(nw); k.nLeaf = nl; k.nWood = nw;
    });
    this.stats.shadowTris = tris;
    const far = this.farLight ??= (this.scene.getObjectByName('sun-cascade-2') as THREE.DirectionalLight | undefined) ?? null; if (far) focus = far.target.position;
    if (Math.hypot(focus.x - this.proxyAt.x, focus.z - this.proxyAt.z) > 8) { // far cascades: one sun-facing picture per plant
      this.proxyAt.copy(focus); const out = this.proxyPool.data; let n = 0; const max = this.q.shadows.cascades > 3 ? 1 : 0; this.nProxy[0] = this.nProxy[1] = 0;
      for (let pass = 0; pass <= max; pass++) { const R0 = pass ? 150 * 1.42 + 15 + run : 0, R1 = (pass ? 560 : 150) * 1.42 + 15 + run; for (let s = 0; s < this.ns; s++) { const small = si[s * 5 + 4], x = sb[s * 4] - focus.x, y = sb[s * 4 + 2] - focus.z; if ((small && pass) || Math.sqrt(x * x + y * y) - sb[s * 4 + 3] > (small ? 160 : R1 + 40)) continue; for (let q = si[s * 5 + 2], q1 = q + si[s * 5 + 3]; q < q1; q++) { const u = cb[q * 4] - focus.x, w = cb[q * 4 + 2] - focus.z, d = Math.sqrt(u * u + w * w); if (d >= R1 || (pass && d < R0) || (small && d > 120)) continue; for (let i = span[q * 2], z = i + span[q * 2 + 1]; i < z; i++) if (!pass || c[order[i] * F + 8] > 3) out[n++] = order[i]; } } this.nProxy[pass] = n; } if (!max) this.nProxy[1] = n; this.proxyPool.flush(n); this.redraw = true;
    }
  }
  /** The far shadow maps are drawn rarely; ask for a new one when what they show has changed. */
  private refreshFar(): void { this.redraw = false; for (const i of [2, 3]) { const l = this.scene.getObjectByName(`sun-cascade-${i}`) as THREE.DirectionalLight | undefined; if (l) l.shadow.needsUpdate = true; } }
  dispose(): void { this.scene.remove(this.group); }
}
