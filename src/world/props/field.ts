import * as THREE from 'three';
import type { QualitySettings } from '../../core/types.ts';
import { CAST, LAMP_LISTS, LAYER_SHADOW_LAMP, LAYER_SHADOW_MOVING, LAYER_SHADOW_PROXY, type LampShot } from '../../render/globals.ts';
import { daylight } from '../../render/post.ts';
import { dataTexture, type PropLibrary } from './library.ts';
import { propDepth, propMaterial, propUniforms, type PropUniforms } from './material.ts';

/** One placed prop, world units. `tilt` = ground slope along the prop's own X and Z axes (rise per metre); `roof` = stands behind the parapet of a high deck: nobody sees it from below. `sx` = width, `sy` = height and depth (a panel of a fence); with `round`, `sx` = width and depth, `sy` = height (a disc). */
export interface Placed { type: number; x: number; y: number; z: number; heading: number; sx?: number; sy?: number; tilt?: [number, number]; round?: boolean; color?: number; bits?: number; a?: number; b?: number; roof?: boolean }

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
    this.geo.instanceCount = this.n; this.mesh.visible = this.n > 0; if (this.n <= from) return;
    const r = this.range, waiting = this.attr.updateRanges.length > 0, a = from * 2, e = this.n * 2, start = waiting ? Math.min(r.start, a) : a, end = waiting ? Math.max(r.start + r.count, e) : e; // no picture since the last call (hidden tab, a map that is kept): three.js has sent nothing yet, so both parts go together
    r.start = start; r.count = end - start; if (!waiting) this.attr.updateRanges.push(r); this.attr.needsUpdate = true;
  }
}

const CELL = 32, MAXLOD = 4, /** Whatever stands closer than this (m) is drawn, at every quality: a manhole may be small, but not appear before one's feet. */ ALWAYS = 26, /** No level is drawn over less than this share of its distance. */ FLOOR = 0.3;
const BUDGET: Record<string, number> = { mini: 17000, low: 28000, medium: 58000, high: 96000, ultra: 170000 };

/** Moving objects are drawn from their own matrix list; the traffic fills it every frame. */
export interface Mover { type: number; slot: number; x: number; y: number; z: number; r: number; /** Its matrix is needed in this picture. */ drawn?: boolean; /** The finest model only up to here (m), whatever the quality: a bus has thirty thousand faces. */ fine?: number }
/** Matrix slots: the traffic counts up from 0, single objects count down from the end. They fill the first rows of the texture with the places. */
export const SLOTS = 1024;
const ROW = 8192, /** Rows of 2048 texels, four of them to a slot. */ TOP = (SLOTS * 16) / ROW;

/** A library model as an ordinary scene object: put it anywhere in the scene and move it; it is drawn by the shared draws of PropField, with their materials and shadows. */
export class PropNode extends THREE.Object3D {
  readonly isPropNode = true; tint: THREE.Color; bits = 0; /** @internal */ slot = -1; /** @internal */ shown = false; /** @internal */ mover: Mover;
  constructor(readonly kind: number, colour: number, bits = 0) { super(); this.tint = new THREE.Color(colour); this.bits = bits; this.mover = { type: kind, slot: 0, x: 0, y: 0, z: 0, r: 1 }; }
}

