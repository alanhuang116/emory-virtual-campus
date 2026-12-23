import * as THREE from 'three';
import type { HeightGrid } from '../terrainData.ts';
import { CORE, PIECE, pieceOf, PIECES, SIZE, TILES, type TileData } from './data.ts';
import type { GroundMaps } from './noise.ts';
import { RunMesh, type Run } from './runs.ts';
import type { BackMessage, ForgetMessage, InitMessage, PieceMessage, TileReply, TileRequest } from './worker.ts';

/** All tiles that are there, for a camera of somebody else: it asks for them like a BatchedMesh. */
export class GroundBatch extends RunMesh {
  constructor(private near: NearGround, geometry: THREE.BufferGeometry, material: THREE.Material) { super(geometry, material, 'ground-near'); this.layers.mask = 0; }
  get instanceCount(): number { return ENTRIES; }
  getVisibleAt(i: number): boolean { return this.near.entry[i]?.shown === true; }
  getGeometryIdAt(i: number): number { return i; }
  /** Only east, west, north and south of a tile; nobody asks for its heights. */
  getBoundingBoxAt(i: number, box: THREE.Box3): THREE.Box3 | null { const a = this.near.entry[i]?.area; if (!a) return null; box.min.set(a[0], -1e3, a[1]); box.max.set(a[2], 1e3, a[3]); return box; }
}

/** Free stretches of a buffer. */
class Space {
  private at: number[]; private len: number[]; used = 0;
  constructor(public size: number) { this.at = [0]; this.len = [size]; }
  take(n: number): number { const { at, len } = this; for (let i = 0; i < at.length; i++) if (len[i] >= n) { const a = at[i]; at[i] += n; if (!(len[i] -= n)) { at.splice(i, 1); len.splice(i, 1); } this.used += n; return a; } return -1; }
  give(a: number, n: number): void {
    const { at, len } = this; let i = 0; this.used -= n; while (i < at.length && at[i] < a) i++; const left = i > 0 && at[i - 1] + len[i - 1] === a, right = i < at.length && a + n === at[i];
    if (left && right) { len[i - 1] += n + len[i]; at.splice(i, 1); len.splice(i, 1); } else if (left) len[i - 1] += n; else if (right) { at[i] = a; len[i] += n; } else { at.splice(i, 0, a); len.splice(i, 0, n); }
  }
  grow(to: number): void { const n = to - this.size, was = this.size; this.size = to; this.used += n; this.give(was, n); }
}

/** Name, numbers per vertex, bytes per number, normalised: what a vertex consists of, in the order of `TileData.data`. */
const PARTS = [['position', 3, 4, false], ['normal', 4, 1, true], ['uv', 2, 4, false], ['aMat', 4, 1, true], ['aMix', 4, 1, true]] as const, BYTES = 32;
/** Tiles take up whole units of vertices and indices, so that a gap soon fits the next one. */
const UNIT_V = 64, UNIT_I = 192, ENTRIES = 512;
/**
 * Vertices and indices of the tiles, on the card alone: what the worker has made goes there at once, and nothing of it takes up memory a second time.
 * On devices that need a call for every index range (`few`) the ranges of a program are copied side by side into an index buffer of its own.
 */
