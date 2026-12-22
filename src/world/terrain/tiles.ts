import * as THREE from 'three';
import { pieceOf, type GroundTable } from './data.ts';
import type { TileMesh } from './build.ts';
import type { InitMessage, PieceMessage, TileReply, TileRequest } from './worker.ts';
import type { HeightGrid } from '../terrainData.ts';

const SLOT_V = 2048, SLOT_I = 9216;

function geometry(m: TileMesh): THREE.BufferGeometry {
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(m.pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(m.nrm, 4, true)); g.setAttribute('uv', new THREE.BufferAttribute(m.uv, 2)); g.setAttribute('aMat', new THREE.BufferAttribute(m.mat, 4)); g.setAttribute('aMix', new THREE.BufferAttribute(m.mix, 4, true)); g.setIndex(new THREE.BufferAttribute(m.idx, 1));
  g.boundingSphere = new THREE.Sphere(new THREE.Vector3(m.sphere[0], m.sphere[1], m.sphere[2]), m.sphere[3]); return g;
}
function blank(): TileMesh { return { pos: new Float32Array(9), nrm: new Int8Array(12), uv: new Float32Array(6), mat: new Uint8Array(12), mix: new Uint8Array(12), idx: new Uint32Array(3), sphere: [0, -1e4, 0, 1], tris: 1 }; }
const IDENTITY = new THREE.Matrix4();

/** The part of the ground batch that one program draws. three.js draws it like a batch, from lists of index ranges that `fill` writes just before. */
class GroundLayer extends THREE.Mesh {
  readonly isBatchedMesh = true; readonly _multiDrawInstances = null; readonly _colorsTexture = null; readonly _matricesTexture = null; readonly _indirectTexture = null; _multiDrawStarts: Int32Array; _multiDrawCounts: Int32Array; _multiDrawCount = 0;
  constructor(geometry: THREE.BufferGeometry, material: THREE.Material, slots: number, fill: (camera: THREE.Camera) => void) {
    super(geometry, material); this._multiDrawStarts = new Int32Array(slots); this._multiDrawCounts = new Int32Array(slots); this.name = material.name; this.receiveShadow = true; this.castShadow = false; this.frustumCulled = false; this.matrixAutoUpdate = false; this.onBeforeRender = (_r, _s, camera) => fill(camera);
  }
  grow(geometry: THREE.BufferGeometry, slots: number): void { this.geometry = geometry; this._multiDrawStarts = new Int32Array(slots); this._multiDrawCounts = new Int32Array(slots); this._multiDrawCount = 0; }
  override raycast(): void { /* the player walks on TerrainData, not on this */ }
  override updateMorphTargets(): void { /* has none */ }
}

interface Tile { key: number; lod: 0 | 1; ix: number; iy: number; state: 0 | 1 | 2 | 3; slots: number[]; parts: TileMesh[]; used: number; dist: number; shown: boolean }

/**
 * Detailed ground around the camera: 32 m tiles cut on the 1 m height grid, then 64 m tiles on a 2 m grid, streamed from a worker into one batch.
 * `mesh` holds that batch but no camera of the game sees it (layer mask 0); the grass blades draw it from above to learn what lies where (vegetation/turf.ts).
 * The picture is made by three `layers` with the same vertices, one for each program of the ground shader.
 */
export class NearGround {
  readonly mesh: THREE.BatchedMesh; readonly layers: GroundLayer[]; private shown: Uint8Array; private groups: Int32Array; private ball: Float32Array; private seen = { camera: null as THREE.Camera | null, at: new THREE.Matrix4(), view: new THREE.Matrix4(), tick: -1 }; private frustum = new THREE.Frustum(); private pv = new THREE.Matrix4(); private one = new THREE.Sphere(); private order: { s: number; d: number }[] = []; private changes = 0; private worker: Worker; private tiles = new Map<number, Tile>(); private inst: number[] = []; private free: number[] = []; private pending = 0; private at = new THREE.Vector3(1e9, 0, 0); private dirty = true; private tick = 0; private sel = 0; private shrink = 1; private full = new THREE.Vector3(1e9, 0, 1e9); private ready = new Set<Tile>(); private wait: (() => void)[] = []; private drawn: Tile[] = [];
  r0 = 56; r1 = 140; stats = { tiles: 0, slots: 0, ms: 0, built: 0 }; get reach(): number { return this.r1 * this.shrink; }
  /** 128 m cells of the core (12 x 12, row 0 = south) that are fully covered by detailed tiles; the coarse ground hides there. */
  readonly covered = new Uint8Array(144); onCovered: (() => void) | null = null;
  /** Pieces of the ground file: 0 not asked for, 1 on the way, 2 here, 3 could not be had. */
  private has: Uint8Array; /** A piece is needed now. */ onMissing: ((piece: number) => void) | null = null;

