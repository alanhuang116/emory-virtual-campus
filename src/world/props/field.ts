import * as THREE from 'three';
import type { QualitySettings } from '../../core/types.ts';
import { LAYER_SHADOW_PROXY } from '../../render/globals.ts';
import { dataTexture, type PropLibrary } from './library.ts';
import { propDepth, propMaterial, propUniforms, type PropUniforms } from './material.ts';

/** One placed prop, world units. `tilt` = ground slope along the prop's own X and Z axes (rise per metre). */
export interface Placed { type: number; x: number; y: number; z: number; heading: number; sx?: number; sy?: number; tilt?: [number, number]; color?: number; bits?: number; a?: number; b?: number }

/** Shows an object to exactly one camera (a shadow cascade), whatever its layer mask says. */
class OnlyFor extends THREE.Layers { target: THREE.Layers | null = null; override test(l: THREE.Layers): boolean { return l === this.target; } }

const UNUSED = new THREE.BufferAttribute(new Float32Array(64 * 3), 3);
/** Growing list of (piece, instance) pairs drawn with one call. */
export class PieceList {
  data = new Uint32Array(4096); n = 0; private range = { start: 0, count: 0 }; private attr: THREE.InstancedBufferAttribute; readonly geo = new THREE.InstancedBufferGeometry(); readonly mesh: THREE.Mesh;
  constructor(index: THREE.BufferAttribute, material: THREE.Material, name: string) {
    this.attr = new THREE.InstancedBufferAttribute(this.data, 2); this.attr.setUsage(THREE.DynamicDrawUsage); this.geo.setIndex(index); this.geo.setAttribute('aPiece', this.attr); this.geo.instanceCount = 0; this.geo.setAttribute('normal', UNUSED); // without it three.js switches to flat shading
    this.mesh = new THREE.Mesh(this.geo, material); this.mesh.frustumCulled = false; this.mesh.matrixAutoUpdate = false; this.mesh.name = name; this.mesh.visible = false; this.mesh.raycast = () => {};
  }
  push(piece: number, count: number, inst: number): void {
    let k = this.n * 2; if (k + count * 2 > this.data.length) { const d = new Uint32Array(this.data.length * 2 + count * 2); d.set(this.data); this.data = d; }
    const d = this.data; for (let i = 0; i < count; i++) { d[k++] = piece + i; d[k++] = inst; } this.n += count;
  }
  /** Send entries from `from` on to the GPU. */
  commit(from = 0): void {
    if (this.attr.array !== this.data) { this.geo.deleteAttribute('aPiece'); this.geo.dispose(); this.attr = new THREE.InstancedBufferAttribute(this.data, 2); this.attr.setUsage(THREE.DynamicDrawUsage); this.geo.setAttribute('aPiece', this.attr); from = 0; }
    this.geo.instanceCount = this.n; this.mesh.visible = this.n > 0; if (this.n > from) { this.range.start = from * 2; this.range.count = (this.n - from) * 2; this.attr.updateRanges.push(this.range); this.attr.needsUpdate = true; }
  }
}

const CELL = 32, MAXLOD = 4;
const BUDGET: Record<string, number> = { low: 24000, medium: 40000, high: 90000, ultra: 170000 };

/** Moving objects are drawn from their own matrix list; the traffic fills it every frame. */
export interface Mover { type: number; slot: number; x: number; y: number; z: number; r: number }
/** Matrix slots of row 0: the traffic counts up from 0, single objects count down from the end. */
export const SLOTS = 512;

/** A library model as an ordinary scene object: put it anywhere in the scene and move it; it is drawn by the shared draws of PropField, with their materials and shadows. */
export class PropNode extends THREE.Object3D {
  readonly isPropNode = true; tint: THREE.Color; bits = 0; /** @internal */ slot = -1; /** @internal */ shown = false; /** @internal */ mover: Mover;
  constructor(readonly kind: number, colour: number, bits = 0) { super(); this.tint = new THREE.Color(colour); this.bits = bits; this.mover = { type: kind, slot: 0, x: 0, y: 0, z: 0, r: 1 }; }
}

