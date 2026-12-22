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
export interface PlantStats { near: number; far: number; leafGroups: number; woodGroups: number; tris: number; shadowTris: number; fit: number }

const CHUNK = 40, BUCKETS = 96, F = 13; // floats per plant in the table on the CPU
/** Triangles that the detailed plants may cost per tier before the detail distances shrink a little. */
const CAP = { low: 90e3, medium: 170e3, high: 420e3, ultra: 1.1e6 };

/** All trees and shrubs: tables on the GPU, visibility and detail on the CPU, a dozen draw calls. */
export class PlantField {
  readonly table: THREE.DataTexture; private tab: Float32Array; private cpu: Float32Array; count = 0; readonly capacity: number; readonly season: SeasonTable; readonly impostors: Impostors; /** Tables and pictures that every shader of the plants reads. */ readonly shared: Record<string, THREE.IUniform>; readonly group = new THREE.Group(); readonly stats: PlantStats = { near: 0, far: 0, leafGroups: 0, woodGroups: 0, tris: 0, shadowTris: 0, fit: 1 };
  /** Debug: force a detail level (0 twigs, 1 boughs, 2 pictures). */ force = -1;
  private order!: Uint32Array; private chunks: { x: number; y: number; z: number; r: number; start: number; n: number; d: number; tall: number }[] = []; private grid = new Map<number, number>(); private dirty = true;
  private leafPool: Pool; private tubePool: Pool; private stickPool: Pool; private farPool: Pool; private proxyPool: Pool; private cast: { leaf: Pool; wood: Pool; half: number; at: THREE.Vector3; dir: THREE.Vector3; nLeaf: number; nWood: number }[] = [];
  private uEye = { value: new THREE.Vector4() }; private uEyeCast = { value: new THREE.Vector4() }; private uLod = { value: new THREE.Vector4() }; private uPhase = { value: 0 }; private uStep = { value: 0.016 }; private uMotion = { value: 0 }; private last = 0; private uView = { value: new THREE.Vector3(0, 1, 0) };
  private key: Uint8Array; private tmp: Uint32Array; private bucket = new Uint32Array(BUCKETS + 1); private vis: Uint32Array; private frustum = new THREE.Frustum(); private pv = new THREE.Matrix4(); private frame = 0; private q: QualitySettings; private proxyAt = new THREE.Vector3(1e9, 0, 0); private nProxy = [0, 0]; private lightX = new THREE.Vector3(); private lightY = new THREE.Vector3(); private lights: (THREE.DirectionalLight | null)[] = [null, null]; private lit: THREE.ShaderMaterial[] = []; private fit = 1;
  private planes = new Float32Array(24); private redraw = false; private farLight: THREE.DirectionalLight | null = null;

