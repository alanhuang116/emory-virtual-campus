import * as THREE from 'three';
import type { QualitySettings } from '../core/types.ts';
import { LAYER_SHADOW_PROXY } from './globals.ts';
import { setShadowTaps } from './shaderCore.ts';

/**
 * Nested square shadow cascades centred on the player, each with its own refresh rate.
 * The far ones are redrawn only when the player or the sun has moved enough to matter, which is what keeps
 * long-range shadows affordable on integrated graphics.
 */
interface Cascade { light: THREE.DirectionalLight; half: number; every: number; center: THREE.Vector3; dir: THREE.Vector3; age: number }

const HALF = [11, 42, 150, 560];
const EVERY = [1, 2, 24, 90];

export class SunShadows {
  readonly sun: THREE.DirectionalLight;
  private cascades: Cascade[] = [];
  private frame = 0;
  private x = new THREE.Vector3(); private y = new THREE.Vector3(); private c = new THREE.Vector3(); private f = new THREE.Vector3();
  private readonly up = new THREE.Vector3(0, 1, 0);

  constructor(private scene: THREE.Scene, private renderer: THREE.WebGLRenderer, q: QualitySettings) {
    renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap;
    this.setQuality(q); this.sun = this.cascades[0].light;
  }
  setQuality(q: QualitySettings): void {
    const n = q.shadows.cascades;
    while (this.cascades.length > n) { const c = this.cascades.pop()!; this.scene.remove(c.light, c.light.target); c.light.shadow.dispose(); }
    for (let i = 0; i < n; i++) {
      let c = this.cascades[i];
      if (!c) {
        const light = new THREE.DirectionalLight(0xffffff, i === 0 ? 1 : 0); light.name = `sun-cascade-${i}`; light.castShadow = true; light.shadow.autoUpdate = false;
        c = { light, half: HALF[i], every: EVERY[i], center: new THREE.Vector3(1e9, 0, 0), dir: new THREE.Vector3(), age: 1e9 }; this.cascades[i] = c;
        this.scene.add(light, light.target);
      }
      const s = c.light.shadow, cam = s.camera, texel = (2 * c.half) / q.shadows.mapSize;
      if (s.mapSize.x !== q.shadows.mapSize) { s.mapSize.set(q.shadows.mapSize, q.shadows.mapSize); s.map?.dispose(); s.map = null; }
      cam.left = cam.bottom = -c.half; cam.right = cam.top = c.half; cam.near = 1; cam.far = 700; cam.updateProjectionMatrix();
      if (i >= 2) cam.layers.set(LAYER_SHADOW_PROXY); else { cam.layers.set(0); cam.layers.enable(1); }
      s.radius = [2.2, 1.5, 1.2, 1.0][i]; s.bias = -0.00012 - texel * 0.0004; s.normalBias = Math.max(0.02, texel * 1.6); c.age = 1e9;
    }
    setShadowTaps(q.shadows.taps, this.scene);
  }
  /** Force every cascade to refresh, for example after a teleport or after streaming in geometry. */
  invalidate(): void { for (const c of this.cascades) c.age = 1e9; }

  private plain = new Map<string, THREE.MeshDepthMaterial>();
  /**
   * Starts the programs of the shadow maps together with all the others. Left to themselves they are made when the first shadow is drawn,
   * one after the other, and the page stands still meanwhile. Same choice of material as three's WebGLShadowMap.
   */
  compile(camera: THREE.Camera): void {
    const r = this.renderer, was = r.getRenderTarget(), rt = new THREE.WebGLRenderTarget(4, 4), back: [THREE.Mesh, THREE.Material | THREE.Material[]][] = [], other = { [THREE.FrontSide]: THREE.BackSide, [THREE.BackSide]: THREE.FrontSide, [THREE.DoubleSide]: THREE.DoubleSide };
    this.scene.traverse((o) => {
      const m = o as THREE.Mesh; if (!m.isMesh || !m.castShadow || !m.material) return; const a = (Array.isArray(m.material) ? m.material[0] : m.material) as THREE.MeshStandardMaterial, side = a.shadowSide ?? other[a.side], cut = a.alphaTest > 0, k = `${side} ${cut && a.map ? 1 : 0} ${cut && a.alphaMap ? 1 : 0}`;
      let d = m.customDepthMaterial as THREE.MeshDepthMaterial | undefined; if (!d) { d = this.plain.get(k); if (!d) this.plain.set(k, (d = new THREE.MeshDepthMaterial())); d.map = a.map ?? null; d.alphaMap = a.alphaMap ?? null; d.alphaTest = a.alphaTest; }
      d.side = side; back.push([m, m.material]); m.material = d;
    });
    try { r.setRenderTarget(rt); r.compile(this.scene, camera); } finally { for (const [m, a] of back) m.material = a; r.setRenderTarget(was); rt.dispose(); }
  }

  update(camera: THREE.Camera, focus: THREE.Vector3, dir: THREE.Vector3): void {
    this.frame++; this.x.crossVectors(this.up, dir).normalize(); this.y.crossVectors(dir, this.x); camera.getWorldDirection(this.f); this.f.y = 0; this.f.normalize();
    let farBudget = 1;
    this.cascades.forEach((c, i) => {
      c.age++;
      this.c.copy(focus); if (i < 2) this.c.addScaledVector(this.f, c.half * 0.55);
      const moved = Math.hypot(this.c.x - c.center.x, this.c.z - c.center.z), turned = 1 - c.dir.dot(dir);
      const due = i < 2 ? c.age >= c.every || moved > c.half * 0.12 : moved > c.half * 0.1 || turned > 2e-6 * c.every || c.age > 6e8;
      if (!due) { if (i === 0) this.aim(c, c.center, dir); return; }
      if (i >= 2) { if (farBudget-- <= 0) return; }
      const texel = (2 * c.half) / c.light.shadow.mapSize.x, u = this.c.dot(this.x), v = this.c.dot(this.y);
      this.c.addScaledVector(this.x, Math.round(u / texel) * texel - u).addScaledVector(this.y, Math.round(v / texel) * texel - v);
      c.center.copy(this.c); c.dir.copy(dir); c.age = 0; this.aim(c, c.center, dir); c.light.shadow.needsUpdate = true;
    });
  }
  private aim(c: Cascade, at: THREE.Vector3, dir: THREE.Vector3): void {
    c.light.position.copy(at).addScaledVector(dir, 350); c.light.target.position.copy(at); c.light.updateMatrixWorld(); c.light.target.updateMatrixWorld();
  }
}