/** All placed props: picks what is near and in view, chooses levels of detail and feeds a handful of instanced draws. */
export class PropField {
  readonly uniforms: PropUniforms; readonly group = new THREE.Group(); movers: Mover[] = []; moverCount = 0; /** Triangles in the last main list. */ tris = 0;
  /** 16 floats per mover slot: three matrix rows (world), then colour (linear rgb) and bits. Write, then set `dynDirty` to the number of slots used. */ dyn = new Float32Array(SLOTS * 16); dynDirty = 0; private dynRange = { start: 0, count: SLOTS * 16 }; private live: PropNode[] = []; private freed: number[] = []; private liveNow = 0; /** The instance texture that the GPU already holds completely. */ private loaded: THREE.Texture | null = null;
  private solid: PieceList; private thin: PieceList; private veh: PieceList; private lists: PieceList[]; private near: [PieceList, PieceList]; private far: PieceList; private only: [OnlyFor, OnlyFor] = [new OnlyFor(), new OnlyFor()];
  private n = 0; private px = new Float32Array(0); private py = new Float32Array(0); private pz = new Float32Array(0); private pr = new Float32Array(0); private ph = new Float32Array(0); private pc = new Float32Array(0); private pt = new Uint16Array(0); private off = new Uint8Array(0); /** Place of item i of the last `set` in the sorted lists. */ private where = new Int32Array(0);
  private cells: { x: number; y: number; z: number; r: number; from: number; to: number }[] = [];
  private lodStart: Int32Array; private lodCount: Int32Array; private lodDist: Float32Array; private lods: Uint8Array; private castNear: Uint8Array; private castFar: Uint8Array; private radius: Float32Array; private mid: Float32Array; private high: Float32Array;
  private planes = new Float32Array(20); private lastPos = new THREE.Vector3(1e9, 0, 0); private lastDir = new THREE.Vector3(); private lastFov = 0; private nearAt = [new THREE.Vector3(1e9, 0, 0), new THREE.Vector3(1e9, 0, 0)]; private farAt = new THREE.Vector3(1e9, 0, 0);
  private dir = new THREE.Vector3(); private pos = new THREE.Vector3(); private f = new THREE.Vector3(); private m = new THREE.Matrix4(); private scale = 1; private tier = 'medium'; private base = 1; private stat = [0, 0, 0, 0, 0]; private age = 0; dirty = true; showLod = -1;

  constructor(readonly lib: PropLibrary, private scene: THREE.Scene) {
    this.uniforms = propUniforms(lib); const q = lib.piece, ix = new Uint8Array(q * 6); for (let i = 0; i < q; i++) ix.set([i * 4, i * 4 + 1, i * 4 + 2, i * 4, i * 4 + 2, i * 4 + 3], i * 6);
    const index = new THREE.BufferAttribute(ix, 1), depth = propDepth(lib, this.uniforms), solid = propMaterial(lib, this.uniforms, 'solid'), hidden = new THREE.MeshBasicMaterial(); hidden.name = 'props-shadow-only';
    this.solid = new PieceList(index, solid, 'props'); this.thin = new PieceList(index, propMaterial(lib, this.uniforms, 'thin'), 'props-thin'); this.veh = new PieceList(index, propMaterial(lib, this.uniforms, 'vehicle'), 'props-vehicles');
    this.lists = [this.solid, this.thin, this.veh]; for (const l of this.lists) { l.mesh.receiveShadow = true; this.group.add(l.mesh); } this.thin.mesh.renderOrder = 2;
    this.near = [0, 1].map((i) => { const l = new PieceList(index, hidden, `props-shadow-${i}`); l.mesh.castShadow = true; l.mesh.customDepthMaterial = depth; l.mesh.layers = this.only[i]; this.group.add(l.mesh); return l; }) as [PieceList, PieceList];
    this.far = new PieceList(index, hidden, 'props-shadow-far'); this.far.mesh.castShadow = true; this.far.mesh.customDepthMaterial = depth; this.far.mesh.layers.set(LAYER_SHADOW_PROXY); this.group.add(this.far.mesh);
    const T = lib.types, k = T.length; this.lodStart = new Int32Array(k * MAXLOD * 3); this.lodCount = new Int32Array(k * MAXLOD * 3); this.lodDist = new Float32Array(k * MAXLOD); this.lods = new Uint8Array(k); this.castNear = new Uint8Array(k); this.castFar = new Uint8Array(k); this.radius = new Float32Array(k); this.mid = new Float32Array(k); this.high = new Float32Array(k);
    T.forEach((t, i) => {
      this.lods[i] = t.lod.length; this.castNear[i] = t.near ?? 0; this.castFar[i] = t.proxy ?? 0; const hx = Math.max(-t.lo[0], t.hi[0]), hz = Math.max(-t.lo[2], t.hi[2]), hy = (t.hi[1] - t.lo[1]) / 2; this.radius[i] = Math.hypot(hx, hz, hy); this.mid[i] = (t.hi[1] + t.lo[1]) / 2; this.high[i] = t.hi[1];
      t.d.forEach((d, j) => { this.lodDist[i * MAXLOD + j] = d; });
    }); this.levels();
    for (const l of this.lists) l.mesh.onBeforeRender = this.sync; for (const l of this.near) l.mesh.onBeforeShadow = this.sync; scene.add(this.group);
  }

