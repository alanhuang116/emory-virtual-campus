import * as THREE from 'three';
import type { GameContext } from '../core/types.ts';
import { EM_PARS, G } from '../render/globals.ts';
import { glow } from './guidetrail.ts';
import { rem } from './sizes.ts';

/** Metres: how large it is round his feet; how far it runs out once they have touched the ground, and in how many seconds. */
const SMALL = 0.62, OUT = 3.4, RUNS = 0.75;
/** The rings of points that lie on the ground, metres from the middle; how many of them stand in each; and how steep it may lie. */
const RADII = [0, 0.3, 0.6, 0.95, 1.4, 2, 2.8, 3.8, 5, 6.6, 8.6], AROUND = 40, STEEP = 0.7;

/**
 * Where he will come down (dive.ts): the pin of the map leaves a golden ring on the ground. It keeps its size on the screen while the lens falls towards it, closes round the place, and runs out over the ground when he lands. One draw call,
 * and only then.
 */
export class LandRing {
  private mesh: THREE.Mesh; private mat: THREE.ShaderMaterial; private show = 0; private run = -1; private size = SMALL;
  constructor(private ctx: GameContext) {
    const n = RADII.length, at = new Float32Array((1 + (n - 1) * AROUND) * 3), idx: number[] = [], id = (i: number, k: number): number => (i ? 1 + (i - 1) * AROUND + (k % AROUND) : 0);
    for (let i = 1; i < n; i++) for (let k = 0; k < AROUND; k++) { const a = (k / AROUND) * Math.PI * 2, o = id(i, k) * 3; at[o] = Math.cos(a) * RADII[i]; at[o + 2] = Math.sin(a) * RADII[i]; if (i > 1) idx.push(id(i - 1, k), id(i, k + 1), id(i, k), id(i - 1, k), id(i - 1, k + 1), id(i, k + 1)); else idx.push(0, id(1, k + 1), id(1, k)); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(at, 3)); g.setIndex(idx); this.mat = new THREE.ShaderMaterial({
      uniforms: { ...G, uR: { value: 1 }, uW: { value: 0.05 }, uShow: { value: 0 }, uRim: { value: 1 }, uLevel: { value: 1 } }, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4,
      vertexShader: /* glsl */ `varying vec2 vP; varying vec3 vW; void main() { vec4 w = modelMatrix * vec4( position, 1.0 ); vW = w.xyz; vP = w.xz - modelMatrix[ 3 ].xz; gl_Position = projectionMatrix * viewMatrix * w; }`,
      fragmentShader: /* glsl */ `${EM_PARS}
uniform float uR; uniform float uW; uniform float uShow; uniform float uRim; uniform float uLevel; varying vec2 vP; varying vec3 vW;
void main() {
	float r = length( vP ), d = abs( r - uR ), e = max( fwidth( r ), 1e-4 ), a = smoothstep( uW + e, uW - 0.4 * e, d ) * uShow; if ( a < 0.01 ) discard;
	vec3 col = mix( vec3( 0.9, 0.4, 0.0 ), vec3( 0.0, 0.028, 0.15 ), smoothstep( 0.6 * uW - 0.5 * e, 0.6 * uW + 0.5 * e, d ) * uRim ) * uLevel; // Emory Yellow between two lines of Emory Blue, linear
	gl_FragColor = vec4( emAtmosphere( col, vW ), a );
}`,
    });
    this.mesh = new THREE.Mesh(g, this.mat); this.mesh.name = 'land-ring'; this.mesh.frustumCulled = false; this.mesh.renderOrder = 6; this.mesh.visible = false; ctx.scene.add(this.mesh);
    const r = ctx.renderer, was = r.getRenderTarget(), rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType }); r.setRenderTarget(rt); const done = r.compileAsync(this.mesh, ctx.camera, ctx.scene).catch(() => undefined); r.setRenderTarget(was); void done.then(() => rt.dispose());
  }
  /** On the ground round this place; `y`: the height under his feet. */
  lay(x: number, y: number, z: number): void {
    const w = this.ctx.world, p = this.mesh.geometry.getAttribute('position') as THREE.BufferAttribute; for (let i = 1; i < RADII.length; i++) for (let k = 0; k < AROUND; k++) { const v = 1 + (i - 1) * AROUND + k, b = i > 1 ? p.getY(v - AROUND) : 0, m = (RADII[i] - RADII[i - 1]) * STEEP, h = w.floorHeight(x + p.getX(v), z + p.getZ(v), y + b + 1.2) - y; p.setY(v, Math.max(b - m, Math.min(b + m, h))); } // it does not climb a wall, nor fall off one
    p.needsUpdate = true; this.mesh.position.set(x, y + 0.04, z); this.show = 0; this.run = -1;
  }
  /** His feet have touched the ground. */
  land(): void { if (this.mesh.visible) this.run = 0; }
  hide(): void { this.mesh.visible = false; this.run = -1; }
  /** `metres` of the campus stand between the upper and the lower edge of the window; null: the lens is there. */
  update(dt: number, metres: number | null): void {
    if (metres === null && this.run < 0) { if (this.mesh.visible) this.hide(); return; } const u = this.mat.uniforms; this.mesh.visible = true; u.uLevel.value = glow(this.ctx); this.show += (1 - this.show) * Math.min(1, dt * 9);
    if (this.run >= 0) { this.run += dt / RUNS; if (this.run >= 1) { this.hide(); return; } const k = 1 - (1 - this.run) ** 2.4; u.uR.value = this.size + (OUT - this.size) * k; u.uW.value = 0.055 - 0.03 * this.run; u.uRim.value = Math.max(0, 1 - this.run * 4); u.uShow.value = this.show * (1 - this.run) ** 1.3; this.mat.depthTest = true; this.mesh.scale.set(1, 1, 1); return; }
    const px = (metres! * rem()) / 16 / Math.max(1, innerHeight), r = (this.size = Math.max(SMALL, 20 * px)), k = Math.max(1, (r * 1.3) / RADII[RADII.length - 1]); u.uR.value = r; u.uW.value = Math.max(0.055, 3 * px); u.uRim.value = 1; u.uShow.value = this.show; this.mesh.scale.set(k, 1, k); this.mat.depthTest = metres! < 34; // from high above the crowns of the trees do not hide where it goes
  }
}