/** All placed props: picks what is near and in view, chooses levels of detail and feeds a handful of instanced draws. */
export class PropField {
  readonly uniforms: PropUniforms; private lite = false; private dressed: { full: [THREE.Material, THREE.Material, THREE.Material] | null; lite: [THREE.Material, THREE.Material] | null } = { full: null, lite: null }; private fresh = false; readonly group = new THREE.Group(); movers: Mover[] = []; moverCount = 0; /** Triangles in the last main list. */ tris = 0;
  /** 16 floats per mover slot: three matrix rows (world), then colour (linear rgb) and bits. Written every frame for everything in `movers`. */ dyn = new Float32Array(SLOTS * 16); /** What goes to the card: one part for each row, three.js sends no more than a row at once. */ private parts = Array.from({ length: TOP * 2 }, () => ({ start: 0, count: 0 })); private live: PropNode[] = []; private freed: number[] = []; private liveNow = 0; private was = new Float32Array(16); /** The instance texture that the GPU already holds completely. */ private loaded: THREE.Texture | null = null;
  private solid: PieceList; private thin: PieceList; private veh: PieceList; private lists: PieceList[]; private near: [PieceList, PieceList]; private far: PieceList; /** Shadows of what moves. */ private moves: PieceList; /** What stands round the lamp whose picture is taken in this frame, and what moves round some of them. */ private lampStill: PieceList; private lampMoves: { list: PieceList; only: OnlyFor }[]; /** Kinds that carry a lamp. */ private post: Uint8Array; private lists4 = { still: (l: LampShot): void => this.roundLamp(l), moving: (l: LampShot, k: number): void => this.movingRoundLamp(l, k) }; private only: [OnlyFor, OnlyFor] = [new OnlyFor(), new OnlyFor()]; /** Is there a third map, for what is far away? */ private wide = false;
  private n = 0; private px = new Float32Array(0); private py = new Float32Array(0); private pz = new Float32Array(0); private pr = new Float32Array(0); private ph = new Float32Array(0); private pc = new Float32Array(0); private pt = new Uint16Array(0); private off = new Uint8Array(0); /** 1 = on a high deck. */ private top = new Uint8Array(0); /** Place of item i of the last `set` in the sorted lists. */ private where = new Int32Array(0);
  private cells: { x: number; y: number; z: number; r: number; from: number; to: number }[] = []; /** Those from which something may be seen within the next steps. */ private round: PropField['cells'] = []; private roundAt = new THREE.Vector3(1e9, 0, 0);
  private lodStart: Int32Array; private lodCount: Int32Array; private lodDist: Float32Array; private lods: Uint8Array; /** Up to here (m) a level serves whatever the scale says: a car of a few dozen faces belongs in the distance, and nothing vanishes before one's eyes. */ private least: Float32Array; private castNear: Uint8Array; private castFar: Uint8Array; private aloft = false; private radius: Float32Array; private mid: Float32Array; private high: Float32Array;
  private planes = new Float32Array(20); private lastPos = new THREE.Vector3(1e9, 0, 0); private lastDir = new THREE.Vector3(); private lastFov = 0; private nearAt = [new THREE.Vector3(1e9, 0, 0), new THREE.Vector3(1e9, 0, 0)]; private farAt = new THREE.Vector3(1e9, 0, 0); /** Half the width of the two near shadow maps, the light of the first, the direction to the sun and that of the last lists. */ private half = [11, 42]; private light: THREE.DirectionalLight | null = null; private sun = new THREE.Vector3(0, 1, 0); private sunAt = new THREE.Vector3(); private u = new THREE.Vector3(); private v = new THREE.Vector3();
  private port = new THREE.Vector4(); private dir = new THREE.Vector3(); private pos = new THREE.Vector3(); private f = new THREE.Vector3(); private m = new THREE.Matrix4(); private scale = 1; /** Not finer than this from here: one step more, and a row of cars would change to its next model and back again and again. */ private lid = 9; /** The finest scale that fitted into the budget here. */ private good = 0; private lidAt = new THREE.Vector3(1e9, 0, 0); private lidDir = new THREE.Vector3(); private tier = 'medium'; private base = 1; private stat = [0, 0, 0]; /** The levels of detail still change, although nobody moves. */ private unsettled = false; private age = 0; dirty = true; showLod = -1;