  /** Where the pieces of every level are. A level that has not arrived yet is drawn as the next coarser one. */
  private levels(): void {
    const { types, have } = this.lib; types.forEach((t, i) => t.lod.forEach((_, j) => {
      const l = t.lod.find((r, k) => k >= j && [0, 2, 4].every((g) => !r[g + 1] || r[g] + r[g + 1] <= have)); for (let g = 0; g < 3; g++) { const o = (i * MAXLOD + j) * 3 + g; this.lodStart[o] = l ? l[g * 2] : 0; this.lodCount[o] = l ? l[g * 2 + 1] : 0; }
    }));
  }

  set(items: Placed[]): void {
    const key = (p: Placed) => (Math.floor(p.x / CELL) + 512) * 1024 + (Math.floor(p.z / CELL) + 512), cull = (p: Placed) => this.lodDist[p.type * MAXLOD + this.lods[p.type] - 1] * Math.max(1, p.sy ?? 1);
    const s = items.map((p, i) => ({ p, i, k: key(p), c: cull(p) })).sort((a, b) => a.k - b.k || b.c - a.c), n = (this.n = s.length), rows = 1 + Math.max(1, Math.ceil((n * 2) / 2048)), u = new Uint32Array(2048 * rows * 4), f = new Float32Array(u.buffer); /* row 0 belongs to the movers */
    this.px = new Float32Array(n); this.py = new Float32Array(n); this.pz = new Float32Array(n); this.pr = new Float32Array(n); this.ph = new Float32Array(n); this.pc = new Float32Array(n); this.pt = new Uint16Array(n); this.off = new Uint8Array(n); this.where = new Int32Array(n); this.cells = []; let cell: PropField['cells'][number] | null = null, last = NaN;
    const sn = (v: number) => Math.round(Math.max(-1, Math.min(1, v)) * 32767) & 65535, half = THREE.DataUtils.toHalfFloat;
    s.forEach(({ p, i: from, k, c }, i) => {
      this.where[from] = i;
      const o = 8192 + i * 8, sx = p.sx ?? 1, sy = p.sy ?? 1, t = p.type, tl = p.tilt ?? [0, 0]; f[o] = p.x; f[o + 1] = p.y; f[o + 2] = p.z; f[o + 3] = (p.heading * Math.PI) / 180; u[o + 4] = sn(tl[0]) | (sn(tl[1]) << 16); u[o + 5] = half(sx) | (half(sy) << 16);
      const col = p.color ?? 0xffffff; u[o + 6] = ((col >> 16) & 255) | (((col >> 8) & 255) << 8) | ((col & 255) << 16) | ((p.bits ?? 0) << 24); u[o + 7] = (p.a ?? 0) | ((p.b ?? 0) << 8) | ((Math.imul(i + 1, 40503) & 65535) << 16);
      const r = this.radius[t] * Math.max(sx, sy); this.px[i] = p.x; this.py[i] = p.y + this.mid[t] * sy; this.pz[i] = p.z; this.pr[i] = r; this.ph[i] = this.high[t] * sy; this.pc[i] = c; this.pt[i] = t;
      if (k !== last || !cell) { cell = { x: (Math.floor(p.x / CELL) + 0.5) * CELL, y: p.y, z: (Math.floor(p.z / CELL) + 0.5) * CELL, r: 0, from: i, to: i }; this.cells.push(cell); last = k; } cell.to = i + 1; cell.r = Math.max(cell.r, Math.hypot(p.x - cell.x, this.py[i] - cell.y, p.z - cell.z) + r);
    });
    this.uniforms.uPropInst.value?.dispose(); const tex = (this.uniforms.uPropInst.value = dataTexture(u, 2048, rows)); tex.onUpdate = () => { this.loaded = tex; }; f.set(this.dyn.subarray(0, SLOTS * 16)); this.dyn = f; this.dirty = true;
  }
  /** Take item i of the last `set` out of the scene or put it back. */
  hide(i: number, away: boolean): void { this.off[this.where[i]] = away ? 1 : 0; this.dirty = true; }
  isHidden(i: number): boolean { return this.off[this.where[i]] > 0; }

