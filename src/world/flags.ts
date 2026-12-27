import * as THREE from 'three';
import type { GameContext, QualitySettings } from '../core/types.ts';
import { G } from '../render/globals.ts';
import type { Cloth } from './flags/cloth.ts';
import { flagDepth, flagMaterial, makeFlags, type FlagUniforms } from './flags/look.ts';
import { EVERY, NETS, sheets, type Air, type Answer, type Ask, type NetSize } from './flags/rig.ts';

/** The wind at the top of a pole, times that among the trees. */
const HIGH = 1.2;
/** Snapshots kept ready: the curve needs four, the rest bridges a moment in which the worker is late. */
const NEED = 4, SPARE = 3;
/** Faces of a flag along the fly and up the hoist, close by and from afar. */
const FACES = { fine: [[80, 48], [64, 40]], fair: [[60, 36], [48, 30]], plain: [[40, 24], [32, 20]] } as const;

/**
 * The flags on their poles, moved by the wind of the weather. A worker computes the cloth (flags/cloth.ts), thirty snapshots a second and always a little ahead; the page draws a smooth curve in time through the last four of them and sends one small
 * picture with the place of every knot to the graphics card, which makes the cloth out of it (flags/look.ts). Both poles show the same cloth: they stand seven hundred metres apart.
 */
export class Flags {
  readonly group = new THREE.Group(); private u: FlagUniforms; private poles: THREE.Mesh[] = []; private near!: THREE.BufferGeometry; private far = makeFlags(FACES.plain); private map: THREE.DataTexture | null = null; private size: NetSize = 'full'; private tier = '';
  /** Snapshots in their order, and those that may be written anew. */ private shots: Float32Array[] = []; private free: Float32Array[] = []; private asked = 0; private run = 0; /** Which part of the way from the second to the third of them has passed. */ private at = 0; private fresh = false;
  private worker: Worker | null = null; private local: Cloth | null = null; private anew = false; private air: Air = { x: 0, z: 0, gust: 0, wet: 0 }; private v = new THREE.Vector3(); private f = new THREE.Vector3();

  /** `poles`: the foot of each. `pixel`: its x is the size of a pixel at one metre. `without`: called when there will be no flags from here. */
  constructor(private ctx: GameContext, poles: readonly { x: number; y: number; z: number }[], pixel: THREE.IUniform<THREE.Vector4>, private without: () => void) {
    this.u = { uFlagAt: { value: null }, uFlagNet: { value: [new THREE.Vector4(), new THREE.Vector4()] }, uFlagPixel: pixel, uFlagShift: { value: new THREE.Vector3() } }; const look = flagMaterial(this.u), depth = flagDepth(this.u);
    for (const p of poles) { const m = new THREE.Mesh(this.far, look); m.name = 'flags'; m.customDepthMaterial = depth; m.castShadow = m.receiveShadow = m.userData.moves = true; m.position.set(p.x, p.y, p.z); m.updateMatrix(); m.matrixAutoUpdate = false; m.visible = false; m.raycast = () => {}; m.onBeforeRender = (r, _s, cam) => this.shift(r, cam); this.poles.push(m); this.group.add(m); }
    this.group.name = 'flags'; this.setQuality(ctx.quality); this.open();
  }

  private port = new THREE.Vector4(); private full = new THREE.Vector2();
  private shift(r: THREE.WebGLRenderer, cam: THREE.Camera): void { const p = r.getCurrentViewport(this.port), e = cam.projectionMatrix.elements, x = (e[8] * p.z) / 2, y = (e[9] * p.w) / 2, s = this.u.uFlagShift.value; if (p.w === r.getDrawingBufferSize(this.full).y && Math.max(Math.abs(x), Math.abs(y)) < 0.6) s.set(x, y, 1); else s.setScalar(0); }

  setQuality(q: QualitySettings): void {
    if (q.tier === this.tier) return; this.tier = q.tier; const small = q.tier === 'mini' || q.tier === 'low', near = small ? this.far : makeFlags(q.tier === 'medium' ? FACES.fair : FACES.fine); for (const m of this.poles) if (m.geometry === this.near) m.geometry = near; if (this.near !== this.far) this.near?.dispose(); this.near = near;
    const size: NetSize = small || this.local ? 'small' : 'full'; if (this.map && size === this.size) return; this.size = size; this.restart();
  }
  /** Another net, or the first one. The old flags fly on until the new ones do. */
  private restart(): void { this.run++; this.asked = 0; this.anew = true; this.free.length = 0; if (!this.map) this.dress(); }
  private dress(): void {
    const { net } = NETS[this.size], w = Math.max(net[0][0], net[1][0]) + 3, h = net[0][1] + net[1][1] + 6; this.map?.dispose(); this.map = new THREE.DataTexture(new Float32Array(w * h * 4), w, h, THREE.RGBAFormat, THREE.FloatType); this.map.needsUpdate = true;
    this.u.uFlagAt.value = this.map; this.u.uFlagNet.value.forEach((v, i) => v.set(net[i][0], net[i][1], i ? net[0][1] + 3 : 0, 0));
  }