class Store {
  /** For everything, and for each of the three programs. */
  geometry!: THREE.BufferGeometry; readonly layers: THREE.BufferGeometry[] = []; readonly v: Space; readonly i: Space; private gl: WebGL2RenderingContext; private on: WebGLBuffer[] = []; private index!: WebGLBuffer; private joined: { b: WebGLBuffer; n: number }[] = [];
  constructor(renderer: THREE.WebGLRenderer, verts: number, readonly few: boolean) { this.gl = renderer.getContext() as WebGL2RenderingContext; this.v = new Space(verts); this.i = new Space(verts * 4); this.make(); }
  get bytes(): number { return this.v.size * BYTES + this.i.size * 4; }
  private buffer(bytes: number): WebGLBuffer { const gl = this.gl, b = gl.createBuffer()!; gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, bytes, gl.STATIC_DRAW); gl.bindBuffer(gl.ARRAY_BUFFER, null); return b; }
  private indices(count: number): WebGLBuffer { const gl = this.gl, vao = gl.getParameter(gl.VERTEX_ARRAY_BINDING) as WebGLVertexArrayObject | null, b = gl.createBuffer()!; gl.bindVertexArray(null); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, b); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, count * 4, gl.STATIC_DRAW); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, null); gl.bindVertexArray(vao); return b; }
  private attribute(b: WebGLBuffer, type: number, n: number, bytes: number, count: number, norm: boolean): THREE.BufferAttribute { const a = new THREE.GLBufferAttribute(b, type, n, bytes as 4, count) as unknown as THREE.BufferAttribute; a.normalized = norm; return a; }
  private shape(index: WebGLBuffer, count: number, from: THREE.BufferGeometry | null): THREE.BufferGeometry {
    const gl = this.gl, type = [gl.FLOAT, gl.BYTE, gl.FLOAT, gl.UNSIGNED_BYTE, gl.UNSIGNED_BYTE], g = new THREE.BufferGeometry(); PARTS.forEach(([name, n, bytes, norm], k) => g.setAttribute(name, from ? from.getAttribute(name) : this.attribute(this.on[k], type[k], n, bytes, this.v.size, norm))); g.setIndex(this.attribute(index, gl.UNSIGNED_INT, 1, 4, count, false));
    g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e5); g.boundingBox = new THREE.Box3(new THREE.Vector3(-1e5, -1e5, -1e5), new THREE.Vector3(1e5, 1e5, 1e5)); return g;
  }
  private make(): void {
    this.on = PARTS.map(([, n, bytes]) => this.buffer(this.v.size * n * bytes)); this.index = this.indices(this.i.size); this.geometry = this.shape(this.index, this.i.size, null);
    for (let k = 0; k < 3; k++) { if (this.few) { const n = this.joined[k]?.n ?? 3; this.joined[k] = { b: this.indices(n), n }; } this.layers[k] = this.few ? this.shape(this.joined[k].b, this.joined[k].n, this.geometry) : this.geometry; }
  }
  /** Room for more; what is there stays. */
  grow(verts: number, indices: number): void {
    const gl = this.gl, old = [...this.on, this.index], size = [...PARTS.map(([, n, bytes]) => this.v.size * n * bytes), this.i.size * 4], was = new Set([this.geometry, ...this.layers]); if (verts > this.v.size) this.v.grow(verts); if (indices > this.i.size) this.i.grow(indices); this.make();
    [...this.on, this.index].forEach((b, k) => { gl.bindBuffer(gl.COPY_READ_BUFFER, old[k]); gl.bindBuffer(gl.COPY_WRITE_BUFFER, b); gl.copyBufferSubData(gl.COPY_READ_BUFFER, gl.COPY_WRITE_BUFFER, 0, 0, size[k]); }); gl.bindBuffer(gl.COPY_READ_BUFFER, null); gl.bindBuffer(gl.COPY_WRITE_BUFFER, null); for (const g of was) g.dispose(); for (const b of old) gl.deleteBuffer(b);
  }
  write(m: TileData, v0: number, i0: number, count: number): void {
    const gl = this.gl, idx = new Uint32Array(m.data, m.verts * BYTES, count); for (let i = 0; i < count; i++) idx[i] += v0; let from = 0;
    PARTS.forEach(([, n, bytes], k) => { const b = n * bytes; gl.bindBuffer(gl.COPY_WRITE_BUFFER, this.on[k]); gl.bufferSubData(gl.COPY_WRITE_BUFFER, v0 * b, new Uint8Array(m.data, from, m.verts * b)); from += m.verts * b; }); gl.bindBuffer(gl.COPY_WRITE_BUFFER, this.index); gl.bufferSubData(gl.COPY_WRITE_BUFFER, i0 * 4, idx); gl.bindBuffer(gl.COPY_WRITE_BUFFER, null);
  }
  /** Puts the index ranges of program k one after the other: `runs` gets the new places. */
  join(k: number, from: Run[], runs: Run[]): void {
    const gl = this.gl; let n = 0; for (const r of from) n += r.count; let j = this.joined[k];
    if (n > j.n) { gl.deleteBuffer(j.b); n = Math.ceil(n * 1.3); j = this.joined[k] = { b: this.indices(n), n }; this.layers[k].setIndex(this.attribute(j.b, gl.UNSIGNED_INT, 1, 4, n, false)); } // never dispose() of one of these shapes alone: three.js would delete the vertices, which all of them share
    gl.bindBuffer(gl.COPY_READ_BUFFER, this.index); gl.bindBuffer(gl.COPY_WRITE_BUFFER, j.b); n = 0; from.forEach((r, i) => { const o = (runs[i] ??= { x: 0, y: 0, z: 0, r: 0, at: 0, count: 0 }); o.x = r.x; o.y = r.y; o.z = r.z; o.r = r.r; o.at = n; o.count = r.count; if (r.count) gl.copyBufferSubData(gl.COPY_READ_BUFFER, gl.COPY_WRITE_BUFFER, r.at * 4, n * 4, r.count * 4); n += r.count; }); runs.length = from.length;
    gl.bindBuffer(gl.COPY_READ_BUFFER, null); gl.bindBuffer(gl.COPY_WRITE_BUFFER, null);
  }
  dispose(): void { for (const g of new Set([this.geometry, ...this.layers])) g.dispose(); for (const b of [...this.on, this.index, ...this.joined.map((j) => j.b)]) this.gl.deleteBuffer(b); }
}