  /** One library model as a scene object. `dispose` it when it is no longer needed. */
  node(type: string, colour = 0xffffff, bits = 0): PropNode {
    const t = this.lib.index.get(type); if (t === undefined) throw new Error(`no prop "${type}"`); const n = new PropNode(t, colour, bits); n.name = type; n.slot = n.mover.slot = this.freed.pop() ?? SLOTS - 1 - this.live.length; this.live.push(n); return n;
  }
  release(o: THREE.Object3D): void { o.traverse((c) => { const n = c as PropNode, i = n.isPropNode ? this.live.indexOf(n) : -1; if (i >= 0) { this.live.splice(i, 1); this.freed.push(n.slot); n.shown = false; } }); }
  private showing(): void {
    this.liveNow = 0; for (const n of this.live) {
      let o: THREE.Object3D | null = n, on = true; while (o.parent && on) { on = o.visible; o = o.parent; } n.shown = on && o === this.scene; if (!n.shown) continue; this.liveNow++;
      const e = n.matrixWorld.elements, m = n.mover, y = this.mid[n.kind]; m.x = e[12] + e[4] * y; m.y = e[13] + e[5] * y; m.z = e[14] + e[6] * y; m.r = this.radius[n.kind] + 0.5;
    }
  }
  /** Copy the matrices of single objects just before they are drawn, when everybody has moved them. */
  private sync = (): void => {
    if (!this.liveNow) return; const D = this.dyn; for (const n of this.live) { if (!n.shown) continue; const e = n.matrixWorld.elements, o = n.slot * 16; for (let r = 0; r < 3; r++) { D[o + r * 4] = e[r]; D[o + r * 4 + 1] = e[4 + r]; D[o + r * 4 + 2] = e[8 + r]; D[o + r * 4 + 3] = e[12 + r]; } D[o + 12] = n.tint.r; D[o + 13] = n.tint.g; D[o + 14] = n.tint.b; D[o + 15] = n.bits; } this.upload();
  };
  private upload(): void { const t = this.uniforms.uPropInst.value; if (!t) return; if (t === this.loaded && !t.updateRanges.includes(this.dynRange)) t.updateRanges.push(this.dynRange); t.needsUpdate = true; }

  setQuality(q: QualitySettings): void { this.tier = q.tier; this.base = { low: 0.65, medium: 1, high: 1.45, ultra: 2 }[q.tier]; this.scale = this.base; this.only[0].target = this.only[1].target = null; this.dirty = true; }