  constructor(private renderer: THREE.WebGLRenderer, private scene: THREE.Scene, readonly kit: Kit, q: QualitySettings, capacity: number) {
    this.q = { ...q }; const M = kit.models.length, rows = Math.ceil((capacity + M) / TREE_W); this.capacity = capacity; this.tab = new Float32Array(rows * TREE_W * 8); this.cpu = new Float32Array(capacity * F); this.table = dataTexture(this.tab, TREE_W * 2, rows);
    kit.models.forEach((_, i) => this.tab.set([0, 0, 0, i, 1, 1, 1, 0.5], (capacity + i) * 8)); this.season = new SeasonTable(kit); this.season.update(G.uEmSeason.value, true);
    const shared = (this.shared = { tGeo: { value: kit.geo }, tTree: { value: this.table }, tModel: { value: kit.model }, tSpec: { value: this.season.texture }, tTile: { value: kit.tile }, tLeaf: { value: kit.leaf }, tLeafN: { value: kit.leafN }, tBark: { value: kit.barkTex }, tBarkN: { value: kit.barkN } });
    this.impostors = new Impostors(renderer, kit, this.pictureSize(), shared, capacity); const own = { ...shared, uEye: this.uEye, uLod: this.uLod, uPhase: this.uPhase, uStep: this.uStep, uMotion: this.uMotion, uView: this.uView, uTurn: { value: 1.2 }, tImpA: this.impostors.uA, tImpB: this.impostors.uB }, castU = { ...G, ...own, uEye: this.uEyeCast };
    const big = 60000; this.key = new Uint8Array(big); this.tmp = new Uint32Array(big * 2); this.vis = new Uint32Array(30000);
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
    this.q = { ...q, trees: { ...q.trees }, shadows: { ...q.shadows } }; const t = this.taps(); this.fit = 1; for (const m of this.lit) { const d = m.defines as Record<string, number>, want = 'WOOD_TAPS' in d ? (m.name === 'plant-wood' ? t.wood : t.leaf) : t.leaf, k = 'WOOD_TAPS' in d ? 'WOOD_TAPS' : 'LEAF_TAPS'; if (k in d && d[k] !== want) { d[k] = want; m.needsUpdate = true; } }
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
    this.dirty = false; const n = this.count, c = this.cpu, keys = new Map<number, number[]>(); for (let i = 0; i < n; i++) { const k = (Math.floor(c[i * F] / CHUNK) + 512) * 1024 + Math.floor(c[i * F + 2] / CHUNK) + 512, l = keys.get(k); if (l) l.push(i); else keys.set(k, [i]); }
    this.order = new Uint32Array(n); this.chunks = []; this.grid.clear(); let o = 0; for (const [k, l] of keys) {
      let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9, z0 = 1e9, z1 = -1e9; const start = o; for (const i of l) { this.order[o++] = i; const a = i * F, r = this.kit.models[c[a + 3]].rb * c[a + 4]; x0 = Math.min(x0, c[a] - r); x1 = Math.max(x1, c[a] + r); z0 = Math.min(z0, c[a + 2] - r); z1 = Math.max(z1, c[a + 2] + r); y0 = Math.min(y0, c[a + 1]); y1 = Math.max(y1, c[a + 1] + c[a + 8]); }
      this.grid.set(k, this.chunks.length); this.chunks.push({ x: (x0 + x1) / 2, y: (y0 + y1) / 2, z: (z0 + z1) / 2, r: Math.hypot(x1 - x0, y1 - y0, z1 - z0) / 2, start, n: l.length, d: 0, tall: y1 - y0 });
    }
    this.table.needsUpdate = true; this.vis = new Uint32Array(Math.max(this.vis.length, this.chunks.length)); for (const k of this.cast) k.at.x = 1e9; this.proxyAt.x = 1e9;
  }
  private inside(x: number, y: number, z: number, r: number): boolean { const p = this.planes; for (let i = 0; i < 20; i += 4) if (p[i] * x + p[i + 1] * y + p[i + 2] * z + p[i + 3] < -r) return false; return true; }