/** state: 0 not there, 1 in the worker, 2 waiting for its place on the card, 3 there. runs: everything of it, then what each of the three programs draws. */
interface Tile { key: number; lod: 0 | 1; ix: number; iy: number; state: 0 | 1 | 2 | 3; data: TileData | null; used: number; dist: number; shown: boolean; n: number; v0: number; vn: number; i0: number; in: number; area: number[]; runs: Run[]; way: number }

/**
 * Detailed ground around the camera: finished tiles of 32 m, then of 64 m (tools/ground/bake.ts), decoded in a worker.
 * `mesh` stands for all of them, but no camera of the game sees it (layer mask 0); the grass blades draw it from above to learn what lies where (vegetation/turf.ts).
 * The picture is made by three `layers` with the same vertices, one for each program of the ground shader.
 */
export class NearGround {
  readonly mesh: GroundBatch; readonly layers: RunMesh[]; readonly entry: (Tile | null)[] = new Array<Tile | null>(ENTRIES).fill(null); private free: number[] = []; private store: Store; private worker: Worker; private tiles = new Map<number, Tile>(); private pending = 0; private at = new THREE.Vector3(1e9, 0, 0); private from = new THREE.Vector3(1e9, 0, 0); private dirty = true; private tick = 0; private sel = 0; private shrink = 1; private full = new THREE.Vector3(1e9, 0, 1e9); private ready = new Set<Tile>(); private wait: (() => void)[] = []; private drawn: Tile[] = []; private joined: Run[][] = [[], [], []];
  /** Reach of the fine and of the coarse tiles; so many bytes may lie on the card. */ r0 = 52; r1 = 140; most = 24e6; stats = { tiles: 0, bytes: 0, ms: 0, built: 0 }; get reach(): number { return this.r1 * this.shrink; }
  /** 64 m cells of the core (23 x 23, row 0 = south) that the detailed tiles draw; the coarse ground hides there. */
  readonly covered = new Uint8Array(TILES[1] ** 2); onCovered: (() => void) | null = null; onMaps: ((m: GroundMaps) => void) | null = null;
  /** Pieces of the ground file: 0 not asked for, 1 on the way, 2 here, 3 could not be had. So many of either kind may lie in memory, the farthest ones go. */
  private has = new Uint8Array(2 * PIECES * PIECES); keep = 24; /** A piece is needed now. */ onMissing: ((piece: number) => void) | null = null;