  constructor(readonly table: GroundTable, init: InitMessage, private ground: HeightGrid, materials: THREE.Material[], slots = 256) {
    this.has = new Uint8Array(table.pieces ** 2); this.shown = new Uint8Array(slots); this.groups = new Int32Array(slots * 3); this.ball = new Float32Array(slots * 4); this.mesh = new THREE.BatchedMesh(slots, slots * SLOT_V, slots * SLOT_I, materials[0]); this.mesh.name = 'ground-near'; this.mesh.receiveShadow = true; this.mesh.castShadow = false; this.mesh.frustumCulled = false; this.mesh.sortObjects = true; this.mesh.raycast = () => {}; this.mesh.matrixAutoUpdate = false;
    this.room(slots); this.mesh.layers.mask = 0; this.layers = materials.map((m) => new GroundLayer(this.mesh.geometry, m, slots, (c) => this.fill(c)));
    this.worker = new Worker(new URL('./worker.ts', import.meta.url), { type: 'module', name: 'ground' }); this.worker.onmessage = (e: MessageEvent<TileReply>) => this.receive(e.data); this.worker.postMessage(init);
  }
  private room(slots: number): void { const g = geometry(blank()); for (let i = this.inst.length; i < slots; i++) { const id = this.mesh.addGeometry(g, SLOT_V, SLOT_I), n = this.mesh.addInstance(id); this.mesh.setMatrixAt(n, IDENTITY); this.mesh.setVisibleAt(n, false); this.inst[id] = n; this.free.push(id); } }
  /** More slots, when a higher quality wants to show finer ground farther away. */
  grow(slots: number): void {
    if (slots <= this.shown.length) return; this.mesh.setInstanceCount(slots); this.mesh.setGeometrySize(slots * SLOT_V, slots * SLOT_I);
    const s = this.shown, g = this.groups, b = this.ball; (this.shown = new Uint8Array(slots)).set(s); (this.groups = new Int32Array(slots * 3)).set(g); (this.ball = new Float32Array(slots * 4)).set(b);
    this.room(slots); for (const l of this.layers) l.grow(this.mesh.geometry, slots); this.shrink = 1; this.full.x = 1e9; this.changes++; this.dirty = true;
  }
  /** Hands over a piece of the ground file; null when it could not be loaded: then the coarse ground stays there and the piece is asked for again a little later. */
  add(piece: number, data: ArrayBuffer | null): void { this.has[piece] = data ? 2 : 3; this.dirty = true; if (data) this.worker.postMessage({ piece, data } satisfies PieceMessage, [data]); else setTimeout(() => { this.has[piece] = 0; this.dirty = true; }, 20000); }
  /** The nearest piece that nobody has asked for yet, -1 when there is none; it counts as asked for from now on. */
  next(x: number, z: number): number { const t = this.table, s = t.piece; let best = -1, d = 1e9; for (let k = 0; k < this.has.length; k++) if (!this.has[k]) { const e = Math.hypot(t.x0 + ((k % t.pieces) + 0.5) * s - x, t.y0 + (Math.floor(k / t.pieces) + 0.5) * s + z); if (e < d) { d = e; best = k; } } if (best >= 0) this.has[best] = 1; return best; }
  private get(lod: 0 | 1, ix: number, iy: number): Tile | null {
    const n = this.table.tiles[lod]; if (ix < 0 || iy < 0 || ix >= n || iy >= n) return null; const key = lod * 4096 + iy * 64 + ix; let t = this.tiles.get(key); if (!t) { t = { key, lod, ix, iy, state: 0, slots: [], parts: [], used: 0, dist: 0, shown: false }; this.tiles.set(key, t); } return t;
  }
  private distance(lod: number, ix: number, iy: number, size: number): number {
    const x0 = this.table.x0 + ix * size, z1 = -(this.table.y0 + iy * size), dx = Math.max(x0 - this.at.x, 0, this.at.x - x0 - size), dz = Math.max(z1 - size - this.at.z, 0, this.at.z - z1); return Math.hypot(dx, dz, this.at.y);
  }
  onNoise: ((n: Uint8Array) => void) | null = null;
  private receive(r: TileReply): void { if (r.noise) { this.onNoise?.(r.noise); return; } const t = this.tiles.get(r.id); this.pending--; if (!t) return; t.parts = r.parts; t.state = 2; this.ready.add(t); this.stats.ms = r.ms; this.stats.built++; this.dirty = true; }
  /** Index ranges of the three layers for what this camera sees, nearest first, so that hidden ground costs little. */
  private fill(camera: THREE.Camera): void {
    const q = this.seen; if (q.camera === camera && q.tick === this.changes && q.at.equals(camera.matrixWorldInverse) && q.view.equals(camera.projectionMatrix)) return; q.camera = camera; q.tick = this.changes; q.at.copy(camera.matrixWorldInverse); q.view.copy(camera.projectionMatrix);
    this.frustum.setFromProjectionMatrix(this.pv.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse), camera.coordinateSystem, camera.reversedDepth); const e = camera.matrixWorld.elements, b = this.ball, list = this.order; let n = 0;
    for (let s = 0; s < this.shown.length; s++) if (this.shown[s]) { this.one.center.set(b[s * 4], b[s * 4 + 1], b[s * 4 + 2]); this.one.radius = b[s * 4 + 3]; if (!this.frustum.intersectsSphere(this.one)) continue; const o = (list[n] ??= { s: 0, d: 0 }); o.s = s; o.d = Math.hypot(b[s * 4] - e[12], b[s * 4 + 1] - e[13], b[s * 4 + 2] - e[14]) - b[s * 4 + 3]; n++; }
    list.length = n; list.sort((x, y) => x.d - y.d); for (const l of this.layers) l._multiDrawCount = 0;
    for (const { s } of list) { let at = s * SLOT_I; for (let k = 0; k < 3; k++) { const c = this.groups[s * 3 + k], l = this.layers[k]; if (c) { l._multiDrawStarts[l._multiDrawCount] = at * 4; l._multiDrawCounts[l._multiDrawCount++] = c; at += c; } } }
  }
  private show(s: number, on: boolean): void { this.mesh.setVisibleAt(this.inst[s], on); if (this.shown[s] !== +on) { this.shown[s] = +on; this.changes++; } }
  /** Draw with these programs from now on. */
  use(materials: THREE.Material[]): void { this.layers.forEach((l, k) => { l.material = materials[k]; }); }
  /** Meshes that nobody sees, for making programs ahead of time (renderer.compile). */
  samples(materials: THREE.Material[]): THREE.Group { const g = new THREE.Group(); g.add(...materials.map((m) => new GroundLayer(this.mesh.geometry, m, 1, () => {}))); return g; }
  /** Resolves once everything wanted around the camera is on the GPU. */
  settled(): Promise<void> { return new Promise((ok) => this.wait.push(ok)); }

  update(eye: THREE.Vector3, maxUploads = 2): void {
    this.tick++; const h = Math.max(0, eye.y - this.ground.height(eye.x, eye.z) - 2), moved = Math.hypot(eye.x - this.at.x, eye.z - this.at.z, h - this.at.y);
    let up = maxUploads; for (const t of this.ready) { if (up <= 0) break; if (t.used < this.sel) { this.tiles.delete(t.key); this.ready.delete(t); continue; } if (!this.place(t)) break; this.ready.delete(t); up -= Math.max(1, t.parts.length); t.parts = []; this.dirty = true; }
    if (moved > 1.5) { this.at.set(eye.x, h, eye.z); this.dirty = true; if (moved > 60) { this.shrink = 1; this.full.x = 1e9; } } if (!this.dirty && this.tick % 15) return; this.dirty = false; this.sel++;
    for (const t of this.drawn) t.shown = false; const was = this.drawn; this.drawn = []; const want: Tile[] = [], reach = this.r1 * this.shrink; let change = false;
    for (let j = 0; j < 12; j++) for (let i = 0; i < 12; i++) {
      let ok = 0; if (this.distance(2, i, j, 128) < reach) { ok = 1; const list: Tile[] = []; for (let k = 0; k < 4; k++) { const ix = i * 2 + (k & 1), iy = j * 2 + (k >> 1); if (ix >= this.table.tiles[1] || iy >= this.table.tiles[1]) continue; if (!this.node(ix, iy, want, list)) ok = 0; } if (ok) for (const t of list) this.drawn.push(t); }
      if (this.covered[j * 12 + i] !== ok) { this.covered[j * 12 + i] = ok; change = true; }
    }
    for (const t of this.drawn) t.shown = true; for (const t of was) if (!t.shown) for (const s of t.slots) this.show(s, false); for (const t of this.drawn) for (const s of t.slots) this.show(s, true); if (change) this.onCovered?.();
    want.sort((a, b) => a.dist - b.dist); let open = 0; for (const t of want) { const k = pieceOf(this.table, t.lod, t.ix, t.iy); if (!this.has[k]) { this.has[k] = 1; this.onMissing?.(k); } if (this.has[k] !== 3) open++; if (this.has[k] !== 2 || this.pending >= 3) continue; t.state = 1; this.pending++; const m: TileRequest = { id: t.key, lod: t.lod, ix: t.ix, iy: t.iy, maxVerts: SLOT_V, maxIndex: SLOT_I }; this.worker.postMessage(m); }
    this.stats.tiles = this.drawn.length; this.stats.slots = this.inst.length - this.free.length; if (this.shrink < 1 && Math.hypot(this.at.x - this.full.x, this.at.z - this.full.z) > 24) this.shrink = Math.min(1, this.shrink + 0.004);
    if (this.wait.length && !open && !this.pending && !this.ready.size) { for (const f of this.wait) f(); this.wait = []; }
  }
  /** Adds what should be drawn for one 64 m cell; false when nothing of it is ready yet. */
  private node(ix: number, iy: number, want: Tile[], list: Tile[]): boolean {
    const d = this.distance(1, ix, iy, 64), near = d < this.r0 * this.shrink, t = this.get(1, ix, iy)!, kids: Tile[] = []; let ready = true; t.dist = d;
    for (let k = 0; k < 4; k++) { const q = this.get(0, ix * 2 + (k & 1), iy * 2 + (k >> 1)); if (!q) continue; if (near) { q.used = this.sel; q.dist = this.distance(0, q.ix, q.iy, 32); if (q.state === 0) want.push(q); } if (q.state !== 3) ready = false; kids.push(q); }
    // The coarse tile under four finished fine ones is only kept while there is room; the fine ones stay until the coarse one is there.
    if (near && ready) { t.used = this.sel - 1; list.push(...kids); return true; } t.used = this.sel; if (t.state === 0) { t.dist += near ? 20 : 0; want.push(t); }
    if (t.state === 3) { list.push(t); return true; } if (!ready) return false; for (const q of kids) q.used = this.sel; list.push(...kids); return true;
  }
  /** Moves a finished tile into free slots, taking them from the tile that has not been wanted for the longest time. */
  private place(t: Tile): boolean {
    while (this.free.length < t.parts.length) { let old: Tile | null = null; for (const q of this.tiles.values()) if (q.state === 3 && !q.shown && q.used < this.sel && (!old || q.used < old.used)) old = q; if (!old) { this.full.copy(this.at); this.shrink = Math.max(0.35, this.shrink * 0.94); this.dirty = true; return false; } this.drop(old); }
    for (const p of t.parts) { const s = this.free.pop()!; this.mesh.setGeometryAt(s, geometry(p)); this.show(s, false); this.groups.set(p.groups!, s * 3); this.ball.set(p.sphere, s * 4); t.slots.push(s); } t.state = 3; return true;
  }
  private drop(t: Tile): void { for (const s of t.slots) { this.show(s, false); this.free.push(s); } this.tiles.delete(t.key); }
  dispose(): void { this.worker.terminate(); this.mesh.dispose(); }
}

