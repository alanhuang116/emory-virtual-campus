import * as THREE from 'three';

const dummy = new THREE.DataTexture(new Uint8Array(4), 1, 1); dummy.needsUpdate = true;

/**
 * A mesh that draws any number of index ranges of its geometry with one call (WEBGL_multi_draw; three.js loops where the browser lacks it).
 * three only looks at the fields below, which are those of its own BatchedMesh; the instance matrices are not used because the vertices are
 * already in world space (format.ts undefines USE_BATCHING). `prepare` runs before every draw and fills the list for the camera at hand.
 */
export class RangeMesh extends THREE.Mesh<THREE.BufferGeometry, THREE.Material> {
  readonly isBatchedMesh = true; readonly _matricesTexture = dummy; readonly _indirectTexture = dummy; readonly _colorsTexture = null;
  /** Where the browser draws range by range (no WEBGL_multi_draw), more than this many per mesh are too many: gaps are drawn along until fewer are left. */ static most = 1e9;
  /** Gaps of up to this many indices never pay for a range of their own. */ static gap = 300;
  /** Last chunk that was added. */ tail = -1; private bridge = 0;
  _multiDrawStarts: Int32Array; _multiDrawCounts: Int32Array; _multiDrawCount = 0; private end = -1;
  constructor(geometry: THREE.BufferGeometry, material: THREE.Material, capacity: number, private bytes: number, prepare: (camera: THREE.Camera, shadow: boolean) => void) {
    super(geometry, material); this._multiDrawStarts = new Int32Array(capacity); this._multiDrawCounts = new Int32Array(capacity); this.frustumCulled = false; this.matrixAutoUpdate = false; this.matrixWorldAutoUpdate = false;
    this.onBeforeRender = (_r, _s, camera) => prepare(camera, false); this.onBeforeShadow = (_r, _o, _c, shadowCamera) => prepare(shadowCamera, true);
  }
  reset(): void { const n = this._multiDrawCount, a = RangeMesh.gap; this.bridge = n > RangeMesh.most ? Math.max(this.bridge, a) * 1.6 : n < RangeMesh.most * 0.6 ? Math.max(a, this.bridge * 0.97) : this.bridge; this._multiDrawCount = 0; this.end = -1; }
  /** Is it so near behind the last range that the gap may be drawn along (if what lies in it does no harm)? */
  spans(start: number): boolean { return this._multiDrawCount > 0 && start > this.end && start - this.end <= this.bridge; }
  extend(end: number): void { this._multiDrawCounts[this._multiDrawCount - 1] += end - this.end; this.end = end; }
  push(start: number, count: number): void {
    if (count === 0) return; const n = this._multiDrawCount;
    if (start === this.end) { this.extend(start + count); return; }
    if (n === this._multiDrawStarts.length) { const s = new Int32Array(n * 2), c = new Int32Array(n * 2); s.set(this._multiDrawStarts); c.set(this._multiDrawCounts); this._multiDrawStarts = s; this._multiDrawCounts = c; }
    this._multiDrawStarts[n] = start * this.bytes; this._multiDrawCounts[n] = count; this._multiDrawCount = n + 1; this.end = start + count;
  }
  /** Meshes with nothing to draw are left out before their buffers are looked at (render/share.ts). This one goes through without drawing, so that its buffers reach the card. */
  touch(): void { if (this._multiDrawCount === 0) { this._multiDrawStarts[0] = 0; this._multiDrawCounts[0] = 0; this._multiDrawCount = 1; this.end = -1; } }
  override raycast(): void { /* collisions use their own mesh */ }
}

/** Draws what another mesh draws, with another material: laid over it while a longer program takes over from the short one. */
export class Echo extends RangeMesh {
  constructor(readonly of: RangeMesh, material: THREE.Material) {
    super(of.geometry, material, 1, 2, () => {}); this.onBeforeRender = of.onBeforeRender; this.receiveShadow = true; this.renderOrder = -1;
    for (const k of ['_multiDrawStarts', '_multiDrawCounts', '_multiDrawCount'] as const) Object.defineProperty(this, k, { get: () => of[k], set: () => {} });
  }
}