  constructor(renderer: THREE.WebGLRenderer, init: InitMessage, private ground: HeightGrid, materials: THREE.Material[], verts: number, few: boolean) {
    for (let i = ENTRIES; i--; ) this.free.push(i); const s = (this.store = new Store(renderer, verts, few)); this.mesh = new GroundBatch(this, s.geometry, materials[0]); this.layers = materials.map((m, k) => { const l = new RunMesh(s.layers[k], m, m.name); l.most = few ? 2 : 0; return l; });
    this.worker = new Worker(new URL('./worker.ts', import.meta.url), { type: 'module', name: 'ground' }); this.worker.onmessage = (e: MessageEvent<TileReply>) => this.receive(e.data); this.worker.postMessage(init);
  }
  /** Hands over a piece of the ground file; null when it could not be loaded: then the coarse ground stays there and the piece is asked for again a little later. */
  add(piece: number, data: ArrayBuffer | null): void { this.has[piece] = data ? 2 : 3; this.dirty = true; if (data) this.worker.postMessage({ piece, data } satisfies PieceMessage, [data]); else setTimeout(() => { this.has[piece] = 0; this.dirty = true; }, 20000); }
  /** From a place to the nearest point of a piece. */
  private away(k: number, x: number, z: number): number { const i = k % (PIECES * PIECES), x0 = CORE.x0 + (i % PIECES) * PIECE, z1 = -CORE.y0 - Math.floor(i / PIECES) * PIECE; return Math.hypot(Math.max(x0 - x, 0, x - x0 - PIECE), Math.max(z1 - PIECE - z, 0, z - z1)); }
  private forget(): void {
    for (let lod = 0; lod < 2; lod++) { let n = 0, far = -1, d = 0; for (let i = 0; i < PIECES * PIECES; i++) { const k = lod * PIECES * PIECES + i; if (this.has[k] !== 2) continue; n++; const e = this.away(k, this.at.x, this.at.z); if (e > d) { d = e; far = k; } } if (n > this.keep && d > (lod ? this.r1 : this.r0) + 64) { this.has[far] = 0; this.worker.postMessage({ forget: far } satisfies ForgetMessage); } }
  }
  /** The nearest piece within reach and `more` metres that nobody has asked for yet, -1 when there is none; it counts as asked for from now on. */
  next(x: number, z: number, more: number): number { let best = -1, d = 1e9; for (let k = 0; k < this.has.length; k++) { const r = k < PIECES * PIECES ? this.r0 : this.r1; if (this.has[k] || !r) continue; const e = this.away(k, x, z); if (e < r + more && e < d) { d = e; best = k; } } if (best >= 0) this.has[best] = 1; return best; }
  private get(lod: 0 | 1, ix: number, iy: number): Tile | null {
    const n = TILES[lod]; if (ix < 0 || iy < 0 || ix >= n || iy >= n) return null; const key = lod * 4096 + iy * 64 + ix; let t = this.tiles.get(key); if (!t) { t = { key, lod, ix, iy, state: 0, data: null, used: 0, dist: 0, shown: false, n: -1, v0: 0, vn: 0, i0: 0, in: 0, area: [], runs: [], way: 0 }; this.tiles.set(key, t); } return t;
  }
  private distance(ix: number, iy: number, size: number): number { const x0 = CORE.x0 + ix * size, z1 = -(CORE.y0 + iy * size), dx = Math.max(x0 - this.at.x, 0, this.at.x - x0 - size), dz = Math.max(z1 - size - this.at.z, 0, this.at.z - z1); return Math.hypot(dx, dz, this.at.y); }
  private receive(r: TileReply): void {
    if (r.maps) { this.onMaps?.(r.maps); return; } const t = this.tiles.get(r.id); this.pending--; this.stats.ms = r.ms; this.stats.built++; this.dirty = true; if (!t) { this.back(r.tile); return; }
    if (r.tile) { t.data = r.tile; t.state = 2; this.ready.add(t); } else { t.state = 3; t.runs = []; } // nothing lies there
  }
  private back(m: TileData | null): void { if (m) this.worker.postMessage({ back: m.data } satisfies BackMessage, [m.data]); }
  /** Draw with these programs from now on: with three, or with one for everything. */
  use(materials: THREE.Material[]): void { const one = materials.length === 1; this.mesh.material = materials[0]; this.layers.forEach((l, k) => { l.visible = k < materials.length; l.material = materials[one ? 0 : k]; }); if (one !== this.one) { this.one = one; this.from.x = 1e9; this.arrange(this.drawn); } }
  private one = false;
  /** Meshes that nobody sees, for making programs ahead of time (renderer.compile). */
  samples(materials: THREE.Material[]): THREE.Group { const g = new THREE.Group(); g.add(...materials.map((m) => new RunMesh(this.store.geometry, m, m.name))); return g; }
  /** Resolves once everything wanted around the camera is on the GPU. */
  settled(): Promise<void> { return new Promise((ok) => this.wait.push(ok)); }