/** A regular grid of ground with hanging edges. u east, v south from the grid's north-west corner, in metres. */
function gridMesh(h: HeightGrid, x0: number, z0: number, nx: number, nz: number, step: number, skirt: number, lower = 0): TileMesh {
  const w = nx + 1, d = nz + 1, ring = 2 * (nx + nz), n = w * d + ring, pos = new Float32Array(n * 3), nrm = new Int8Array(n * 4), mat = new Uint8Array(n * 4), idx: number[] = []; let lo = 1e9, hi = -1e9;
  for (let r = 0, i = 0; r < d; r++) for (let c = 0; c < w; c++, i++) {
    const x = x0 + c * step, z = z0 + r * step, e = Math.max(h.info.res, step / 2); let y = h.height(x, z); if (lower) { for (const [a, b] of [[-1, -1], [1, -1], [-1, 1], [1, 1], [0, 1], [1, 0], [0, -1], [-1, 0]]) y = Math.min(y, h.height(x + a * step * 0.75, z + b * step * 0.75)); y -= lower; }
    pos[i * 3] = x; pos[i * 3 + 1] = y; pos[i * 3 + 2] = z; if (y < lo) lo = y; if (y > hi) hi = y; const gx = (h.height(x - e, z) - h.height(x + e, z)) / (2 * e), gz = (h.height(x, z - e) - h.height(x, z + e)) / (2 * e), l = 127 / Math.hypot(gx, 1, gz); nrm[i * 4] = gx * l; nrm[i * 4 + 1] = l; nrm[i * 4 + 2] = gz * l;
  }
  for (let r = 0; r < nz; r++) for (let c = 0; c < nx; c++) { const a = r * w + c, b = a + 1, e = a + w + 1, f = a + w; idx.push(a, f, e, a, e, b); }
  const edge: number[] = []; for (let c = 0; c < nx; c++) edge.push(c); for (let r = 0; r < nz; r++) edge.push(r * w + nx); for (let c = nx; c > 0; c--) edge.push(nz * w + c); for (let r = nz; r > 0; r--) edge.push(r * w);
  edge.forEach((a, k) => { const i = w * d + k, b = edge[(k + 1) % ring], j = w * d + ((k + 1) % ring); pos.set([pos[a * 3], pos[a * 3 + 1] - skirt, pos[a * 3 + 2]], i * 3); for (let q = 0; q < 4; q++) nrm[i * 4 + q] = nrm[a * 4 + q]; idx.push(a, b, i, b, j, i); });
  for (let i = 0; i < n; i++) mat[i * 4] = 16; const X = x0 + (nx * step) / 2, Z = z0 + (nz * step) / 2;
  return { pos, nrm, uv: new Float32Array(n * 2), mat, mix: new Uint8Array(n * 4), idx: new Uint32Array(idx), tris: idx.length / 3, sphere: [X, (lo + hi) / 2, Z, Math.hypot(nx * step, nz * step, hi - lo + skirt) / 2 + 1] };
}