  update(camera: THREE.PerspectiveCamera, focus: THREE.Vector3): void {
    if (this.dirty) this.arrange(); this.frame++; this.uPhase.value = (this.frame * 0.61803399) % 1; { const t = performance.now(); this.uStep.value = Math.min(0.1, (t - this.last) / 1000); this.last = t; this.uMotion.value = sway.motionVectors ? 1 : 0; } if (this.season.update(G.uEmSeason.value)) { this.impostors.refresh(); this.redraw = true; } this.impostors.step(this.frame < 4 ? 99 : 1);
    camera.updateMatrixWorld(); this.pv.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse); this.frustum.setFromProjectionMatrix(this.pv); this.frustum.planes.forEach((p, i) => { if (i < 6) { const k = [0, 1, 2, 3, 5, 4][i] * 4; this.planes[k] = p.normal.x; this.planes[k + 1] = p.normal.y; this.planes[k + 2] = p.normal.z; this.planes[k + 3] = p.constant; } });
    const e = camera.matrixWorld.elements, ex = e[12], ey = e[13], ez = e[14], pix = (2 * Math.tan((camera.fov * Math.PI) / 360)) / Math.max(1, this.renderer.domElement.height); let l0 = this.q.trees.lod0 * this.fit, l1 = this.q.trees.lod1 * (0.5 + 0.5 * this.fit); const zoom = Math.min(3, Math.max(1, 0.9 / (camera.fov * 0.01745))); l0 *= zoom; l1 *= zoom; if (this.force === 0) l0 = l1 = 1e6; else if (this.force === 1) { l0 = 0.01; l1 = 1e6; } else if (this.force === 2) { l0 = 0.01; l1 = 0.02; }
    const b0 = l0 * 0.14, b1 = l1 * 0.07; this.uEye.value.set(ex, ey, ez, pix); this.uEyeCast.value.set(ex, ey, ez, 0); this.uLod.value.set(l0, b0, l1, b1); this.uView.value.copy(G.uEmSunDir.value);
    this.cull(ex, ey, ez, l0, b0, l1, b1, pix); this.casters(focus); if (this.redraw && !this.impostors.pending) this.refreshFar();
  }

  private cull(ex: number, ey: number, ez: number, l0: number, b0: number, l1: number, b1: number, pix: number): void {
    const { chunks, order, cpu: c, vis, key, tmp, bucket } = this, models = this.kit.models, far = this.farPool.data, kScale = BUCKETS / Math.sqrt(l1 * 1.05 + 1); let nv = 0, nf = 0, nl = 0, nt = 0, ns = 0, near = 0, dMax = 1;
    for (let i = 0; i < chunks.length; i++) { const k = chunks[i]; if (!this.inside(k.x, k.y, k.z, k.r + 2)) continue; k.d = Math.hypot(k.x - ex, k.y - ey, k.z - ez); if (k.d > dMax) dMax = k.d; vis[nv++] = i; }
    // chunks front to back, by counting sort
    bucket.fill(0); const cs = (BUCKETS - 1) / Math.sqrt(dMax); for (let i = 0; i < nv; i++) bucket[((Math.sqrt(chunks[vis[i]].d) * cs) | 0) + 1]++; for (let i = 1; i <= BUCKETS; i++) bucket[i] += bucket[i - 1]; for (let i = 0; i < nv; i++) tmp[bucket[(Math.sqrt(chunks[vis[i]].d) * cs) | 0]++] = vis[i]; for (let i = 0; i < nv; i++) vis[i] = tmp[i];
    const tubes = this.tubePool, sticks = this.stickPool, cap = this.leafPool.capacity - 8, from = l1 - b1;
    for (let v = 0; v < nv; v++) {
      const k = chunks[vis[v]]; if (k.d - k.r > l1 + 1 && k.d - k.r > 0) { for (let i = k.start, z = k.start + k.n; i < z; i++) far[nf++] = order[i]; continue; }
      for (let i = k.start, z = k.start + k.n; i < z; i++) {
        const id = order[i], a = id * F, m = models[c[a + 3]], H = c[a + 8], x = c[a], y = c[a + 1], w = c[a + 2], r = c[a + 9], my = y + H * 0.5, d3 = Math.hypot(x - ex, my - ey, w - ez), tree = m.kind === 'tree', fd = tree ? d3 : d3 * SMALL; if (fd > from) far[nf++] = id; if (fd >= l1 || !this.inside(x, my, w, r)) continue; near++;
        const sx = c[a + 4], sy = c[a + 5], cs2 = c[a + 6], sn = c[a + 7], g = m.groups, whole = d3 > r + 6 && d3 > 45, yb = m.b8 * m.H, yt = c[a + 10], k0 = c[a + 11], k1 = c[a + 12], hi = Math.max(sx, sy * k1), lo = Math.max(hi, sy * k0);
        for (let j = 0, q = 0; q < g.length; j++, q += 4) {
          const gx = g[q] * sx, gz = g[q + 2] * sx, gy = g[q + 1], px = x + cs2 * gx + sn * gz, py = y + (gy < yb ? gy * k0 : yt + (gy - yb) * k1) * sy, pz = w + cs2 * gz - sn * gx, gr = g[q + 3] * (gy - g[q + 3] < yb ? lo : hi) * 1.1 + 0.3; if (!whole && !this.inside(px, py, pz, gr)) continue; const d = Math.hypot(px - ex, py - ey, pz - ez), bk = Math.min(BUCKETS - 1, (Math.sqrt(d) * kScale) | 0); if (nl > cap) break;
          if (tree) {
            if (d - gr < l0) { for (let t = 0; t < m.nt; t++) { tmp[nl * 2] = id; tmp[nl * 2 + 1] = m.twig0 + (j * m.nt + t) * 16; key[nl++] = bk; } if (ns < sticks.capacity) sticks.put(ns++, id, m.stick0 + j * 16); }
            if (d + gr > l0 - b0) { tmp[nl * 2] = id; tmp[nl * 2 + 1] = m.card0 + j * 16; key[nl++] = bk; }
          } else { tmp[nl * 2] = id; tmp[nl * 2 + 1] = m.card0 + j * 16; key[nl++] = bk; }
        }
        const dw = Math.hypot(x - ex, w - ez, Math.max(0, y - ey, ey - y - H)), rs = Math.sqrt(sx * sy), G2 = m.tubes + m.ribbons, close = dw < l0 * 1.4; for (let j = 0; j < G2; j++) { if (m.rad[j] * rs < pix * dw * 0.22) break; if (j < m.tubes && close && nt < tubes.capacity) tubes.put(nt++, id, m.wood0 + j * 16); else if (ns < sticks.capacity) sticks.put(ns++, id, m.wood0 + j * 16); }
      }
    }
    // leaves front to back: whatever is hidden fails the depth test before its texture is read
    bucket.fill(0); for (let i = 0; i < nl; i++) bucket[key[i] + 1]++; for (let i = 1; i <= BUCKETS; i++) bucket[i] += bucket[i - 1]; const out = this.leafPool.data; for (let i = 0; i < nl; i++) { const o = bucket[key[i]]++; out[o * 2] = tmp[i * 2]; out[o * 2 + 1] = tmp[i * 2 + 1]; }
    this.leafPool.flush(nl); tubes.flush(nt); sticks.flush(ns); this.farPool.flush(nf); const s = this.stats; s.near = near; s.far = nf; s.leafGroups = nl; s.woodGroups = nt + ns; s.tris = nl * 64 + nt * 256 + ns * 64 + nf * 2; s.fit = this.fit;
    const load = (nl * 32 + nt * 256 + ns * 64) / CAP[this.q.tier]; if (this.force < 0) this.fit = Math.min(1, Math.max(0.35, this.fit * (load > 1 ? 0.985 : load < 0.9 ? 1.006 : 1)));
  }

  /** Lists for the shadow maps. They change only when a cascade has moved or the sun has turned. */
  private casters(focus: THREE.Vector3): void {
    const dir = G.uEmSunDir.value, X = this.lightX, Y = this.lightY, { cpu: c, order, chunks } = this, models = this.kit.models; X.set(dir.z, 0, -dir.x); if (X.lengthSq() < 1e-6) X.set(1, 0, 0); X.normalize(); Y.crossVectors(dir, X); const run = Math.min(170, 40 / Math.max(Math.tan(Math.asin(Math.min(0.999, Math.max(0.05, dir.y)))), 0.05)); let tris = 0;
    this.cast.forEach((k, ci) => {
      const L = (this.lights[ci] ??= (this.scene.getObjectByName(`sun-cascade-${ci}`) as THREE.DirectionalLight | undefined) ?? null), slack = ci ? 6 : 2.5, at = L ? L.target.position : focus; tris += k.nLeaf * 32 + k.nWood * 64;
      if (Math.hypot(at.x - k.at.x, at.z - k.at.z) < slack * 0.7 && k.dir.dot(dir) > 0.99999) return; k.at.copy(at); k.dir.copy(dir); const h = k.half + slack; let nl = 0, nw = 0; const thin = ci ? 0.02 : 0.006, reach = h * 1.5 + run;
      for (const q of chunks) {
        if (Math.abs(q.x - at.x) > reach + q.r || Math.abs(q.z - at.z) > reach + q.r) continue;
        for (let i = q.start, z = q.start + q.n; i < z; i++) {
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
      for (let pass = 0; pass <= max; pass++) { const R0 = pass ? 150 * 1.42 + 15 + run : 0, R1 = (pass ? 560 : 150) * 1.42 + 15 + run; for (const q of chunks) { const d = Math.hypot(q.x - focus.x, q.z - focus.z); if (d >= R1 || (pass && d < R0)) continue; for (let i = q.start, z = q.start + q.n; i < z; i++) if (!pass || c[order[i] * F + 8] > 3) out[n++] = order[i]; } this.nProxy[pass] = n; } if (!max) this.nProxy[1] = n; this.proxyPool.flush(n); this.redraw = true;
    }
  }
  /** The far shadow maps are drawn rarely; ask for a new one when what they show has changed. */
  private refreshFar(): void { this.redraw = false; for (const i of [2, 3]) { const l = this.scene.getObjectByName(`sun-cascade-${i}`) as THREE.DirectionalLight | undefined; if (l) l.shadow.needsUpdate = true; } }
  dispose(): void { this.scene.remove(this.group); }
}