  private frustum(cam: THREE.PerspectiveCamera): void {
    const e = this.m.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse).elements, p = this.planes, rows = [[1, 0], [-1, 0], [1, 1], [-1, 1], [1, 2]];
    rows.forEach(([s, r], i) => { let a = e[3] + s * e[r], b = e[7] + s * e[4 + r], c = e[11] + s * e[8 + r], d = e[15] + s * e[12 + r]; const l = 1 / Math.hypot(a, b, c); p[i * 4] = a * l; p[i * 4 + 1] = b * l; p[i * 4 + 2] = c * l; p[i * 4 + 3] = d * l; });
  }
  private inside(x: number, y: number, z: number, r: number): boolean { const p = this.planes; for (let i = 0; i < 20; i += 4) if (p[i] * x + p[i + 1] * y + p[i + 2] * z + p[i + 3] < -r) return false; return true; }
  private add(t: number, l: number, inst: number): number {
    const k = (t * MAXLOD + l) * 3, c = this.lodCount, s = this.lodStart; if (c[k]) this.solid.push(s[k], c[k], inst); if (c[k + 1]) this.thin.push(s[k + 1], c[k + 1], inst); if (c[k + 2]) this.veh.push(s[k + 2], c[k + 2], inst); return (c[k] + c[k + 1] + c[k + 2]) * 32;
  }
  private level(t: number, d: number, k = this.scale): number { const o = t * MAXLOD, n = this.lods[t]; for (let l = 0; l < n; l++) if (d < this.lodDist[o + l] * k) return l; return -1; }

  update(cam: THREE.PerspectiveCamera, focus: THREE.Vector3, height: number): void {
    cam.updateMatrixWorld(); cam.getWorldPosition(this.pos); cam.getWorldDirection(this.dir); this.uniforms.uPropView.value.x = (2 * Math.tan((cam.fov * Math.PI) / 360)) / Math.max(1, height); this.uniforms.uPropView.value.y = this.uniforms.uEmTime?.value ?? 0;
    if (this.lib.step()) { this.levels(); this.dirty = true; }
    const moved = this.pos.distanceToSquared(this.lastPos) > 0.06 || this.dir.dot(this.lastDir) < 0.99995 || cam.fov !== this.lastFov || this.dirty;
    if (moved) { this.lastPos.copy(this.pos); this.lastDir.copy(this.dir); this.lastFov = cam.fov; this.frustum(cam); this.build(); }
    this.showing(); this.moving(moved); this.shadows(focus); this.dirty = false;
  }
  private build(): void {
    for (const l of this.lists) l.n = 0; let tris = 0; const { x, y, z } = this.pos, S = this.scale;
    for (const c of this.cells) {
      const d = Math.hypot(c.x - x, c.y - y, c.z - z) - c.r; if (this.pc[c.from] * S < d || !this.inside(c.x, c.y, c.z, c.r + 0.5)) continue;
      for (let i = c.from; i < c.to; i++) {
        if (this.pc[i] * S < d) break; if (this.off[i]) continue; const dx = this.px[i] - x, dy = this.py[i] - y, dz = this.pz[i] - z, e = Math.sqrt(dx * dx + dy * dy + dz * dz), l = this.showLod >= 0 ? Math.min(this.showLod, this.lods[this.pt[i]] - 1) : this.level(this.pt[i], e); if (l < 0) continue;
        if (e > 6 && !this.inside(this.px[i], this.py[i], this.pz[i], this.pr[i] + 0.4)) continue; tris += this.add(this.pt[i], l, i);
      }
    }
    this.tris = tris; const b = BUDGET[this.tier] ?? 40000; if (this.showLod < 0) { if (tris > b) this.scale = Math.max(0.35 * this.base, this.scale * Math.max(0.8, Math.sqrt(b / tris))); else if (tris < b * 0.7 && this.scale < this.base) this.scale = Math.min(this.base, this.scale * 1.02); }
    this.stat[0] = this.solid.n; this.stat[1] = this.thin.n; this.stat[2] = this.veh.n;
  }
  private moving(all: boolean): void {
    if (this.dynDirty) { this.upload(); this.dynDirty = 0; }
    const L = this.lists; for (let i = 0; i < 3; i++) L[i].n = this.stat[i];
    for (let i = 0; i < this.moverCount; i++) this.moverIn(this.movers[i]); for (const n of this.live) if (n.shown) this.moverIn(n.mover, Math.max(1, this.scale));
    for (let i = 0; i < 3; i++) L[i].commit(all ? 0 : this.stat[i]);
  }
  private moverIn(m: Mover, k = this.scale): void { const l = this.level(m.type, Math.hypot(m.x - this.pos.x, m.y - this.pos.y, m.z - this.pos.z), k); if (l >= 0 && this.inside(m.x, m.y, m.z, m.r)) this.add(m.type, l, (0x80000000 | m.slot) >>> 0); }
  private moverCast(l: PieceList, m: Mover, x: number, z: number, half: number, lod: number): void { if (this.castNear[m.type] >= lod && Math.hypot(m.x - x, m.z - z) < half * 1.42 + m.r) this.castOne(l, m.type, lod, (0x80000000 | m.slot) >>> 0); }
  private cast(list: PieceList, x: number, z: number, reach: number, lod: number, need: number): void {
    for (const c of this.cells) {
      if (Math.abs(c.x - x) > reach + CELL || Math.abs(c.z - z) > reach + CELL) continue;
      for (let i = c.from; i < c.to; i++) { if (this.off[i]) continue; const t = this.pt[i], g = need === 9 ? this.castFar[t] : this.castNear[t] >= need ? 1 : 0; if (!g || Math.hypot(this.px[i] - x, this.pz[i] - z) > reach + Math.min(24, this.ph[i] * 1.6)) continue; this.castOne(list, t, lod, i); }
    }
  }
  private castOne(list: PieceList, t: number, lod: number, inst: number): void { const k = (t * MAXLOD + Math.min(lod, this.lods[t] - 1)) * 3; if (this.lodCount[k]) list.push(this.lodStart[k], this.lodCount[k], inst); if (this.lodCount[k + 2]) list.push(this.lodStart[k + 2], this.lodCount[k + 2], inst); }
  private shadows(focus: THREE.Vector3): void {
    if (!this.only[0].target || this.age++ % 240 === 0) for (let i = 0; i < 2; i++) this.only[i].target = (this.scene.getObjectByName(`sun-cascade-${i}`) as THREE.DirectionalLight | undefined)?.shadow.camera.layers ?? null;
    this.f.copy(this.dir).setY(0).normalize();
    for (let i = 0; i < 2; i++) {
      const half = i ? 42 : 11, x = focus.x + this.f.x * half * 0.55, z = focus.z + this.f.z * half * 0.55, a = this.nearAt[i], l = this.near[i], all = this.dirty || Math.hypot(a.x - x, a.z - z) > (i ? 4 : 1.2);
      if (all) { a.set(x, 0, z); l.n = 0; this.cast(l, x, z, half * 1.2 + (i ? 4 : 1.5), i + 1, i + 1); this.stat[3 + i] = l.n; } l.n = this.stat[3 + i];
      for (let j = 0; j < this.moverCount; j++) this.moverCast(l, this.movers[j], x, z, half, i + 1); for (const n of this.live) if (n.shown) this.moverCast(l, n.mover, x, z, half, i + 1); l.commit(all ? 0 : this.stat[3 + i]);
    }
    if (this.dirty || Math.hypot(this.farAt.x - focus.x, this.farAt.z - focus.z) > 14) { this.farAt.copy(focus); this.far.n = 0; this.cast(this.far, focus.x, focus.z, this.tier === 'low' ? 0 : 175, 3, 9); this.far.commit(); }
  }
  dispose(): void { this.group.removeFromParent(); }
}