  constructor(readonly lib: PropLibrary, private scene: THREE.Scene) {
    this.uniforms = propUniforms(lib); const q = lib.piece, ix = new Uint8Array(q * 6); for (let i = 0; i < q; i++) ix.set([i * 4, i * 4 + 1, i * 4 + 2, i * 4, i * 4 + 2, i * 4 + 3], i * 6);
    const index = new THREE.BufferAttribute(ix, 1), depth = propDepth(lib, this.uniforms), hidden = new THREE.MeshBasicMaterial(); hidden.name = 'props-shadow-only';
    this.solid = new PieceList(index, hidden, 'props'); this.thin = new PieceList(index, hidden, 'props-thin'); this.veh = new PieceList(index, hidden, 'props-vehicles'); // the materials come with the quality
    this.lists = [this.solid, this.thin, this.veh]; for (const l of this.lists) { l.mesh.receiveShadow = true; this.group.add(l.mesh); } this.thin.mesh.renderOrder = 2;
    this.near = [0, 1].map((i) => { const l = new PieceList(index, hidden, `props-shadow-${i}`); l.mesh.castShadow = true; l.mesh.customDepthMaterial = depth; l.mesh.layers = this.only[i]; this.group.add(l.mesh); return l; }) as [PieceList, PieceList];
    this.far = new PieceList(index, hidden, 'props-shadow-far'); this.far.mesh.castShadow = true; this.far.mesh.customDepthMaterial = depth; this.far.mesh.layers.set(LAYER_SHADOW_PROXY); this.group.add(this.far.mesh);
    this.moves = new PieceList(index, hidden, 'props-shadow-moving'); this.moves.mesh.castShadow = this.moves.mesh.userData.moves = true; this.moves.mesh.customDepthMaterial = depth; this.moves.mesh.layers.set(LAYER_SHADOW_MOVING); this.group.add(this.moves.mesh);
    this.lampStill = new PieceList(index, hidden, 'props-lamp-still'); this.lampStill.mesh.castShadow = true; this.lampStill.mesh.customDepthMaterial = depth; this.lampStill.mesh.layers.set(LAYER_SHADOW_LAMP); this.group.add(this.lampStill.mesh); this.post = Uint8Array.from(lib.types, (t) => (/^(lamp|cobra|bollard|fieldlight|tracklight|tennislight)/.test(t.n) ? 1 : 0));
    this.lampMoves = [0, 1, 2, 3].map((i) => { const list = new PieceList(index, hidden, `props-lamp-moving-${i}`), only = new OnlyFor(); list.mesh.castShadow = list.mesh.userData.moves = true; list.mesh.customDepthMaterial = depth; list.mesh.layers = only; this.group.add(list.mesh); return { list, only }; }); LAMP_LISTS.push(this.lists4);
    const T = lib.types, k = T.length; this.lodStart = new Int32Array(k * MAXLOD * 3); this.lodCount = new Int32Array(k * MAXLOD * 3); this.lodDist = new Float32Array(k * MAXLOD); this.lods = new Uint8Array(k); this.least = new Float32Array(k * MAXLOD); this.castNear = new Uint8Array(k); this.castFar = new Uint8Array(k); this.radius = new Float32Array(k); this.mid = new Float32Array(k); this.high = new Float32Array(k);
    T.forEach((t, i) => {
      this.lods[i] = t.lod.length; this.castNear[i] = t.near ?? 0; this.castFar[i] = t.proxy ?? 0; const hx = Math.max(-t.lo[0], t.hi[0]), hz = Math.max(-t.lo[2], t.hi[2]), hy = (t.hi[1] - t.lo[1]) / 2; this.radius[i] = Math.hypot(hx, hz, hy); this.mid[i] = (t.hi[1] + t.lo[1]) / 2; this.high[i] = t.hi[1];
      t.d.forEach((d, j) => { const last = j === t.d.length - 1; this.lodDist[i * MAXLOD + j] = d; this.least[i * MAXLOD + j] = last ? Math.max(ALWAYS, d * FLOOR) : t.car ? [0, 6, 34][j] : /^bike/.test(t.n) ? [0, 3, 0][j] : 0; });
    }); this.levels(); this.dress(false); scene.add(this.group);
    // Here all matrices of this picture stand and no pass has begun: what has moved goes to the graphics card once. In the middle of a pass a telephone would have to put the half-drawn picture aside for it.
    const before = scene.onBeforeRender as (...a: unknown[]) => void; scene.onBeforeRender = ((...a: unknown[]) => { before.apply(scene, a); this.send(a[0] as THREE.WebGLRenderer, a[2] as THREE.Camera); }) as typeof scene.onBeforeRender;
  }
  private dress(lite: boolean): void {
    const d = this.dressed; this.lite = lite; if (lite) { const [a, b] = (d.lite ??= [propMaterial(this.lib, this.uniforms, 'lite'), propMaterial(this.lib, this.uniforms, 'film')]); this.solid.mesh.material = this.veh.mesh.material = a; this.thin.mesh.material = b; }
    else { const [a, b, c] = (d.full ??= [propMaterial(this.lib, this.uniforms, 'solid'), propMaterial(this.lib, this.uniforms, 'thin'), propMaterial(this.lib, this.uniforms, 'vehicle')]); this.solid.mesh.material = a; this.thin.mesh.material = b; this.veh.mesh.material = c; }
  }

