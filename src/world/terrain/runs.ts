import * as THREE from 'three';

const inverse = new THREE.Matrix4(), frustum = new THREE.Frustum(), ball = new THREE.Sphere();

/** Something in the index buffer of a `RunMesh`: its place there and the ball around it. */
export interface Run { x: number; y: number; z: number; r: number; at: number; count: number }

/**
 * A mesh of which only some index ranges are drawn: those of the `items` that a camera sees, neighbours in one go.
 * `most` > 0: at the most so many ranges, for devices without WEBGL_multi_draw, where three.js makes one call per range. The items then have to lie in the index buffer in the
 * order of the directions in which they are seen from the player, so that what a camera sees is one run or a few; across the smallest gaps hidden things are drawn along.
 */
export class RunMesh extends THREE.Mesh {
  readonly isBatchedMesh = true; readonly _multiDrawInstances = null; readonly _colorsTexture = null; readonly _matricesTexture = null; readonly _indirectTexture = null;
  _multiDrawStarts = new Int32Array(64); _multiDrawCounts = new Int32Array(64); _multiDrawCount = 0; items: Run[] = []; most = 0; /** Counts the changes of `items`. */ version = 0;
  private seen = { camera: null as THREE.Camera | null, version: -1, at: new THREE.Matrix4(), view: new THREE.Matrix4() };

  /** caster: only the cameras of the shadow maps see it. */
  constructor(geometry: THREE.BufferGeometry, material: THREE.Material, name: string, caster = false) {
    super(geometry, material); this.name = name; this.receiveShadow = true; this.castShadow = false; this.frustumCulled = false; this.matrixAutoUpdate = false;
    this.onBeforeRender = (_r, _s, camera) => { if (caster) this._multiDrawCount = 0; else this.pick(camera); }; if (caster) this.onBeforeShadow = (_r, _o, _c, camera) => { this.seen.camera = null; this.pick(camera); };
  }
  override raycast(): void { /* the player walks on TerrainData, not on this */ }
  override updateMorphTargets(): void { /* has none */ }
  private pick(camera: THREE.Camera): void {
    const q = this.seen; if (q.camera === camera && q.version === this.version && q.at.equals(camera.matrixWorldInverse) && q.view.equals(camera.projectionMatrix)) return; q.camera = camera; q.version = this.version; q.at.copy(camera.matrixWorldInverse); q.view.copy(camera.projectionMatrix);
    frustum.setFromProjectionMatrix(inverse.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse), camera.coordinateSystem, camera.reversedDepth); const { items, most } = this; if (items.length > this._multiDrawStarts.length) { this._multiDrawStarts = new Int32Array(items.length * 2); this._multiDrawCounts = new Int32Array(items.length * 2); }
    const at = this._multiDrawStarts, len = this._multiDrawCounts; let n = 0; // first in numbers of indices
    for (const o of items) { if (!o.count) continue; ball.center.set(o.x, o.y, o.z); ball.radius = o.r; if (!frustum.intersectsSphere(ball)) continue; if (n && at[n - 1] + len[n - 1] === o.at) len[n - 1] += o.count; else { at[n] = o.at; len[n++] = o.count; } }
    if (most) for (; n > most; n--) { let k = 1, d = 1e9; for (let i = 1; i < n; i++) { const g = at[i] - at[i - 1] - len[i - 1]; if (g < d) { d = g; k = i; } } len[k - 1] = at[k] + len[k] - at[k - 1]; for (let i = k; i < n - 1; i++) { at[i] = at[i + 1]; len[i] = len[i + 1]; } }
    const index = this.geometry.index as unknown as { elementSize?: number; array?: { BYTES_PER_ELEMENT: number } }, bytes = index.elementSize ?? index.array!.BYTES_PER_ELEMENT; for (let i = 0; i < n; i++) at[i] *= bytes; this._multiDrawCount = n;
  }
}
