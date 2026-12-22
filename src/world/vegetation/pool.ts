import * as THREE from 'three';

/** Start making the programs of a pass that is not part of the scene, without waiting for them. */
export function startPass(r: THREE.WebGLRenderer, target: THREE.WebGLRenderTarget | null, scene: THREE.Scene, camera: THREE.Camera): void { const was = r.getRenderTarget(); r.setRenderTarget(target); r.compile(scene, camera); r.setRenderTarget(was); }

/** Sine of the angle that the tests leave and cosine of the one after which a list is made anew. The second pair serves while the camera turns quickly: then the lists are made in every frame, and tight. */
const NO_TURN = [Math.sin(0.006), Math.cos(0.004)];
/**
 * What is drawn is picked on the CPU, and the lists stay as they are until the camera has moved by `room` metres or turned a little.
 * Every test must leave that much room: `room` in all directions and `turn` times the distance sideways.
 */
export class Hold {
  private m = new Float64Array(14); private cos = 2; private now = 0; private made = 0; private frustum = new THREE.Frustum(); private pv = new THREE.Matrix4(); private planes = new Float32Array(20);
  /** Sine of the angle by which the camera may still turn, and frames since the list before. */ turn = 0; frames = 1;
  private free: number[]; constructor(readonly room: number, angle = 0.044) { this.free = [Math.sin(angle), Math.cos(angle * 0.9)]; }
  /** Make a new list with the next frame, whatever the camera does. */
  drop(): void { this.cos = 2; }
  /** Is a new list needed? If so, this camera becomes the one that it is made for. */
  stale(camera: THREE.PerspectiveCamera): boolean {
    this.now++; const e = camera.matrixWorld.elements, P = camera.projectionMatrix.elements, m = this.m, x = e[12] - m[11], y = e[13] - m[12], z = e[14] - m[13];
    // the angle between two directions of view, from the trace of the rotation that leads from one to the other
    const cos = (e[0] * m[0] + e[1] * m[1] + e[2] * m[2] + e[4] * m[3] + e[5] * m[4] + e[6] * m[5] + e[8] * m[6] + e[9] * m[7] + e[10] * m[8] - 1) / 2; if (cos >= this.cos && x * x + y * y + z * z <= this.room * this.room && Math.abs(P[0] - m[9]) + Math.abs(P[5] - m[10]) < 1e-3) return false;
    this.frames = Math.max(1, this.now - this.made); this.made = this.now; const T = Math.acos(Math.min(1, Math.max(-1, cos))) / this.frames > 0.05 ? NO_TURN : this.free; this.turn = T[0]; this.cos = T[1];
    m[0] = e[0]; m[1] = e[1]; m[2] = e[2]; m[3] = e[4]; m[4] = e[5]; m[5] = e[6]; m[6] = e[8]; m[7] = e[9]; m[8] = e[10]; m[9] = P[0]; m[10] = P[5]; m[11] = e[12]; m[12] = e[13]; m[13] = e[14];
    this.pv.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse); this.frustum.setFromProjectionMatrix(this.pv); for (let i = 0, k = 0; i < 6; i++) if (i !== 4) { const p = this.frustum.planes[i]; this.planes[k++] = p.normal.x; this.planes[k++] = p.normal.y; this.planes[k++] = p.normal.z; this.planes[k++] = p.constant; } // without the far plane
    return true;
  }
  /** Where a ball lies: -1 outside the picture, 0 partly inside, 1 inside. */
  side(x: number, y: number, z: number, r: number): number { const p = this.planes; let m = 1e9; for (let i = 0; i < 20; i += 4) { const d = p[i] * x + p[i + 1] * y + p[i + 2] * z + p[i + 3]; if (d < -r) return -1; if (d < m) m = d; } return m > r ? 1 : 0; }
}

/** An instanced geometry without vertex data: the shader builds everything from gl_VertexID and one integer pair per instance. */
export class Pool {
  readonly geometry = new THREE.InstancedBufferGeometry(); readonly data: Uint32Array; private attr: THREE.InstancedBufferAttribute; private range = { start: 0, count: 0 };
  constructor(index: Uint16Array, readonly capacity: number, private words: 1 | 2 | 4) {
    this.data = new Uint32Array(capacity * words); this.attr = new THREE.InstancedBufferAttribute(this.data, words); this.attr.setUsage(THREE.DynamicDrawUsage);
    this.geometry.setIndex(new THREE.BufferAttribute(index, 1)); this.geometry.setAttribute('aInst', this.attr); this.geometry.instanceCount = 0; this.geometry.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e6);
  }
  put(i: number, plant: number, record: number): void { this.data[i * 2] = plant; this.data[i * 2 + 1] = record; }
  /** Upload the first n instances and draw them. */
  flush(n: number): void {
    this.geometry.instanceCount = n; if (!n) return; this.range.start = 0; this.range.count = n * this.words; this.attr.clearUpdateRanges(); this.attr.updateRanges.push(this.range); this.attr.needsUpdate = true;
  }
}
/** Groups of 16 quads. */
export function groupGeometry(capacity: number, quads = 16): Pool {
  const ix = new Uint16Array(quads * 6); for (let i = 0; i < quads; i++) ix.set([0, 1, 2, 2, 1, 3].map((v) => v + i * 4), i * 6); return new Pool(ix, capacity, 2);
}
/** Groups of 16 wood segments, each `strips` quads across and two along. Vertex = segment · 3(strips + 1) + 3·column + ring. */
export function stripGeometry(strips: number, capacity: number): Pool {
  const ix: number[] = [], per = (strips + 1) * 3; for (let s = 0; s < 16; s++) for (let k = 0; k < strips; k++) for (let e = 0; e < 2; e++) { const a = s * per + k * 3 + e; ix.push(a, a + 1, a + 3, a + 3, a + 1, a + 4); } return new Pool(new Uint16Array(ix), capacity, 2);
}
/** One wood segment per instance, for trunks seen from close by: `strips` quads round the front 280 degrees, `rings` along. Vertex = column · (rings + 1) + ring. */
export function tubeGeometry(strips: number, rings: number, capacity: number): Pool {
  const ix: number[] = [], per = rings + 1; for (let k = 0; k < strips; k++) for (let e = 0; e < rings; e++) { const a = k * per + e; ix.push(a, a + per, a + 1, a + 1, a + per, a + per + 1); } return new Pool(new Uint16Array(ix), capacity, 2);
}
/** One quad per plant. */
export function quadGeometry(capacity: number): Pool { return new Pool(new Uint16Array([0, 1, 2, 2, 1, 3]), capacity, 1); }