/** Six planes of a camera, for boxes given as min and max. */
export class Planes {
  readonly p = new Float64Array(24); private m = new THREE.Matrix4();
  set(camera: THREE.Camera): this {
    const e = this.m.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse).elements, p = this.p;
    for (let i = 0; i < 3; i++) for (let s = 0; s < 2; s++) { const o = (i * 2 + s) * 4, k = s ? -1 : 1; for (let c = 0; c < 4; c++) p[o + c] = e[c * 4 + 3] + k * e[c * 4 + i]; } return this;
  }
  /** Is any part of the box inside? (Errs on the safe side at the corners.) */
  box(b: ArrayLike<number>, o: number): boolean {
    const p = this.p; for (let i = 0; i < 24; i += 4) { const a = p[i], c = p[i + 1], d = p[i + 2]; if (a * (a > 0 ? b[o + 3] : b[o]) + c * (c > 0 ? b[o + 4] : b[o + 1]) + d * (d > 0 ? b[o + 5] : b[o + 2]) + p[i + 3] < 0) return false; } return true;
  }
}

/** What a solid box hides from one point: everything behind all of its (at most six) planes. */
export class Shade {
  private p = new Float64Array(24); private n = 0;
  /** o: centre x, z, half sizes along u and v, angle of u, bottom, top. Returns false when the box hides nothing useful from here. */
  set(o: ArrayLike<number>, k: number, ex: number, ey: number, ez: number): boolean {
    this.n = 0; const cx = o[k], cz = o[k + 1], hu = o[k + 2], hv = o[k + 3], c = Math.cos(o[k + 4]), s = Math.sin(o[k + 4]), top = o[k + 6]; if (ey > top - 0.4 || ey < o[k + 5] - 3) return false;
    const dx = ex - cx, dz = ez - cz, u = dx * c - dz * s, v = dx * s + dz * c, ou = Math.abs(u) > hu, ov = Math.abs(v) > hv; if (!ou && !ov) return false; // u = (cos, -sin), v = (sin, cos) in (x, z)
    const su = u > 0 ? 1 : -1, sv = v > 0 ? 1 : -1, world = (a: number, b: number): [number, number] => [cx + a * c + b * s, cz - a * s + b * c];
    // behind the sides that face the eye, and below the line of sight over their upper edges
    const side = (nu: number, nv: number, h: number, dist: number): void => { const [nx, nz] = [nu * c + nv * s, -nu * s + nv * c]; this.add(nx, 0, nz, -(nx * cx + nz * cz) - h); const r = (top - ey) / dist; this.add(nx * r, 1, nz * r, -(nx * r * ex + ey + nz * r * ez)); };
    if (ou) side(su, 0, hu, Math.abs(u) - hu); if (ov) side(0, sv, hv, Math.abs(v) - hv);
    // between the two outermost corners
    const A: [number, number][] = ou && ov ? [world(su * hu, -sv * hv), world(-su * hu, sv * hv)] : ou ? [world(su * hu, hv), world(su * hu, -hv)] : [world(hu, sv * hv), world(-hu, sv * hv)];
    for (const [q, w] of [[A[0], A[1]], [A[1], A[0]]]) { let nx = -(q[1] - ez), nz = q[0] - ex; const l = Math.hypot(nx, nz) || 1; nx /= l; nz /= l; if (nx * (w[0] - ex) + nz * (w[1] - ez) > 0) { nx = -nx; nz = -nz; } this.add(nx, 0, nz, -(nx * ex + nz * ez)); }
    return true;
  }
  private add(x: number, y: number, z: number, d: number): void { const o = this.n++ * 4, p = this.p; p[o] = x; p[o + 1] = y; p[o + 2] = z; p[o + 3] = d; }
  /** Does the box lie completely behind? */
  hides(b: ArrayLike<number>, o: number): boolean {
    const p = this.p; for (let i = 0; i < this.n * 4; i += 4) { const x = p[i], y = p[i + 1], z = p[i + 2]; if (x * (x > 0 ? b[o + 3] : b[o]) + y * (y > 0 ? b[o + 4] : b[o + 1]) + z * (z > 0 ? b[o + 5] : b[o + 2]) + p[i + 3] > 0) return false; } return true;
  }
}
