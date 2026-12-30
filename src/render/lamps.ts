import * as THREE from 'three';
import type { QualitySettings, QualityTier } from '../core/types.ts';
import { CAST, G, goes, LAMP, LAMP_LISTS, LAMPS, LAYER_SHADOW_LAMP, type LampShot } from './globals.ts';
import { flushShared } from './share.ts';

/**
 * The lamps round the visitor. The light of all lamps of the campus lies in a map (bakedLight.ts, `emLampMap` in globals.ts), which knows how much arrives at a place and from where, but nothing of people, trees and benches.
 * So the nearest lamps shine by themselves, their share is taken out of the map again (`emLamps`), and each has a picture of what stands below it, taken from the lamp straight down.
 *
 * All these pictures lie in one texture of 4 x 4 cells: in the first eight what stands still, drawn when a lamp is chosen and when something has changed, in the other eight what moves. No program has room for one more
 * texture, so by night this one takes the place of the last shadow map of the sun (sunShadows.ts): the moon throws its far shadows by the map of the campus alone.
 */

/** Power, reach (m) and share of the light that goes upwards, as in tools/geo/bake_lamps.py: otherwise a lamp near by would not take out of the map what is its own. Then the width of its picture, as tangent of half the angle. */
const KINDS: Record<string, [power: number, reach: number, up: number, tan: number]> = { walk: [15, 22, 0.45, 4.5], road: [60, 40, 0.06, 3], sconce: [6, 13, 0.7, 4], deck: [34, 36, 0.04, 3.5] };
/** Nearest and farthest that a lamp sees (m); the numbers in `emLampShade` follow from them. What is nearer is the lamp itself. */
const NEAR = 0.35, FAR = 45;
/** Edge of the texture, lamps, and pictures of moving things in one frame. A light make of `high` or `ultra` has the second line. */
const PLAN: Record<QualityTier, [size: number, lamps: number, pace: number][]> = { mini: [[0, 0, 0]], low: [[0, 0, 0]], medium: [[1536, 4, 2]], high: [[2048, 8, 3], [1536, 4, 2]], ultra: [[4096, 8, 4], [2048, 4, 2]] };
/** Numbers of a lamp in the table: x, y, z, power, reach, share upwards, tangent, 1 for white light. */
const W = 8;

/** One lamp that shines by itself. */
class Cell {
  readonly camera = new THREE.PerspectiveCamera(90, 1, NEAR, FAR); readonly frustum = new THREE.Frustum(); lamp = -1; reach = 0; tan = 1; /** 0 … 1 */ lit = 0; leaving = false; /** Its shadows are there. */ ready = false; /** State of the standing things when it was drawn, and for how many frames. */ still = -1; age = 0; /** Something moves round it. */ busy = false; seen = false;
  constructor(readonly index: number) { this.camera.up.set(0, 0, -1); this.camera.matrixAutoUpdate = false; }
  free(): void { this.lamp = -1; this.lit = 0; this.leaving = this.ready = this.busy = false; }
}
/** For three.js an ordinary shadow whose picture fills only a corner of the texture. */
class CellShadow extends THREE.LightShadow<THREE.PerspectiveCamera> {
  readonly view = new THREE.Vector4(); sees!: THREE.Frustum;
  override updateMatrices(): void { /* the lens stands already */ }
  override getViewport(): THREE.Vector4 { return this.view; }
  override getFrustum(): THREE.Frustum { return this.sees; }
}
type Draw = (lights: THREE.Light[], root: THREE.Scene, camera: THREE.Camera) => void;

let table = new Float32Array(0);
/** Where the lamps of the campus hang (public/assets/props/lamps.json): x, y, z, kind. */
export function setLamps(list: [number, number, number, string][]): void {
  const l = list.filter((p) => KINDS[p[3]]); table = new Float32Array(l.length * W); l.forEach(([x, y, z, kind], i) => { const [p, r, up, tan] = KINDS[kind]; table.set([x, y, z, p, r, up, tan, kind === 'road' || kind === 'deck' ? 1 : 0], i * W); });
}

/** How many lamps shine through the air before the eyes. */
export const AIR = 16;
/**
 * Lamps light the fog, the rain and the haze round them. post.ts adds up, along the way of every look, what of their light the air throws towards the eyes; here the lamps are chosen that count most in this view.
 */