  /** Where the pieces of every level are. A level that has not arrived yet is drawn as the next coarser one. */
  private levels(): void {
    const { types, have } = this.lib; types.forEach((t, i) => t.lod.forEach((_, j) => {
      const l = t.lod.find((r, k) => k >= j && [0, 2, 4].every((g) => !r[g + 1] || r[g] + r[g + 1] <= have)); for (let g = 0; g < 3; g++) { const o = (i * MAXLOD + j) * 3 + g; this.lodStart[o] = l ? l[g * 2] : 0; this.lodCount[o] = l ? l[g * 2 + 1] : 0; }
    }));
  }

  set(items: Placed[]): void {
    const key = (p: Placed) => (Math.floor(p.x / CELL) + 512) * 1024 + (Math.floor(p.z / CELL) + 512), cull = (p: Placed) => Math.max(ALWAYS / FLOOR, this.lodDist[p.type * MAXLOD + this.lods[p.type] - 1]) * Math.max(1, p.sy ?? 1);
    const s = items.map((p, i) => ({ p, i, k: key(p), c: cull(p) })).sort((a, b) => a.k - b.k || b.c - a.c), n = (this.n = s.length), rows = TOP + Math.max(1, Math.ceil((n * 2) / 2048)), u = new Uint32Array(2048 * rows * 4), f = new Float32Array(u.buffer); /* the first rows belong to the movers */
    this.px = new Float32Array(n); this.py = new Float32Array(n); this.pz = new Float32Array(n); this.pr = new Float32Array(n); this.ph = new Float32Array(n); this.pc = new Float32Array(n); this.pt = new Uint16Array(n); this.off = new Uint8Array(n); this.top = new Uint8Array(n); this.where = new Int32Array(n); this.cells = []; let cell: PropField['cells'][number] | null = null, last = NaN;
    const sn = (v: number) => Math.round(Math.max(-1, Math.min(1, v)) * 32767) & 65535, half = THREE.DataUtils.toHalfFloat;
    s.forEach(({ p, i: from, k, c }, i) => {
      this.where[from] = i;
      const o = TOP * ROW + i * 8, sx = p.sx ?? 1, sy = p.sy ?? 1, t = p.type, tl = p.tilt ?? [0, 0]; f[o] = p.x; f[o + 1] = p.y; f[o + 2] = p.z; f[o + 3] = (p.heading * Math.PI) / 180; u[o + 4] = sn(tl[0]) | (sn(tl[1]) << 16); u[o + 5] = half(p.round ? -sx : sx) | (half(sy) << 16); // the sign tells the shader which of the two serves for the depth
      const col = p.color ?? 0xffffff; u[o + 6] = ((col >> 16) & 255) | (((col >> 8) & 255) << 8) | ((col & 255) << 16) | ((p.bits ?? 0) << 24); u[o + 7] = (p.a ?? 0) | ((p.b ?? 0) << 8) | ((Math.imul(i + 1, 40503) & 65535) << 16);
      const r = this.radius[t] * Math.max(sx, sy); this.px[i] = p.x; this.py[i] = p.y + this.mid[t] * sy; this.pz[i] = p.z; this.pr[i] = r; this.ph[i] = this.high[t] * sy; this.pc[i] = c; this.pt[i] = t; this.top[i] = p.roof ? 1 : 0;
      if (k !== last || !cell) { cell = { x: (Math.floor(p.x / CELL) + 0.5) * CELL, y: p.y, z: (Math.floor(p.z / CELL) + 0.5) * CELL, r: 0, from: i, to: i }; this.cells.push(cell); last = k; } cell.to = i + 1; cell.r = Math.max(cell.r, Math.hypot(p.x - cell.x, this.py[i] - cell.y, p.z - cell.z) + r);
    });
    this.uniforms.uPropInst.value?.dispose(); const tex = (this.uniforms.uPropInst.value = dataTexture(u, 2048, rows)); tex.onUpdate = () => { this.loaded = tex; }; f.set(this.dyn.subarray(0, SLOTS * 16)); this.dyn = f; this.dirty = this.fresh = true;
  }
  /** Take item i of the last `set` out of the scene or put it back. */
  hide(i: number, away: boolean): void { this.off[this.where[i]] = away ? 1 : 0; this.dirty = true; }
  isHidden(i: number): boolean { return this.off[this.where[i]] > 0; }
  /** Could the visitor notice item i coming or going? Hidden or not. */
  sees(i: number): boolean { const k = this.where[i], d = Math.hypot(this.px[k] - this.pos.x, this.py[k] - this.pos.y, this.pz[k] - this.pos.z); return d < 5 || (d < Math.min(90, this.pc[k] * this.scale) && this.inside(this.px[k], this.py[k], this.pz[k], this.pr[k] + 0.5)); }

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
  /** Copy the matrices of single objects when everybody has moved them, and hand over what is new. */
  private send(r: THREE.WebGLRenderer, cam: THREE.Camera): void {
    if (r.getCurrentViewport(this.port).w > 1) this.uniforms.uPropView.value.x = 2 / (cam.projectionMatrix.elements[5] * this.port.w); // the picture may be drawn smaller than it is shown: spokes, chains and far posts must cover a pixel of that
    if (this.lib.step(r)) { this.uniforms.uPropVert.value = this.lib.vert; this.levels(); this.dirty = true; }
    const D = this.dyn, t = this.uniforms.uPropInst.value; let low = SLOTS, high = 0; for (let i = 0; i < this.moverCount; i++) { const m = this.movers[i]; if (m.drawn && m.slot >= high) high = m.slot + 1; }
    if (this.liveNow) for (const n of this.live) {
      if (!n.shown || !n.mover.drawn) continue; const e = n.matrixWorld.elements, o = n.slot * 16, was = this.was; for (let k = 0; k < 16; k++) was[k] = D[o + k]; // what the card has
      for (let k = 0; k < 3; k++) { D[o + k * 4] = e[k]; D[o + k * 4 + 1] = e[4 + k]; D[o + k * 4 + 2] = e[8 + k]; D[o + k * 4 + 3] = e[12 + k]; } D[o + 12] = n.tint.r; D[o + 13] = n.tint.g; D[o + 14] = n.tint.b; D[o + 15] = n.bits;
      for (let k = 0; k < 16; k++) if (was[k] !== D[o + k]) { low = Math.min(low, n.slot); break; }
    }
    if (!t || (!this.fresh && !high && low === SLOTS)) return;
    if (t === this.loaded) for (let i = 0; i < TOP * 2; i++) { const p = this.parts[i], row = i >> 1, a = Math.max(row * ROW, i & 1 ? low * 16 : 0), e = Math.min((row + 1) * ROW, i & 1 ? SLOTS * 16 : Math.min(low, high) * 16); if (e > a) { p.start = a; p.count = e - a; t.updateRanges.push(p); } }
    this.fresh = false; t.needsUpdate = true; r.initTexture(t);
  }