  /** bytes: so much may go to the card now, but at least one tile. */
  update(eye: THREE.Vector3, bytes = 2e5): void {
    this.tick++; const h = Math.max(0, eye.y - this.ground.height(eye.x, eye.z) - 2), moved = Math.hypot(eye.x - this.at.x, eye.z - this.at.z, h - this.at.y);
    for (const t of this.ready) { if (bytes <= 0) break; if (t.used < this.sel) { this.tiles.delete(t.key); this.ready.delete(t); this.back(t.data); continue; } const m = t.data!; if (!this.place(t, m)) break; this.ready.delete(t); bytes -= t.vn * BYTES + t.in * 4; t.data = null; this.back(m); this.dirty = true; }
    if (moved > 1.5) { this.at.set(eye.x, h, eye.z); this.dirty = true; if (moved > 60) { this.shrink = 1; this.full.x = 1e9; } } if (!this.dirty && this.tick % 15) return; this.dirty = false; this.sel++;
    const was = this.drawn, want: Tile[] = [], n = TILES[1], reach = this.r1 * this.shrink, list = (this.drawn = [] as Tile[]); let change = false; for (const t of was) t.shown = false;
    for (let iy = 0, k = 0; iy < n; iy++) for (let ix = 0; ix < n; ix++, k++) { const d = this.distance(ix, iy, SIZE[1]), ok = d < reach && this.node(ix, iy, d, want, list) ? 1 : 0; if (this.covered[k] !== ok) { this.covered[k] = ok; change = true; } }
    for (const t of list) t.shown = true; if (change) this.onCovered?.(); this.arrange(was);
    this.forget(); want.sort((a, b) => a.dist - b.dist); let open = 0; for (const t of want) { const k = pieceOf(t.lod, t.ix, t.iy); if (!this.has[k]) { this.has[k] = 1; this.onMissing?.(k); } if (this.has[k] !== 3) open++; if (this.has[k] !== 2 || this.pending >= 8) continue; t.state = 1; this.pending++; const s = SIZE[t.lod], m = PIECE / s; this.worker.postMessage({ id: t.key, from: k, at: (t.iy % m) * m + (t.ix % m), u0: t.ix * s, v1: CORE.side - t.iy * s } satisfies TileRequest); }
    this.stats.tiles = list.length; this.stats.bytes = this.store.bytes; if (this.shrink < 1 && Math.hypot(this.at.x - this.full.x, this.at.z - this.full.z) > 24) this.shrink = Math.min(1, this.shrink + 0.004);
    if (this.wait.length && !open && !this.pending && !this.ready.size) { for (const f of this.wait) f(); this.wait = []; }
  }
  /** Adds what should be drawn for one 64 m cell; false when nothing of it is ready yet. */
  private node(ix: number, iy: number, d: number, want: Tile[], list: Tile[]): boolean {
    const near = d < this.r0 * this.shrink, t = this.get(1, ix, iy)!, kids: Tile[] = []; let ready = true; t.dist = d;
    for (let k = 0; k < 4; k++) { const q = this.get(0, ix * 2 + (k & 1), iy * 2 + (k >> 1)); if (!q) continue; if (near) { q.used = this.sel; q.dist = this.distance(q.ix, q.iy, SIZE[0]) + 30; if (q.state === 0) want.push(q); } if (q.state !== 3) ready = false; kids.push(q); }
    // The coarse tile under four finished fine ones is only kept while there is room; the fine ones stay until the coarse one is there.
    if (near && ready) { t.used = this.sel - 1; list.push(...kids); return true; } t.used = this.sel; if (t.state === 0) want.push(t);
    if (t.state === 3) { list.push(t); return true; } if (!ready) return false; for (const q of kids) q.used = this.sel; list.push(...kids); return true;
  }
  /** Hands the tiles that are drawn to the meshes, the nearest first, so that hidden ground costs little; or, where every range costs a call, in the order of their directions. */
  private arrange(was: Tile[]): void {
    const list = this.drawn, same = was.length === list.length && was.every((t, i) => t === list[i]), far = Math.hypot(this.at.x - this.from.x, this.at.z - this.from.z) > 12; if (same && !far) return; this.from.copy(this.at); const few = this.store.few, order = list.filter((t) => t.runs.length);
    for (const t of order) { const r = t.runs[0]; t.way = few ? Math.atan2(r.z - this.at.z, r.x - this.at.x) : Math.hypot(r.x - this.at.x, r.z - this.at.z) - r.r; } order.sort((a, b) => a.way - b.way); this.mesh.items = order.map((t) => t.runs[0]); this.mesh.version++;
    this.layers.forEach((l, k) => { const runs = this.one && k ? [] : order.map((t) => t.runs[this.one ? 0 : k + 1]); if (few) { this.store.join(k, runs, this.joined[k]); l.items = this.joined[k]; } else l.items = runs; l.version++; });
  }
  /** Finds a place on the card for a finished tile, taking it from the tiles that have not been wanted for the longest time. */
  private place(t: Tile, m: TileData): boolean {
    const s = this.store, count = m.groups[0] + m.groups[1] + m.groups[2], vn = Math.ceil(m.verts / UNIT_V) * UNIT_V, n = Math.ceil(count / UNIT_I) * UNIT_I; let v0 = -1, i0 = -1;
    for (;;) {
      if (this.free.length) { v0 = s.v.take(vn); if (v0 >= 0 && (i0 = s.i.take(n)) < 0) { s.v.give(v0, vn); v0 = -1; } if (v0 >= 0) break; }
      let old: Tile | null = null; for (const q of this.tiles.values()) if (q.state === 3 && !q.shown && q.used < this.sel && (!old || q.used < old.used)) old = q; if (old) { this.drop(old); continue; }
      if (this.free.length && s.bytes < this.most) { s.grow(Math.max(s.v.size, Math.ceil((Math.max(s.v.used, s.v.size * 0.8) + vn) * 1.4)), Math.max(s.i.size, Math.ceil((Math.max(s.i.used, s.i.size * 0.8) + n) * 1.4))); this.mesh.geometry = s.geometry; this.layers.forEach((l, k) => { l.geometry = s.layers[k]; }); this.from.x = 1e9; continue; }
      this.full.copy(this.at); this.shrink = Math.max(0.35, this.shrink * 0.94); this.dirty = true; return false;
    }
    s.write(m, v0, i0, count); const [x, y, z, r] = m.sphere, run = (at: number, c: number): Run => ({ x, y, z, r, at, count: c }), [a, b, c] = m.groups; Object.assign(t, { v0, vn, i0, in: n, area: m.area, state: 3, n: this.free.pop()!, runs: [run(i0, count), run(i0, a), run(i0 + a, b), run(i0 + a + b, c)] }); this.entry[t.n] = t; return true;
  }
  private drop(t: Tile): void { if (t.n >= 0) { this.store.v.give(t.v0, t.vn); this.store.i.give(t.i0, t.in); this.entry[t.n] = null; this.free.push(t.n); } this.tiles.delete(t.key); }
  dispose(): void { this.worker.terminate(); this.store.dispose(); }
}