  private open(): void {
    try { const w = new Worker(new URL('./flags/flags.worker.ts', import.meta.url), { type: 'module', name: 'flags' }); w.onmessage = (e: MessageEvent<Answer>) => this.take(e.data); w.onerror = () => { w.terminate(); if (this.worker === w) { this.worker = null; void this.stay(); } }; this.worker = w; } catch { void this.stay(); }
  }
  /** No worker: then the page computes a wider net itself, a little in every picture. */
  private async stay(): Promise<void> { try { const { Cloth } = await import('./flags/cloth.ts'); this.size = 'small'; this.local = new Cloth(sheets('small'), 4); this.map?.dispose(); this.map = null; this.restart(); } catch (e) { console.warn('flags: no cloth', e); this.without(); } }
  private take({ run, at }: Answer): void { if (run !== this.run) return; this.asked--; if (this.anew) this.begin(); this.shots.push(at); }
  /** The first snapshot of a new net has come. */
  private begin(): void { this.anew = false; this.shots.length = 0; this.at = 0; this.fresh = false; this.dress(); }

  /** Order what is missing. */
  private order(): void {
    const { wind, wetness } = this.ctx.env, { air } = this; air.x = wind.x * HIGH; air.z = wind.z * HIGH; air.gust = G.uEmWind.value.w; air.wet = Math.min(1, wetness);
    if (this.worker) for (const have = this.anew ? 0 : this.shots.length; have + this.asked < NEED + SPARE; this.asked++) { const back = this.free.pop(), m: Ask = { run: this.run, air, net: this.anew && !this.asked ? this.size : undefined, back }; this.worker.postMessage(m, back ? [back.buffer as ArrayBuffer] : []); }
    else if (this.local) { const c = this.local; if (this.anew) { c.start(air); this.begin(); this.lead = 60; } for (let k = this.lead > 0 ? 3 : 1; k > 0 && (this.lead > 0 || this.shots.length < NEED + 1); k--) { c.advance(EVERY, air); if (this.lead > 0) { this.lead--; continue; } const o = this.free.pop() ?? new Float32Array(this.map!.image.data!.length); c.write(o); this.shots.push(o); } }
  }
  /** Snapshots that nobody sees, until the cloth of the page flies as if it had always done so. */ private lead = 0;

  update(dt: number): void {
    const { camera } = this.ctx, { v, f } = this, view = (camera.fov * Math.PI) / 360, wide = Math.atan(Math.tan(view) * Math.hypot(1, camera.aspect)); camera.getWorldDirection(f); let on = !this.shots.length || this.anew;
    for (const m of this.poles) {
      v.copy(m.position).sub(camera.position); v.y += 11; const d = v.length(), close = d < 60, seen = d < 420 && v.dot(f) > d * Math.cos(Math.min(Math.PI, wide + Math.asin(Math.min(1, 5 / d)))); if (close || seen) on = true; // close by, its shadow may be seen without it
      const g = d < (m.geometry === this.near ? 55 : 50) ? this.near : this.far; if (m.geometry !== g) m.geometry = g;
    }
    if (!on) return; this.order(); const { shots } = this; if (shots.length < NEED) return;
    this.at += dt / EVERY; while (this.at >= 1 && shots.length > NEED) { this.free.push(shots.shift()!); this.at--; } if (this.at > 1) this.at = 1; // the worker is late: rather a moment of calm than a leap
    const t = this.at, [a, b, c, d] = shots, out = this.map!.image.data as unknown as Float32Array, wa = ((2 - t) * t - 1) * t * 0.5, wb = ((3 * t - 5) * t * t + 2) * 0.5, wc = ((4 - 3 * t) * t + 1) * t * 0.5, wd = (t - 1) * t * t * 0.5; for (let i = 0; i < out.length; i++) out[i] = a[i] * wa + b[i] * wb + c[i] * wc + d[i] * wd;
    this.map!.needsUpdate = true;
    this.u.uFlagNet.value.forEach((v) => { const w = this.map!.image.width; let s = 0; for (let j = 1; j <= v.y + 1; j++) { const k = ((v.z + j) * w + v.x + 1) * 4; s += Math.hypot(c[k] - b[k], c[k + 1] - b[k + 1], c[k + 2] - b[k + 2]); } v.w = ((s / (v.y + 1)) * Math.min(dt, 0.05)) / EVERY; });
    if (!this.fresh) { this.fresh = true; for (const m of this.poles) m.visible = true; }
  }
}
