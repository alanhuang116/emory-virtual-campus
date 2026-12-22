import * as THREE from 'three';
import type { EnvironmentState, WorldQuery } from '../core/types.ts';
import { EM_PARS, G } from '../render/globals.ts';
import type { Flight } from './disc.ts';
import { damp, smooth } from './motor.ts';

/** Points along the way, round the ring where it comes down, and of the short stroke that stands in it: from far away a ring on the ground is only a dash. */
const N = 48, M = 28, STEM = N + M + 1, ALL = STEM + 2, /** Half the line's width as an angle, edges included: about eight pixels of a 1080p screen in all. */ HALF = 0.0041, RING = 0.42;
const last = (i: number): boolean => i === N - 1 || i === STEM - 1 || i === ALL - 1;

/** The way a throw would take, as a faint line in the air. Both the line and the ring at its end are one strip of the same angular width at every distance; one draw call. */
export class Arc {
  readonly mesh: THREE.Mesh; private mat: THREE.ShaderMaterial; private at: THREE.BufferAttribute; private k: THREE.BufferAttribute; private p = new Float32Array(ALL * 3); private a = new Float32Array(ALL); private shown = 0; private on = false;
  constructor(scene: THREE.Object3D) {
    const g = new THREE.BufferGeometry(), idx: number[] = []; for (let i = 0; i < ALL - 1; i++) if (!last(i)) idx.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 2, i * 2 + 1, i * 2 + 3);
    this.at = new THREE.BufferAttribute(new Float32Array(ALL * 6), 3); this.k = new THREE.BufferAttribute(Float32Array.from({ length: ALL * 4 }, (_, i) => (i % 4 === 0 ? -1 : i % 4 === 2 ? 1 : 0)), 2); this.at.setUsage(THREE.DynamicDrawUsage); this.k.setUsage(THREE.DynamicDrawUsage); g.setAttribute('position', this.at); g.setAttribute('k', this.k); g.setIndex(idx);
    this.mat = new THREE.ShaderMaterial({
      name: 'throw-arc', uniforms: { ...G, uShow: { value: 0 }, uLevel: { value: 1 } }, transparent: true, depthWrite: false, side: THREE.DoubleSide,
      vertexShader: /* glsl */ `attribute vec2 k; varying vec2 vK; varying vec3 vW; void main() { vK = k; vW = position; gl_Position = projectionMatrix * viewMatrix * vec4( position, 1.0 ); }`,
      fragmentShader: /* glsl */ `${EM_PARS}
uniform float uShow; uniform float uLevel; varying vec2 vK; varying vec3 vW;
void main() { // a light line in a dark blue one: seen before white marble as well as before grass
	float d = abs( vK.x ), core = 1.0 - smoothstep( 0.24, 0.5, d ), a = vK.y * uShow * mix( 0.72 * ( 1.0 - smoothstep( 0.5, 1.0, d ) ), 1.0, core ); if ( a < 0.004 ) discard;
	gl_FragColor = vec4( emAtmosphere( mix( vec3( 0.0, 0.028, 0.15 ), vec3( 1.0, 0.94, 0.8 ), core ) * uLevel, vW ), a );
}`,
    });
    this.mesh = new THREE.Mesh(g, this.mat); this.mesh.name = 'throw-arc'; this.mesh.frustumCulled = false; this.mesh.renderOrder = 5; this.mesh.visible = false; scene.add(this.mesh);
  }
  hide(): void { this.on = false; }
  /** The flight as far as tick `to`; with `ring` it ends on the ground and shows where. */
  set(f: Flight, to: number, ring: boolean, world: WorldQuery): void {
    this.on = true; const { p, a } = this, n = Math.max(1, Math.min(to, f.count - 1)); for (let i = 0; i < N; i++) { const s = i / (N - 1), t = s * n, j = Math.min(n - 1, t | 0), u = t - j, o = j * 3; for (let c = 0; c < 3; c++) p[i * 3 + c] = f.p[o + c] + (f.p[o + 3 + c] - f.p[o + c]) * u; a[i] = smooth(0.01, 0.09, s) * (ring ? 1 - 0.3 * s : 1 - smooth(0.72, 1, s)) * 0.9; }
    const e = n * 3, X = f.p[e], Z = f.p[e + 2], far = Math.hypot(X - f.p[0], Z - f.p[2]), r = Math.max(RING, far * 0.022), y = ring ? world.floorHeight(X, Z, f.p[e + 1] + 0.6) : 0;
    for (let i = 0; i <= M; i++) { const w = (i / M) * Math.PI * 2, x = X + Math.cos(w) * r, z = Z + Math.sin(w) * r, o = (N + i) * 3; p[o] = x; p[o + 1] = (ring ? world.floorHeight(x, z, y + 0.6) : 0) + 0.05; p[o + 2] = z; a[N + i] = ring ? 0.85 : 0; }
    for (let i = 0; i < 2; i++) { const o = (STEM + i) * 3; p[o] = X; p[o + 1] = y + 0.04 + i * (0.5 + far * 0.022); p[o + 2] = Z; a[STEM + i] = ring ? 0.9 - i * 0.9 : 0; }
  }
  /** Fades in and out, and turns the strip to the lens. */
  update(dt: number, cam: THREE.Vector3, env: EnvironmentState): void {
    this.shown = damp(this.shown, this.on ? 1 : 0, this.on ? 9 : 14, dt); if (!this.on && this.shown < 0.02) { this.shown = 0; this.mesh.visible = false; return; } this.mesh.visible = true; const u = this.mat.uniforms; u.uShow.value = this.shown;
    u.uLevel.value = Math.max(0.2, Math.min(2.1, (G.uEmSunColor.value.g * Math.max(0, env.lightDir.y) + G.uEmSH.value[0].y * 3) * 0.42)) / Math.max(0.35, env.exposure || 1); // a little brighter than white paper in this light, and never quite dark
    const { p, a } = this, v = this.at.array as Float32Array, k = this.k.array as Float32Array; for (let i = 0; i < ALL; i++) {
      const b = last(i) ? i - 1 : i, o = i * 3, q = b * 3, tx = p[q + 3] - p[q], ty = p[q + 4] - p[q + 1], tz = p[q + 5] - p[q + 2], cx = cam.x - p[o], cy = cam.y - p[o + 1], cz = cam.z - p[o + 2]; let sx = ty * cz - tz * cy, sy = tz * cx - tx * cz, sz = tx * cy - ty * cx; const w = (Math.hypot(cx, cy, cz) * HALF) / (Math.hypot(sx, sy, sz) || 1); sx *= w; sy *= w; sz *= w;
      const m = i * 6; v[m] = p[o] - sx; v[m + 1] = p[o + 1] - sy; v[m + 2] = p[o + 2] - sz; v[m + 3] = p[o] + sx; v[m + 4] = p[o + 1] + sy; v[m + 5] = p[o + 2] + sz; k[i * 4 + 1] = k[i * 4 + 3] = a[i];
    }
    this.at.needsUpdate = true; this.k.needsUpdate = true;
  }
}
