import * as THREE from 'three';
import type { GameContext } from '../core/types.ts';
import { EM_PARS, G } from '../render/globals.ts';
import type { Guide } from './guide.ts';

const N = 72, GAP = 1.15, FIRST = 1.6;

/** The guide in the world: a row of small yellow discs in blue rings lying on the ground ahead of the player, like inlaid stones, fading with distance. One draw call. */
export class GuideTrail {
  private mesh: THREE.InstancedMesh; private mat: THREE.ShaderMaterial; private m = new THREE.Matrix4(); private q = new THREE.Quaternion(); private up = new THREE.Vector3(0, 1, 0); private n = new THREE.Vector3(); private p = new THREE.Vector3(); private s = new THREE.Vector3(1, 1, 1); private o = { x: 0, z: 0 };
  private version = -1; private from = -1; private show = 0;

  constructor(private ctx: GameContext, private guide: Guide) {
    const g = new THREE.CircleGeometry(0.17, 20).rotateX(-Math.PI / 2); this.mat = new THREE.ShaderMaterial({
      uniforms: { ...G, uAt: { value: 0 }, uShow: { value: 0 }, uLevel: { value: 1 } }, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4,
      vertexShader: /* glsl */ `attribute float along; varying float vAlong; varying vec3 vW; varying vec2 vP; void main() { vP = position.xz / 0.17; vAlong = along; vec4 w = modelMatrix * instanceMatrix * vec4( position, 1.0 ); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
      fragmentShader: /* glsl */ `${EM_PARS}
uniform float uAt; uniform float uShow; uniform float uLevel; varying float vAlong; varying vec3 vW; varying vec2 vP;
void main() {
	float d = vAlong - uAt, r = length( vP ); float a = smoothstep( 0.6, 3.0, d ) * ( 1.0 - smoothstep( 32.0, 78.0, d ) ) * uShow; if ( a < 0.01 ) discard;
	float pulse = 0.82 + 0.18 * sin( d * 0.42 - uEmTime * 2.4 ), edge = smoothstep( 1.0, 0.86, r ), ring = smoothstep( 0.6, 0.7, r );
	vec3 inlay = mix( vec3( 0.9, 0.4, 0.0 ), vec3( 0.0, 0.028, 0.15 ), ring ); vec3 col = inlay * uLevel * pulse; // Emory Yellow and Emory Blue, linear
	gl_FragColor = vec4( emAtmosphere( col, vW ), a * edge * 0.92 );
}`,
    });
    this.mesh = new THREE.InstancedMesh(g, this.mat, N); g.setAttribute('along', new THREE.InstancedBufferAttribute(new Float32Array(N), 1)); this.mesh.frustumCulled = false; this.mesh.renderOrder = 5; this.mesh.visible = false; this.mesh.name = 'guide-trail'; ctx.scene.add(this.mesh);
  }
  /** `wanted`: a photograph shows the campus, not the way through it. */
  update(dt: number, wanted = true): void {
    const on = this.guide.active && wanted; this.show += ((on ? 1 : 0) - this.show) * Math.min(1, dt * 5); if (!on && this.show < 0.02) { this.mesh.visible = false; this.version = -1; return; } this.mesh.visible = true;
    const u = this.mat.uniforms, env = this.ctx.env; u.uAt.value = this.guide.at; u.uShow.value = this.show; // Self-lit just enough to be found at night, about as bright as sunlit stone by day.
    u.uLevel.value = Math.max(0.16 + 0.3 * env.night, Math.min(1.5, (G.uEmSunColor.value.g * Math.max(0, env.lightDir.y) + G.uEmSH.value[0].y * 3) * 0.3)) / Math.max(0.35, env.exposure || 1);
    if (!on) return; const base = Math.floor(this.guide.at / GAP); if (this.version === this.guide.version && base === this.from) return; this.version = this.guide.version; this.from = base; this.lay();
  }
  /** Only on a new step of the route, at most one disc is new then, but all are set again: 72 ground queries, about 0.05 ms. */
  private lay(): void {
    const w = this.ctx.world, a = this.mesh.geometry.getAttribute('along') as THREE.InstancedBufferAttribute, y0 = this.ctx.player.position.y; let y = y0, n = 0;
    for (let i = 0; i < N; i++) { const d = (this.from + i) * GAP + FIRST; if (d > this.guide.length - 0.4) break; this.guide.sample(d, this.o); y = w.floorHeight(this.o.x, this.o.z, y + 1.4); w.groundNormal(this.o.x, this.o.z, this.n); if (Math.abs(y - w.groundHeight(this.o.x, this.o.z)) > 0.05) this.n.copy(this.up); this.q.setFromUnitVectors(this.up, this.n); this.p.set(this.o.x, y + 0.035, this.o.z); this.mesh.setMatrixAt(n, this.m.compose(this.p, this.q, this.s)); a.setX(n, d); n++; }
    this.mesh.count = n; this.mesh.instanceMatrix.needsUpdate = true; a.needsUpdate = true;
  }
}
