import * as THREE from 'three';

/** Start making the programs of a pass that is not part of the scene, without waiting for them. */
export function startPass(r: THREE.WebGLRenderer, target: THREE.WebGLRenderTarget | null, scene: THREE.Scene, camera: THREE.Camera): void { const was = r.getRenderTarget(); r.setRenderTarget(target); r.compile(scene, camera); r.setRenderTarget(was); }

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
/** One quad per plant. */
export function quadGeometry(capacity: number): Pool { return new Pool(new Uint16Array([0, 1, 2, 2, 1, 3]), capacity, 1); }