export class LampAir {
  /** Place as the lens sees it, power (below zero: white light). */ readonly at = new Float32Array(AIR * 4); count = 0; private best = new Int32Array(AIR).fill(-1); private worth = new Float64Array(AIR); private own: { i: number; lit: number }[] = []; private turn = 0; private last = 0;
  /** `thick`: how much of the light gets lost in one metre of the air. False: there is nothing to see. */
  update(camera: THREE.PerspectiveCamera, thick: number, cut: boolean): boolean {
    const night = G.uEmNight.value; if (!table.length || night < 0.02 || thick < 8e-4) { this.count = this.own.length = this.turn = 0; return false; }
    const e = camera.matrixWorld.elements, v = camera.matrixWorldInverse.elements, T = table, { best, worth, own, at } = this, now = performance.now(), dt = Math.min(0.1, (now - this.last) / 1000); this.last = now; if (cut) this.turn = 0;
    if (this.turn++ % 8 === 0) {
      best.fill(-1); worth.fill(0); const x = e[12], y = e[13], z = e[14], fx = -e[8], fy = -e[9], fz = -e[10];
      for (let i = 0, o = 0; o < T.length; i++, o += W) {
        const dx = T[o] - x, dz = T[o + 2] - z, q = dx * dx + dz * dz; if (q > 14400) continue; const dy = T[o + 1] - y, ahead = dx * fx + dy * fy + dz * fz, d = Math.sqrt(q + dy * dy); if (ahead < 0.45 * d - 5) continue; const s = (T[o + 3] * Math.exp(-thick * d)) / (d + 6);
        if (s <= worth[AIR - 1]) continue; let k = AIR - 1; for (; k > 0 && s > worth[k - 1]; k--) { worth[k] = worth[k - 1]; best[k] = best[k - 1]; } worth[k] = s; best[k] = i;
      }
      if (cut) { own.length = 0; for (const i of best) if (i >= 0) own.push({ i, lit: 1 }); } else for (const i of best) if (i >= 0 && own.length < AIR && !own.some((l) => l.i === i)) own.push({ i, lit: 0 });
    }
    for (let k = own.length - 1; k >= 0; k--) { const l = own[k]; l.lit = best.includes(l.i) ? Math.min(1, l.lit + dt / 0.6) : l.lit - dt / 0.4; if (l.lit <= 0 && !best.includes(l.i)) own.splice(k, 1); }
    own.forEach((l, k) => { const o = l.i * W, x = T[o], y = T[o + 1], z = T[o + 2], j = k * 4, X = v[0] * x + v[4] * y + v[8] * z + v[12], Y = v[1] * x + v[5] * y + v[9] * z + v[13], Z = v[2] * x + v[6] * y + v[10] * z + v[14]; at[j] = X; at[j + 1] = Y; at[j + 2] = Z; at[j + 3] = T[o + 3] * l.lit * Math.exp(-thick * Math.hypot(X, Y, Z)) * (T[o + 7] ? -1 : 1); }); this.count = own.length; return this.count > 0;
  }
}

export class LampShadows {
  map: THREE.WebGLRenderTarget | null = null; /** The lamps have the texture now. */ on = false; /** Turned off by hand, for comparing. */ idle = false;
  private cells: Cell[] = []; private size = 0; private pace = 0; private best: Int32Array = new Int32Array(0); private worth = new Float64Array(LAMPS); private turn = 0; private count = 0; private last = 0; private at = new THREE.Vector3(1e9, 0, 0); private quick = false; private age = 1e9; private comers = 0;
  /** What is drawn in this frame: one lamp with what stands, some with what moves. */ private due: Cell | null = null; private turns: Cell[] = [];
  private light = new THREE.DirectionalLight(); private shadow = new CellShadow(new THREE.PerspectiveCamera()); private root = new THREE.Object3D() as unknown as { children: THREE.Object3D[] }; private standing: THREE.Object3D[] = []; private movers: THREE.Object3D[] = [];
  /** Which things belong into which picture: lists that serve one lamp only know it by its layers. */ private layers = Array.from({ length: 5 }, (_, i) => { const l = new THREE.Layers(); l.enable(1); if (!i) l.enable(LAYER_SHADOW_LAMP); return l; });

  constructor(private renderer: THREE.WebGLRenderer, private scene: THREE.Scene, private make: (size: number) => THREE.WebGLRenderTarget) { const l = this.light, s = this.shadow; l.name = 'lamp'; l.castShadow = true; s.autoUpdate = false; Object.defineProperty(l, 'shadow', { value: s }); }
  setQuality(q: QualitySettings): void {
    const p = PLAN[q.tier], [size, lamps, pace] = q.light && p[1] ? p[1] : p[0]; this.off(); if (size !== this.size) { this.map?.depthTexture?.dispose(); this.map?.dispose(); this.map = null; this.size = size; } this.pace = pace; this.best = new Int32Array(lamps); this.cells = Array.from({ length: lamps }, (_, i) => new Cell(i));
  }
  /** So many metres below the point of interest a lamp may hang: from high above one sees those in the street. */ under = 2;
  /** Everything anew, after a jump. */
  forget(): void { this.at.set(1e9, 0, 0); }
  private off(): void { this.on = false; this.due = null; this.turns.length = 0; for (const c of this.cells) c.free(); G.uEmLampSet.value.set(0, 1, 1, 0); this.forget(); }