  /** The small tiers draw everything solid with one material and one call, without relief and clear coat, and cast the shadows of coarser models. */
  setQuality(q: QualitySettings): void { this.tier = q.tier; this.dress(q.tier === 'mini' || q.tier === 'low'); this.base = { mini: 0.4, low: 0.65, medium: 1, high: 1.45, ultra: 2 }[q.tier]; this.scale = this.base; this.only[0].target = this.only[1].target = null; this.dirty = true; }

  private frustum(cam: THREE.PerspectiveCamera): void {
    const e = this.m.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse).elements, p = this.planes;
    for (let i = 0; i < 5; i++) { const s = i & 1 ? -1 : 1, r = i >> 1, a = e[3] + s * e[r], b = e[7] + s * e[4 + r], c = e[11] + s * e[8 + r], d = e[15] + s * e[12 + r], l = 1 / Math.sqrt(a * a + b * b + c * c); p[i * 4] = a * l; p[i * 4 + 1] = b * l; p[i * 4 + 2] = c * l; p[i * 4 + 3] = d * l; } // left, right, bottom, top, near
  }
  private inside(x: number, y: number, z: number, r: number): boolean { const p = this.planes; for (let i = 0; i < 20; i += 4) if (p[i] * x + p[i + 1] * y + p[i + 2] * z + p[i + 3] < -r) return false; return true; }
  private add(t: number, l: number, inst: number): number {
    const k = (t * MAXLOD + l) * 3, c = this.lodCount, s = this.lodStart; if (c[k]) this.solid.push(s[k], c[k], inst); if (c[k + 1]) this.thin.push(s[k + 1], c[k + 1], inst); if (c[k + 2]) (this.lite ? this.solid : this.veh).push(s[k + 2], c[k + 2], inst); return (c[k] + c[k + 1] + c[k + 2]) * 32;
  }
  private level(t: number, d: number, k = this.scale): number { const o = t * MAXLOD, n = this.lods[t]; for (let l = 0; l < n; l++) if (d < Math.max(this.lodDist[o + l] * k, this.least[o + l])) return l; return -1; }

  /** `focus`: where the fine shadows are; `aloft`: somebody looks down from the air, and cars and masts have shadows far away too. */
  update(cam: THREE.PerspectiveCamera, focus: THREE.Vector3, height: number, aloft = false): void {
    cam.updateMatrixWorld(); cam.getWorldPosition(this.pos); cam.getWorldDirection(this.dir); this.uniforms.uPropView.value.x = (2 * Math.tan((cam.fov * Math.PI) / 360)) / Math.max(1, height); this.uniforms.uPropView.value.y = this.uniforms.uEmTime?.value ?? 0; this.uniforms.uPropView.value.z = (0.13 - 0.05 * daylight.night) / (daylight.exposure || 0.6);
    const moved = this.pos.distanceToSquared(this.lastPos) > 0.06 || this.dir.dot(this.lastDir) < 0.99995 || cam.fov !== this.lastFov || this.dirty || this.unsettled;
    if (moved) { this.lastPos.copy(this.pos); this.lastDir.copy(this.dir); this.lastFov = cam.fov; this.frustum(cam); this.build(); }
    this.showing(); this.moving(moved); if (aloft !== this.aloft) { this.aloft = aloft; this.farAt.setX(1e9); } this.shadows(focus); this.dirty = false;
  }
  private build(): void {
    for (const l of this.lists) l.n = 0; let tris = 0; const { x, y, z } = this.pos, S = Math.max(FLOOR, this.scale);
    if (this.dirty || this.roundAt.distanceToSquared(this.pos) > 144) { this.roundAt.copy(this.pos); const far = Math.max(FLOOR, this.base); this.round = this.cells.filter((c) => Math.hypot(c.x - x, c.y - y, c.z - z) - c.r - 12 < this.pc[c.from] * far); }
    for (const c of this.round) {
      const d = Math.sqrt((c.x - x) ** 2 + (c.y - y) ** 2 + (c.z - z) ** 2) - c.r; if (this.pc[c.from] * S < d || !this.inside(c.x, c.y, c.z, c.r + 0.5)) continue;
      for (let i = c.from; i < c.to; i++) {
        if (this.pc[i] * S < d) break; if (this.off[i] || (this.top[i] && y < this.py[i] - 2)) continue; const dx = this.px[i] - x, dy = this.py[i] - y, dz = this.pz[i] - z, e = Math.sqrt(dx * dx + dy * dy + dz * dz), l = this.showLod >= 0 ? Math.min(this.showLod, this.lods[this.pt[i]] - 1) : this.level(this.pt[i], e); if (l < 0) continue;
        if (e > 6 && !this.inside(this.px[i], this.py[i], this.pz[i], this.pr[i] + 0.4)) continue; tris += this.add(this.pt[i], l, i);
      }
    }
    this.tris = tris; const b = BUDGET[this.tier] ?? 52000, was = this.scale; if (this.showLod < 0) {
      if (this.dirty || this.lidAt.distanceToSquared(this.pos) > 9 || this.lidDir.dot(this.dir) < 0.97) { this.lid = 9; this.good = 0; }
      if (tris > b) { // back to what fitted, else a step down; the next try goes half way at most
        const g = (this.good = this.good < was ? this.good : 0); this.lid = g ? (was - g < 0.02 * was ? g : (was + g) / 2) : was * 0.985; this.lidAt.copy(this.pos); this.lidDir.copy(this.dir); this.scale = g || Math.max(0.35 * this.base, was * Math.min(0.99, Math.max(0.8, Math.sqrt(b / tris))));
      } else { this.good = Math.max(this.good, was); if (tris < b * 0.7) this.scale = Math.max(was, Math.min(this.base, this.lid, was * 1.02)); }
    }
    this.unsettled = this.scale !== was; // finer again too, after a full car park has gone out of sight and nobody moves
    this.stat[0] = this.solid.n; this.stat[1] = this.thin.n; this.stat[2] = this.veh.n;
  }
  private moving(all: boolean): void {
    const L = this.lists; for (let i = 0; i < 3; i++) L[i].n = this.stat[i];
    for (let i = 0; i < this.moverCount; i++) this.moverIn(this.movers[i]); for (const n of this.live) if (n.shown) this.moverIn(n.mover, Math.max(1, this.scale));
    for (let i = 0; i < 3; i++) L[i].commit(all ? 0 : this.stat[i]);
  }
  private moverIn(m: Mover, k = this.scale): void { const d = Math.hypot(m.x - this.pos.x, m.y - this.pos.y, m.z - this.pos.z); let l = this.level(m.type, d, k); if (!l && m.fine && d > m.fine) l = 1; m.drawn = l >= 0 && this.inside(m.x, m.y, m.z, m.r); if (m.drawn) this.add(m.type, l, (0x80000000 | m.slot) >>> 0); }
  private castOne(list: PieceList, t: number, lod: number, inst: number): void { const k = (t * MAXLOD + Math.min(lod, this.lods[t] - 1)) * 3; if (this.lodCount[k]) list.push(this.lodStart[k], this.lodCount[k], inst); if (this.lodCount[k + 2]) list.push(this.lodStart[k + 2], this.lodCount[k + 2], inst); }
  private castMover(m: Mover, at: THREE.Vector3, lod: number): void { const d = Math.hypot(m.x - at.x, m.z - at.z) - m.r, close = d < 14 ? 1 : 2; if (d < (this.lite ? 36 : 60) && this.castNear[m.type] >= close) { m.drawn = true; this.castOne(this.moves, m.type, lod + close, (0x80000000 | m.slot) >>> 0); } }
  /** Standing things whose outline, seen from the sun, falls into a square of this half width round x, y, z, and whose shadow reaches that far. The square is a little too large, so that the list serves while the visitor takes some steps; small devices also keep the map itself for a while. */
  private cast(list: PieceList, x: number, y: number, z: number, half: number, lod: number, need: number): void {
    const { u, v, sun } = this, H = half * (this.lite ? 1.3 : 1.12), reach = H * 1.42, long = Math.min(8, Math.hypot(sun.x, sun.z) / Math.max(0.05, sun.y));
    for (const c of this.cells) {
      const a = c.x - x, b = c.y - y, d = c.z - z; if (Math.abs(a * u.x + d * u.z) > H + c.r || Math.abs(a * v.x + b * v.y + d * v.z) > H + c.r || Math.hypot(a, d) > reach + c.r + 70) continue;
      for (let i = c.from; i < c.to; i++) {
        const t = this.pt[i]; if (this.castNear[t] < need || this.off[i] || (this.top[i] && !this.aloft && Math.abs(this.py[i] - y) > 9)) continue; const e = this.px[i] - x, f = this.py[i] - y, g = this.pz[i] - z, r = this.pr[i];
        if (Math.abs(e * u.x + g * u.z) < H + r && Math.abs(e * v.x + f * v.y + g * v.z) < H + r && Math.hypot(e, g) < reach + Math.min(70, this.ph[i] * long)) this.castOne(list, t, lod, i);
      }
    }
  }
  /** Shadow casters. Standing things have a list for each of the two near maps, made anew after some steps; what moves has one of its own, so that a small device can keep the maps of the standing things. */
  private shadows(focus: THREE.Vector3): void {
    if (!this.only[0].target || this.age++ % 240 === 0) { const w = !!this.scene.getObjectByName('sun-cascade-2'); if (w !== this.wide) { this.wide = w; this.farAt.setX(1e9); } for (let i = 0; i < 2; i++) { const l = this.scene.getObjectByName(`sun-cascade-${i}`) as THREE.DirectionalLight | undefined, c = l?.shadow.camera; this.only[i].target = c?.layers ?? null; if (c) this.half[i] = c.right; if (!i) this.light = l ?? null; } }
    const { sun, u, v, light } = this; if (light) sun.subVectors(light.position, light.target.position).normalize(); const flat = Math.hypot(sun.x, sun.z), turned = sun.dot(this.sunAt) < 0.9998, news = this.dirty || turned, y = focus.y, coarse = this.tier === 'mini' ? 2 : this.lite ? 1 : 0;
    if (turned) { this.sunAt.copy(sun); if (flat > 1e-3) u.set(sun.z / flat, 0, -sun.x / flat); else u.set(1, 0, 0); v.crossVectors(sun, u); } // the axes of the shadow maps
    this.f.copy(this.dir).setY(0).normalize();
    for (let i = 0; i < 2; i++) {
      const l = this.near[i], at = this.nearAt[i]; if (!this.only[i].target) { if (l.n) { l.n = 0; l.commit(); at.setX(1e9); } continue; }
      const half = this.half[i], ahead = this.lite ? 0 : half * 0.55, x = focus.x + this.f.x * ahead, z = focus.z + this.f.z * ahead; if (!news && Math.hypot(at.x - x, at.y - y, at.z - z) < half * 0.1) continue;
      at.set(x, y, z); l.n = 0; this.cast(l, x, y, z, half, i + 1 + coarse, i + 1); l.commit();
    }
    const w = this.moves; w.n = 0; for (let j = 0; j < this.moverCount; j++) this.castMover(this.movers[j], focus, coarse); for (const n of this.live) if (n.shown) this.castMover(n.mover, focus, Math.min(1, coarse)); if (w.n || w.mesh.visible) w.commit();
    const a = this.farAt; if (this.dirty || Math.hypot(a.x - focus.x, a.z - focus.z) > 14 || Math.abs(a.y - y) > 3) {
      a.copy(focus); const l = this.far; l.n = 0; if (this.wide) for (const c of this.cells) if (Math.abs(c.x - a.x) < 207 && Math.abs(c.z - a.z) < 207) for (let i = c.from; i < c.to; i++) if ((this.castFar[this.pt[i]] || (this.aloft && this.castNear[this.pt[i]] > 1)) && !this.off[i] && !(this.top[i] && !this.aloft && Math.abs(this.py[i] - y) > 9) && Math.hypot(this.px[i] - a.x, this.pz[i] - a.z) < 175 + Math.min(24, this.ph[i] * 1.6)) this.castOne(l, this.pt[i], 3, i); l.commit();
    }
    if (this.dirty) CAST.still++; // a finer model or a hidden thing, not a walk: kept shadow maps are drawn again
  }
  /** What stands round a lamp, for its picture straight down (src/render/lamps.ts). Its own post is not in its way. */
  private roundLamp({ at: { x, y, z }, reach, tan }: LampShot): void {
    const s = this.lampStill; s.n = 0;
    for (const c of this.cells) {
      if (Math.hypot(c.x - x, c.z - z) > reach + c.r) continue;
      for (let i = c.from; i < c.to; i++) { const t = this.pt[i]; if (!this.castNear[t] || this.off[i]) continue; const r = this.pr[i], d = Math.hypot(this.px[i] - x, this.pz[i] - z), f = this.py[i] - y - r; if (d - r > reach || f > -0.35 || d - r > -f * tan * 1.42 || (this.post[t] && d < 3.4)) continue; this.castOne(s, t, 1, i); }
    } if (s.n || s.mesh.visible) s.commit();
  }
  private movingRoundLamp({ at: { x, z }, reach, layers }: LampShot, k: number): void {
    const { list: s, only } = this.lampMoves[k], one = (m: Mover, lod: number): void => { if (!this.castNear[m.type] || Math.hypot(m.x - x, m.z - z) - m.r > reach) return; m.drawn = true; this.castOne(s, m.type, lod, (0x80000000 | m.slot) >>> 0); }; only.target = layers; s.n = 0; const lod = this.lite ? 2 : 1;
    for (let j = 0; j < this.moverCount; j++) one(this.movers[j], lod); for (const n of this.live) if (n.shown) one(n.mover, 1); if (s.n || s.mesh.visible) s.commit();
  }
  dispose(): void { LAMP_LISTS.splice(LAMP_LISTS.indexOf(this.lists4), 1); this.group.removeFromParent(); }
}