/** Coarse ground for everything beyond the detailed tiles, out to the edge of the scenery ring. */
export class FarGround {
  readonly mesh: THREE.BatchedMesh; private inst: number[] = [];
  constructor(core: HeightGrid, outer: HeightGrid, material: THREE.Material) {
    const parts: TileMesh[] = [], c = core.info, z0 = -c.y1, size = c.cols - 1;
    for (let j = 0; j < 12; j++) for (let i = 0; i < 12; i++) { const nx = Math.min(32, (size - i * 128) / 4), zs = Math.max(0, size - (j + 1) * 128), nz = (size - j * 128 - zs) / 4; parts.push(gridMesh(core, c.x0 + i * 128, z0 + zs, nx, nz, 4, 2.2)); }
    const o = outer.info, ox1 = o.x0 + (o.cols - 1) * o.res, oz0 = -o.y1, oz1 = oz0 + (o.rows - 1) * o.res, T = 240, i0 = Math.floor((o.x0 - c.x0) / T), i1 = Math.ceil((ox1 - c.x0) / T), j0 = Math.floor((oz0 - z0) / T), j1 = Math.ceil((oz1 - z0) / T);
    for (let j = j0; j < j1; j++) for (let i = i0; i < i1; i++) { if (i >= 0 && i < 6 && j >= 0 && j < 6) continue; const ring = Math.max(-i, i - 5, -j, j - 5), st = ring <= 1 ? 16 : ring <= 2 ? 24 : 48, x0 = Math.max(o.x0, c.x0 + i * T), x1 = Math.min(ox1, c.x0 + (i + 1) * T), za = Math.max(oz0, z0 + j * T), zb = Math.min(oz1, z0 + (j + 1) * T), nx = Math.max(1, Math.round((x1 - x0) / st)), nz = Math.max(1, Math.round((zb - za) / st)); const m = gridMesh(outer, x0, za, nx, nz, st, 4); fit(m, x0, x1, za, zb, nx * st, nz * st); parts.push(m); }
    this.mesh = new THREE.BatchedMesh(parts.length, parts.reduce((a, p) => a + p.pos.length / 3, 0), parts.reduce((a, p) => a + p.idx.length, 0), material); this.mesh.name = 'ground-far'; this.mesh.receiveShadow = true; this.mesh.frustumCulled = false; this.mesh.raycast = () => {}; this.mesh.matrixAutoUpdate = false;
    for (const p of parts) { const n = this.mesh.addInstance(this.mesh.addGeometry(geometry(p))); this.mesh.setMatrixAt(n, IDENTITY); this.inst.push(n); }
  }
  /** Hide the 128 m cells that the detailed tiles draw. */
  hide(covered: Uint8Array): void { for (let i = 0; i < 144; i++) this.mesh.setVisibleAt(this.inst[i], !covered[i]); }
  dispose(): void { this.mesh.dispose(); }
}
/** Outer tiles whose side is not a multiple of the step are stretched a little to end exactly on the box. */
function fit(m: TileMesh, x0: number, x1: number, z0: number, z1: number, w: number, d: number): void { const a = (x1 - x0) / w, b = (z1 - z0) / d; if (a === 1 && b === 1) return; for (let i = 0; i < m.pos.length; i += 3) { m.pos[i] = x0 + (m.pos[i] - x0) * a; m.pos[i + 2] = z0 + (m.pos[i + 2] - z0) * b; } }