  /** Once a frame, before the picture: which lamps shine by themselves, and what has to be drawn for them. Returns whether they need the texture. */
  update(focus: THREE.Vector3, ahead: THREE.Vector3): boolean {
    const now = performance.now(), dt = Math.min(0.1, (now - this.last) / 1000), { cells } = this; this.last = now; if (!cells.length || !table.length || this.idle || G.uEmNight.value <= 0) { if (this.on) this.off(); return false; }
    if (!this.map) { const r = this.renderer, was = r.getRenderTarget(); this.map = this.make(this.size); this.shadow.map = this.map; this.shadow.mapSize.set(this.size, this.size); r.setRenderTarget(this.map); r.clear(false, true, false); r.setRenderTarget(was); this.map.scissorTest = true; }
    const jump = Math.hypot(focus.x - this.at.x, focus.z - this.at.z) > 12; if (jump) { this.quick = true; for (const c of cells) c.free(); } if (jump || ++this.turn % 6 === 0) { this.at.copy(focus); this.choose(focus.x + ahead.x * 6, focus.y, focus.z + ahead.z * 6); } this.on = true;
    for (const c of cells) if (c.lamp >= 0) { c.age++; if (c.leaving) { c.lit -= dt / 0.4; if (c.lit <= 0) c.free(); } else if (c.ready) c.lit = this.quick ? 1 : Math.min(1, c.lit + dt / 0.5); } if (this.quick && cells.every((c) => c.lamp < 0 || c.ready)) this.quick = false;
    if (this.age++ > 45 || this.comers !== CAST.comers) { this.age = 0; this.comers = CAST.comers; this.collect(); }
    // the lists of the props and plants serve one lamp in a frame, so one lamp is drawn anew at a time
    const list = cells.filter((c) => c.lamp >= 0 && !c.leaving).sort((a, b) => this.rank(a) - this.rank(b)); this.due = list.find((c) => !c.ready) ?? list.reduce<Cell | null>((a, c) => (c.still !== CAST.still && c.age > 24 && c.age > (a?.age ?? 0) ? c : a), null); if (this.due) for (const l of LAMP_LISTS) l.still(this.shot(this.due, 0));
    const t = this.turns; t.length = 0; if (this.due && !this.due.ready) t.push(this.due); for (const c of list) if (t.length < 2 && c.ready) t.push(c); for (let i = 0; i < list.length && t.length < this.pace; i++) { const c = list[(this.count + i) % list.length]; if (c.ready && !t.includes(c)) { t.push(c); this.count = (this.count + i + 1) % list.length; } }
    t.forEach((c, i) => { for (const l of LAMP_LISTS) l.moving(this.shot(c, i + 1), i); }); this.tell(); return true;
  }
  private rank(c: Cell): number { return this.best.indexOf(c.lamp); }
  /** The lamps that give most light round a place. One that shines already stays until another is clearly better. */
  private choose(x: number, y: number, z: number): void {
    const { best, worth, cells } = this, T = table, n = best.length; best.fill(-1); worth.fill(0);
    for (let i = 0, o = 0; o < T.length; i++, o += W) {
      const dx = T[o] - x, dz = T[o + 2] - z, d = dx * dx + dz * dz, h = T[o + 1] - y; if (d > 4000 || h < -this.under || h > 16) continue; let s = T[o + 3] / (h * h + 0.6 * d + 4); if (s < 0.012) continue; for (const c of cells) if (c.lamp === i && !c.leaving) s *= 1.25;
      if (s <= worth[n - 1]) continue; let k = n - 1; for (; k > 0 && s > worth[k - 1]; k--) { worth[k] = worth[k - 1]; best[k] = best[k - 1]; } worth[k] = s; best[k] = i;
    }
    for (const c of cells) if (c.lamp >= 0) c.leaving = !best.includes(c.lamp);
    for (const i of best) if (i >= 0 && !cells.some((c) => c.lamp === i)) { const c = cells.find((k) => k.lamp < 0); if (!c) break; this.place(c, i); }
  }
  private place(c: Cell, i: number): void {
    const o = i * W, T = table, cam = c.camera, r = T[o + 4]; c.free(); c.lamp = i; c.still = -1; c.age = 0; c.tan = T[o + 6]; c.reach = Math.min(r, 34); cam.position.set(T[o], T[o + 1], T[o + 2]); cam.updateMatrix(); /* lookAt() asks the matrix where the lens hangs: with that of the lamp before, it would look across from there and see walls instead of the ground */ cam.fov = (2 * Math.atan(c.tan) * 180) / Math.PI; cam.lookAt(T[o], T[o + 1] - 1, T[o + 2]); cam.updateMatrix(); cam.updateMatrixWorld(true); cam.updateProjectionMatrix();
    c.frustum.setFromProjectionMatrix(new THREE.Matrix4().multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse));
  }
  private shot(c: Cell, layer: number): LampShot { return { at: c.camera.position, reach: c.reach, tan: c.tan, layers: this.layers[layer] }; }
  /** For the shaders. */
  private tell(): void {
    const A = G.uEmLampAt.value, L = G.uEmLampLit.value, T = table; let n = 0;
    for (const c of this.cells) { if (c.lamp < 0 || c.lit <= 0) continue; const o = c.lamp * W, k = c.lit * c.lit * (3 - 2 * c.lit); A[n].set(T[o], T[o + 1], T[o + 2], 1 / (T[o + 4] * T[o + 4])); L[n++].set(T[o + 3] * k, T[o + 5] + T[o + 7], c.index + (c.busy ? 0 : 0.5), 0.5 / c.tan); }
    G.uEmLampSet.value.set(n, 4 / this.size, this.size, 1);
  }
  /** Who casts shadows, sorted into what stands and what moves. */
  private collect(): void {
    const { standing: S, movers: M } = this; S.length = M.length = 0; this.scene.traverse((o) => { if (!o.castShadow || !(o as THREE.Mesh).isMesh) return; if (LampShadows.moving.test(o.name) || goes(o)) M.push(o); else if (o.layers.test(this.layers[0])) S.push(o); });
  }
  static moving = /^(crowd|crowd-hair|body|life-shadow|props-lamp-moving.*)$/;
  /** What moves as a thing of its own, like a flag, is drawn for the lamps next to it only: a lamp with nothing moving round it is read once instead of twice. The lists of many people or cars stand at the origin and hold only what is near. */
  private static near(o: THREE.Object3D): boolean { const e = o.matrixWorld.elements; return !(e[12] || e[14]) || Math.hypot(e[12] - LAMP.at.x, e[14] - LAMP.at.z) < LAMP.reach + 4; }
  /** Seen, and still a part of the scene: what was taken away since the last look round has no numbers any more on the card. */
  private shown(o: THREE.Object3D | null): boolean { for (; o; o = o.parent) { if (!o.visible) return false; if (o === this.scene) return true; } return false; }

  /** Just before the shadow maps of the sun. `draw`: the shadow renderer of three.js, so that the casters of every module work as they are. */
  draw(draw: Draw, camera: THREE.Camera): void {
    const c = this.due, t = this.turns; if (!this.on || (!c && !t.length)) return; this.due = null; const { info } = this.renderer;
    if (c) { const w = G.uEmWind.value, z = w.z; w.z = 0; flushShared(); try { this.shoot(draw, c, 0, this.standing, camera); } finally { w.z = z; flushShared(); } c.still = CAST.still; c.age = 0; } // in still air, like the kept maps of the sun: a leaf that was caught in a gust would stay there
    t.forEach((m, i) => { const n = info.render.calls; this.shoot(draw, m, i + 1, this.movers, camera); m.busy = info.render.calls > n; m.ready = true; }); t.length = 0; this.tell();
  }
  private shoot(draw: Draw, c: Cell, layer: number, things: THREE.Object3D[], camera: THREE.Camera): void {
    const s = this.shadow, e = this.size / 4, x = c.index & 3, y = (c.index >> 2) + (layer ? 2 : 0); s.camera = c.camera; c.camera.layers = this.layers[layer]; s.sees = c.frustum; s.view.set(x / 4, y / 4, 0.25, 0.25); this.map!.scissor.set(x * e, y * e, e, e); s.needsUpdate = true;
    LAMP.id = ++LAMP.last; LAMP.at.copy(c.camera.position); LAMP.reach = c.reach; this.root.children = things.filter((o) => this.shown(o) && (!layer || LampShadows.near(o))); try { draw([this.light], this.root as unknown as THREE.Scene, camera); } finally { this.root.children = []; LAMP.id = 0; }
  }
}