/** Shadow of hills and banks: a coarse ground just below the real one that only the shadow cameras draw. */
export class GroundCaster {
  readonly mesh: THREE.BatchedMesh;
  constructor(core: HeightGrid, layer: number) {
    const parts: TileMesh[] = [], c = core.info, size = c.cols - 1; for (let j = 0; j < 12; j++) for (let i = 0; i < 12; i++) { const nx = Math.min(16, (size - i * 128) / 8), nz = Math.min(16, (size - j * 128) / 8); parts.push(gridMesh(core, c.x0 + i * 128, -c.y1 + j * 128, nx, nz, 8, 0.2, 0.35)); }
    this.mesh = new THREE.BatchedMesh(parts.length, parts.reduce((a, p) => a + p.pos.length / 3, 0), parts.reduce((a, p) => a + p.idx.length, 0), new THREE.MeshBasicMaterial({ side: THREE.DoubleSide, colorWrite: false, depthWrite: false })); const m = this.mesh; m.name = 'ground-caster'; m.castShadow = true; m.receiveShadow = false; m.frustumCulled = false; m.raycast = () => {}; m.matrixAutoUpdate = false; m.layers.enable(layer);
    for (const p of parts) { const g = geometry(p); for (const k of ['normal', 'uv', 'aMat', 'aMix']) g.deleteAttribute(k); m.setMatrixAt(m.addInstance(m.addGeometry(g)), IDENTITY); }
    const none = m as unknown as { _multiDrawCount: number }; m.onBeforeRender = () => { none._multiDrawCount = 0; }; // nothing to see for the player's camera
  }
  dispose(): void { this.mesh.dispose(); (this.mesh.material as THREE.Material).dispose(); }
}
